"""Agenda ciudadana: proyectos de ley presentados, para que la gente marque prioridades.

Versión PROVISORIA de docs/DECISIONES-ABIERTAS.md (temas 1, 2, 3 y 5). Sale del
histórico oficial que ya descarga la ingesta (`historico/`), sin IA:

- Diputados (Nación): proyectos de ley desde `desde` (config/agenda.yaml). Tema
  por la comisión del primer giro (config/comisiones.yaml); impacto fiscal si
  algún giro va a Presupuesto y Hacienda. El histórico (datos abiertos) quedó
  en el 6/10/2026; lo posterior sale de lo que la lectura diaria trae del
  buscador de proyectos de Diputados (datos/items/hcdn/).
- Senado: proyectos de ley ingresados por Mesa de Entradas desde `desde`;
  tema por palabras del título, porque el buscador no informa el giro.
- Legislatura de Tucumán: proyectos de ley ingresados desde `desde` que siguen
  en comisión o con dictamen. Tema por la primera comisión de su historial.

Se descartan los proyectos ceremoniales o de rutina por palabras del título y
se marca "a quién afecta" con la misma técnica. Todo lo que muestra la app es
el título oficial tal cual, más datos del expediente.

Uso:  python -m piloto.agenda   (escribe docs/app/datos/agenda.json)
"""
from __future__ import annotations

import csv
import html
import gzip
import json
import re
import sys
import unicodedata
from pathlib import Path

import yaml

from piloto import cotidiano

RAIZ = Path(__file__).resolve().parent.parent
HISTORICO = RAIZ / "historico"
ITEMS_HCDN = RAIZ / "datos" / "items" / "hcdn"
CONFIG = RAIZ / "config"
SALIDA = RAIZ / "docs" / "app" / "datos" / "agenda.json"

# Los enlaces directos a cada expediente no abrieron al probarlos (10/12/2026),
# así que la app manda al sitio oficial y muestra el número para buscarlo.
# Enlace directo a un proyecto de Diputados: "pap-" + el número de proyecto_id
# de los datos abiertos (HCDN295199 → pap-295199). Confirmado el 10/12/2026.
URL_HCDN = "https://www.hcdn.gob.ar/proyectos/buscador/?proyecto=pap-{num}"
SITIOS = {
    "Nación": "https://www.hcdn.gob.ar/proyectos/",
    "Tucumán": "https://app2.legislaturadetucuman.gob.ar/consultaexpedientes/busqueda_exped.php",
    "Nación (Senado)": "https://www.senado.gob.ar/parlamentario/parlamentaria/",
}

csv.field_size_limit(10**8)


def sin_acentos(s: str) -> str:
    s = unicodedata.normalize("NFD", s or "")
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower()


def limpiar(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(s or "").replace("\r", " ")).strip().rstrip(".-").strip()


