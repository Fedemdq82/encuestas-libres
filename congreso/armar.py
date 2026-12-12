"""Arma los archivos de la app a partir de lo bajado en datos/congreso/.

docs/app/datos/congreso/
  indice.json      legisladores (con sus números para el mapa) y lista de votaciones
  l/<id>.json      un legislador: proyectos que firmó y cómo votó cada vez
  v/<id>.json      una votación: cómo votó cada legislador

Códigos de voto: A afirmativo, N negativo, B abstención, X ausente,
P presidió la sesión (no vota), S presente sin votar, ? otro.
"""
from __future__ import annotations

import json
import re
import shutil
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from piloto import cotidiano

from . import diputados as dip
from .provincias import PROVINCIAS, plano

SALIDA = Path("docs/app/datos/congreso")
FUENTES = {
    "Senado": {
        "legisladores": "https://www.senado.gob.ar/senadores/listados/agrupados-por-provincia",
        "votaciones": "https://www.senado.gob.ar/votaciones/actas",
    },
    "Diputados": {
        "legisladores": "https://www.hcdn.gob.ar/diputados/",
        "votaciones": "https://votaciones.hcdn.gob.ar/",
    },
}
PRESENTE = {"A", "N", "B", "S"}


def _leer(p: Path, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _escribir(p: Path, datos) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def es_en_general(v: dict) -> bool:
    """La votación del proyecto en general (o en general y en particular)."""
    t = plano(v.get("tipo", "") + " " + v.get("titulo", ""))
    return bool(re.search(r"\bEN (GENERAL|GRAL)\b", t))


def es_ley(p: dict) -> bool:
    t = plano(p.get("tipo", ""))
    return t in ("PL", "LEY") or t.endswith(" DE LEY")


def ventana(desde: str, hoy: date | None = None) -> str:
    """Inicio de los "últimos 12 meses": así todos se comparan en el mismo
    período, sin importar cuántos años lleve cada uno en el cargo."""
    hace_un_anio = ((hoy or date.today()) - timedelta(days=365)).isoformat()
    return max(desde, hace_un_anio)


def armar(datos: Path, desde: str, salida: Path = SALIDA, hoy: date | None = None,
          items_hcdn: Path | None = Path("datos/items/hcdn")) -> dict:
    inicio = ventana(desde, hoy)
    fecha_votacion: dict[str, str] = {}
    legisladores: list[dict] = []
    hasta_abiertos = ""
    votaciones: list[dict] = []
    por_legislador: dict[str, dict] = {}
    resumen: dict[str, dict] = {}

    for carpeta, camara in (("senado", "Senado"), ("diputados", "Diputados")):
        base = datos / carpeta
        legis = _leer(base / "legisladores.json", [])
        actas = _leer(base / "votaciones.json", [])
        ids = {l["id"] for l in legis}
        # Cruce de votos de Diputados (que no traen id) con la nómina.
        por_clave: dict[str, str] = {}
        por_apellido: dict[str, list[str]] = {}
        for l in legis:
            por_clave[dip.clave(l["apellido"], l["nombre"], l["provincia"])] = l["id"]
            por_apellido.setdefault(f"{plano(l['apellido'])}|{l['provincia']}", []).append(l["id"])
        # Diputados: autor principal según datos abiertos (por apellido y nombre).
        abiertos: dict[str, list[dict]] = {}
        lista_abiertos = _leer(base / "datos_abiertos.json", [])
        if camara == "Diputados" and items_hcdn is not None and items_hcdn.exists():
            # Lo más nuevo, con autor, sale del buscador de Diputados que lee la
            # lectura diaria. Se suma a los datos abiertos sin repetir expedientes.
            vistos = {p["exp"] for p in lista_abiertos}
            items = (_leer(f, {}) for f in items_hcdn.glob("*/*.json"))
            lista_abiertos += [p for p in dip.leer_items_buscador(items, desde) if p["exp"] not in vistos]
        if lista_abiertos:
            hasta_abiertos = max(p["fecha"] for p in lista_abiertos)
        for p in lista_abiertos:
            abiertos.setdefault(dip.clave(p["autor_ap"], p["autor_no"], None), []).append(p)
        for l in legis:
            propios = _leer(base / "proyectos" / f"{l['id']}.json", [])
            if camara == "Diputados":
                propios = dip.unir_proyectos(propios, abiertos.get(dip.clave(l["apellido"], l["nombre"], None), []))
            por_legislador[l["id"]] = {"proyectos": propios, "votos": {}}

        n_votaciones = 0
        for a in sorted(actas, key=lambda x: (x["fecha"], x["id"]), reverse=True):
            votos = _leer(base / "votos" / f"{a['id']}.json", None)
            if not votos:
                continue
            n_votaciones += 1
            filas, cuenta = [], {}
            for v in votos:
                lid = v.get("id")
                if camara == "Diputados":
                    lid = por_clave.get(dip.clave(v["apellido"], v["nombre"], v["provincia"]))
                    if lid is None:
                        cand = por_apellido.get(f"{plano(v['apellido'])}|{v['provincia']}", [])
                        lid = cand[0] if len(cand) == 1 else None
                    nombre = f"{v['apellido']}, {v['nombre']}"
                else:
                    nombre = v["nombre"]
                if lid not in ids:
                    lid = None
                cuenta[v["voto"]] = cuenta.get(v["voto"], 0) + 1
                filas.append([lid, nombre, v["provincia"], v["bloque"], v["voto"]])
                if lid:
                    por_legislador[lid]["votos"][a["id"]] = v["voto"]
            _escribir(salida / "v" / f"{a['id']}.json", {"id": a["id"], "votos": filas})
            fecha_votacion[a["id"]] = a["fecha"]
            votaciones.append({
                "id": a["id"], "c": camara[0], "fecha": a["fecha"], "titulo": a["titulo"],
                "tipo": a.get("tipo", ""), "res": a["resultado"], "url": a["url"],
                "exp": a.get("expedientes", []), "gen": es_en_general(a), "n": cuenta,
            })

        for l in legis:
            d = por_legislador[l["id"]]
            proyectos = [p for p in d["proyectos"] if not p.get("fecha") or p["fecha"] >= inicio]
            votos = d["votos"]
            en_ventana = [x for vid, x in votos.items() if fecha_votacion.get(vid, "") >= inicio]
            # Tema "de la vida diaria" de cada proyecto (por palabras del título, sin IA).
            for p in proyectos:
                p["cotidiano"] = cotidiano.clasificar(p.get("titulo") or "")
            autor = [p for p in proyectos if p.get("autor")]
            temas_propios: dict[str, int] = {}
            for p in autor:
                temas_propios[p["cotidiano"]] = temas_propios.get(p["cotidiano"], 0) + 1
            legisladores.append({
                "id": l["id"], "c": camara[0], "ap": l["apellido"], "no": l["nombre"],
                "prov": l["provincia"], "bloque": l["bloque"], "foto": l["foto"], "url": l["url"],
                "desde": l["desde"], "hasta": l["hasta"],
                # Todo en los últimos 12 meses. p: firmados; pa: como autor
                # principal; pl / pla: lo mismo, solo proyectos de ley; ps: firmados
                # sin dato todavía de quién es el autor (Diputados reciente).
                "p": len(proyectos),
                "pa": len(autor),
                "pl": sum(1 for p in proyectos if es_ley(p)),
                "pla": sum(1 for p in autor if es_ley(p)),
                "ps": sum(1 for p in proyectos if p.get("autor") is None),
                # pp: propios que van a la Comisión de Presupuesto (cuestan plata);
                # None si la cámara no publica los giros.
                "pp": (sum(1 for p in autor if p.get("presupuesto")) if any(p.get("presupuesto") is not None for p in autor)
                       else None),
                # Cuidado del presupuesto, solo con proyectos de LEY propios (las
                # declaraciones y resoluciones no crean gasto): plk con giro conocido,
                # ppl de esos los que van a Presupuesto. None si no hay dato.
                "plk": sum(1 for p in autor if es_ley(p) and p.get("presupuesto") is not None) if camara == "Diputados" else None,
                "ppl": sum(1 for p in autor if es_ley(p) and p.get("presupuesto")) if camara == "Diputados" else None,
                # pt: proyectos propios por tema de la vida diaria.
                "pt": temas_propios,
                "vt": len(en_ventana),
                "vp": sum(1 for x in en_ventana if x in PRESENTE),
            })
            _escribir(salida / "l" / f"{l['id']}.json", {
                "id": l["id"],
                "proyectos": [{k: p.get(k) for k in ("exp", "tipo", "fecha", "titulo", "autor", "url", "presupuesto", "cotidiano")}
                              for p in proyectos],
                "votos": votos,
            })
        resumen[camara] = {"legisladores": len(legis), "votaciones": n_votaciones,
                           "proyectos": sum(x["p"] for x in legisladores if x["c"] == camara[0])}

    # Se borran archivos de legisladores o votaciones que ya no están.
    vigentes = {"l": {l["id"] for l in legisladores}, "v": {v["id"] for v in votaciones}}
    for sub, ok in vigentes.items():
        for f in (salida / sub).glob("*.json") if (salida / sub).exists() else []:
            if f.stem not in ok:
                f.unlink()

    votaciones.sort(key=lambda v: (v["fecha"], v["id"]), reverse=True)
    _escribir(salida / "indice.json", {
        "version": 1,
        "actualizado": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%MZ"),
        "desde": desde,
        # Los números de cada legislador cuentan desde acá (últimos 12 meses).
        "ventana": inicio,
        "fuentes": FUENTES,
        # Hasta qué fecha llegan los datos abiertos de Diputados (autor principal).
        "diputados_abiertos_hasta": hasta_abiertos,
        "provincias": {c: list(v) for c, v in PROVINCIAS.items()},
        # Temas "de la vida diaria" (config/temas_cotidianos.yaml), en orden.
        "temas": cotidiano.catalogo(),
        "legisladores": legisladores,
        "votaciones": votaciones,
    })
    return resumen


def limpiar(salida: Path = SALIDA) -> None:
    shutil.rmtree(salida, ignore_errors=True)