def leer_csv(nombre: str):
    with gzip.open(HISTORICO / nombre, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


class Reglas:
    def __init__(self, cfg: dict, comisiones: dict, categorias: dict):
        self.cfg = cfg
        self.desde = cfg["desde"]
        self.ceremonial = [sin_acentos(x) for x in cfg["ceremonial"]]
        self.a_quien = {
            grupo: re.compile(r"\b(" + "|".join(re.escape(sin_acentos(p)) for p in palabras) + ")")
            for grupo, palabras in cfg["a_quien"].items()
        }
        self.fiscal = {sin_acentos(x) for x in cfg["impacto_fiscal"]}
        self.comisiones = {sin_acentos(k): v for k, v in {**comisiones["comisiones"],
                                                          **(comisiones.get("comisiones_tucuman") or {})}.items()}
        self.categorias = categorias
        self.tema_palabras = [
            (tema, re.compile(r"\b(" + "|".join(re.escape(sin_acentos(p)) for p in palabras) + ")"))
            for tema, palabras in (cfg.get("tema_por_palabras") or {}).items()
        ]

    def tema_por_titulo(self, titulo: str) -> str:
        t = sin_acentos(titulo)
        return next((tema for tema, rx in self.tema_palabras if rx.search(t)), "sin_tema")

    def es_ceremonial(self, titulo: str) -> bool:
        t = sin_acentos(titulo)
        return any(p in t for p in self.ceremonial)

    def grupos(self, titulo: str) -> list[str]:
        t = sin_acentos(titulo)
        return [g for g, rx in self.a_quien.items() if rx.search(t)]

    def tema(self, comision: str | None) -> str | None:
        return self.comisiones.get(sin_acentos(comision or "").strip())

    def es_fiscal(self, comision: str | None) -> bool:
        return sin_acentos(comision or "").strip() in self.fiscal


def cargar_reglas() -> Reglas:
    cfg = yaml.safe_load((CONFIG / "agenda.yaml").read_text(encoding="utf-8"))
    comisiones = yaml.safe_load((CONFIG / "comisiones.yaml").read_text(encoding="utf-8"))
    categorias = yaml.safe_load((CONFIG / "categorias.yaml").read_text(encoding="utf-8"))["categorias"]
    return Reglas(cfg, comisiones, categorias)


def proyectos_nacion(r: Reglas) -> list[dict]:
    giros: dict[str, list[tuple[int, str]]] = {}
    for g in leer_csv("hcdn--giro-a-comisiones.csv.gz"):
        try:
            orden = int(g["orden"])
        except (TypeError, ValueError):
            continue
        giros.setdefault(g["proyecto_id"], []).append((orden, g["comision"]))
    salida = []
    for p in leer_csv("hcdn_proyectos.csv.gz"):
        if p["tipo"] not in ("LEY", "MENSAJE Y PROYECTO DE LEY"):
            continue
        fecha = (p["publicacion_fecha"] or "")[:10]
        if fecha < r.desde or p["camara_origen"] != "Diputados":
            continue
        titulo = limpiar(p["titulo"])
        if not titulo or r.es_ceremonial(titulo):
            continue
        lista = sorted(giros.get(p["proyecto_id"], []))
        primera = lista[0][1] if lista else None
        exp = p["exp_diputados"]
        salida.append({
            "_pid": p["proyecto_id"].removeprefix("HCDN").lstrip("0"),
            "id": "hcdn-" + exp.lower(),
            "jurisdiccion": "Nación",
            "expediente": exp,
            "titulo": titulo,
            "autor": limpiar(p["autor"]).title(),
            "ingreso": fecha,
            "estado": "En comisión",
            "comision": primera.title() if primera else None,
            "tema": r.tema(primera) or "sin_tema",
            "impacto_fiscal": any(r.es_fiscal(c) for _, c in lista),
            "a_quien": r.grupos(titulo),
            "url": URL_HCDN.format(num=p["proyecto_id"].removeprefix("HCDN").lstrip("0") or "0"),
        })
    return salida


TIPOS_LEY = ("LEY", "MENSAJE Y PROYECTO DE LEY")


def proyectos_nacion_diarios(r: Reglas, ya: set[str]) -> list[dict]:
    """Proyectos de ley de Diputados que trajo la lectura diaria desde el
    buscador de la Cámara y que el histórico todavía no tiene."""
    salida = []
    for f in sorted(ITEMS_HCDN.glob("*/*.json")):
        it = json.loads(f.read_text(encoding="utf-8"))
        ex = it.get("extra") or {}
        if ex.get("fuente_api") != "buscador" or (ex.get("tipo_proyecto") or "") not in TIPOS_LEY:
            continue
        if ex.get("camara_origen") != "Diputados" or it["id_externo"] in ya:
            continue
        fecha, titulo, exp = it["fecha"], limpiar(it["titulo"]), ex.get("expediente")
        if fecha < r.desde or not titulo or not exp or r.es_ceremonial(titulo):
            continue
        coms = ex.get("comisiones") or []
        primera = coms[0] if coms else None
        ya.add(it["id_externo"])
        salida.append({
            "id": "hcdn-" + exp.lower(),
            "jurisdiccion": "Nación",
            "expediente": exp,
            "titulo": titulo,
            "autor": limpiar(ex.get("autor")).title(),
            "ingreso": fecha,
            "estado": "En comisión" if coms else "Presentado",
            "comision": primera.title() if primera else None,
            "tema": r.tema(primera) or "sin_tema",
            "impacto_fiscal": any(r.es_fiscal(c) for c in coms),
            "a_quien": r.grupos(titulo),
            "url": it["url"],
        })
    return salida


def proyectos_senado(r: Reglas) -> list[dict]:
    """Proyectos de ley ingresados por el Senado (historico/senado_proyectos.csv.gz).
    El buscador del Senado no informa el giro a comisión: el tema sale de
    palabras del título (config/agenda.yaml, tema_por_palabras)."""
    if not (HISTORICO / "senado_proyectos.csv.gz").exists():
        return []
    salida = []
    for p in leer_csv("senado_proyectos.csv.gz"):
        if (p.get("tipo_proyecto") or "").upper() != "PL":
            continue
        fecha = (p.get("fecha") or "")[:10]
        titulo = limpiar(p.get("titulo") or p.get("extracto"))
        if fecha < r.desde or not titulo or r.es_ceremonial(titulo):
            continue
        salida.append({
            "id": "senado-" + p["expediente"].lower(),
            "jurisdiccion": "Nación",
            "camara": "Senado",
            "expediente": p["expediente"],
            "titulo": titulo,
            "autor": limpiar(p.get("autor")).title(),
            "ingreso": fecha,
            "estado": "Presentado",
            "comision": None,
            "tema": r.tema_por_titulo(titulo),
            "tema_por_titulo": True,
            "impacto_fiscal": False,
            "a_quien": r.grupos(titulo),
        })
    return salida


def _json(s: str):
    try:
        return json.loads(s or "[]") or []
    except json.JSONDecodeError:
        return []


def comisiones_tucuman(tramites: list[dict]) -> list[str]:
    salida = []
    for t in sorted(tramites, key=lambda x: x.get("fecha_tramite") or ""):
        nombre = t.get("comision_nombre")
        if not nombre:
            viejo = t.get("descripcion_sistema_antiguo") or ""
            m = re.match(r"\s*COMISI[OÓ]N\s+(?:DE\s+)?(.+?)(?:\s+C/.*)?$", viejo, re.IGNORECASE)
            nombre = m.group(1) if m else None
        if nombre:
            salida.append(limpiar(nombre))
    return salida


def proyectos_tucuman(r: Reglas) -> list[dict]:
    estados = {"EN ESTUDIO COMISION": "En comisión", "CON DICTAMEN": "Con dictamen",
               "INGRESO MESA DE ENTRADAS": "Recién ingresado"}
    salida = []
    for p in leer_csv("tucuman_expedientes.csv.gz"):
        if p.get("normalegislativa.descripcion") != "PROYECTO DE LEY" or p.get("visibilidad") != "PUBLICO":
            continue
        fecha = (p.get("fecha_ingreso") or "")[:10]
        estado = estados.get(p.get("estadoactual.descripcion") or "")
        if fecha < r.desde or not estado:
            continue
        resumen = limpiar(p.get("resumen"))
        tema_oficial = limpiar(p.get("tema"))
        titulo = resumen or tema_oficial
        if not titulo or r.es_ceremonial(titulo) or r.es_ceremonial(tema_oficial):
            continue
        coms = comisiones_tucuman(_json(p.get("tramites")))
        primera = next((c for c in coms if r.tema(c)), coms[0] if coms else None)
        autores = [a.get("nombre_display") for a in sorted(_json(p.get("autores")), key=lambda a: a.get("orden_firma") or 0)]
        autores = [limpiar(a).title() for a in autores if a]
        salida.append({
            "id": "tuc-" + p["numero_expediente"].lower(),
            "jurisdiccion": "Tucumán",
            "expediente": p["numero_expediente"],
            "titulo": titulo,
            "autor": ", ".join(autores[:3]) + (" y otros" if len(autores) > 3 else ""),
            "ingreso": fecha,
            "estado": estado,
            "comision": primera.title() if primera else None,
            "tema": r.tema(primera) or "sin_tema",
            "impacto_fiscal": any(r.es_fiscal(c) for c in coms),
            "a_quien": r.grupos(titulo + " " + tema_oficial),
        })
    return salida


def armar() -> dict:
    r = cargar_reglas()
    nacion = proyectos_nacion(r)
    ya = {p.pop("_pid") for p in nacion}
    proyectos = proyectos_tucuman(r) + nacion + proyectos_nacion_diarios(r, ya) + proyectos_senado(r)
    proyectos.sort(key=lambda p: p["ingreso"], reverse=True)
    for p in proyectos:  # tema "de la vida diaria", para mostrar y filtrar
        p["cotidiano"] = cotidiano.clasificar(p["titulo"], p.get("tema"))
    usados = {p["tema"] for p in proyectos}
    temas = {k: v for k, v in r.categorias.items()
             if k in usados and k not in ("administrativo_rutinario", "ceremonial")}
    if "sin_tema" in usados:
        temas["sin_tema"] = "Todavía sin comisión asignada"
    return {
        "version": 1,
        "provisorio": True,
        "desde": r.desde,
        "prioridades_por_tema": r.cfg["prioridades_por_tema"],
        "fuentes_pago": r.cfg["fuentes_pago"],
        "sitios": SITIOS,
        "temas": temas,
        "cotidianos": cotidiano.catalogo(),
        "proyectos": proyectos,
    }


def main() -> int:
    datos = armar()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    por = {}
    for p in datos["proyectos"]:
        k = p["jurisdiccion"] + (" (Senado)" if p.get("camara") == "Senado" else "")
        por[k] = por.get(k, 0) + 1
    print(f"{len(datos['proyectos'])} proyectos {por} → {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
