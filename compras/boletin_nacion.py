"""Compras del Estado nacional: adjudicaciones publicadas en la tercera
sección (contrataciones) del Boletín Oficial de la Nación.

    python -m compras nacion [DIAS]   -> baja las adjudicaciones de los últimos DIAS hábiles (30 por defecto)
    python -m compras                 -> además arma docs/app/datos/compras_nacion.json

Solo se toma el rubro "ADJUDICACIONES" (no preadjudicaciones ni dictámenes).
Cada monto sale de una cita textual del aviso ("IMPORTE ADJUDICADO: $ ...").
Si el aviso no tiene un único adjudicatario con su importe en ese formato, se
guarda igual, sin monto, y la app lo lista aparte con el enlace al aviso.

El Boletín nacional responde desde los servidores de GitHub (la corrida
diaria), no desde todas las redes.
"""
from __future__ import annotations

import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ALMACEN = RAIZ / "datos" / "compras" / "nacion" / "adjudicaciones.json"
SALIDA = RAIZ / "docs" / "app" / "datos" / "compras_nacion.json"
PARETO = 0.80

RE_OBJETO = re.compile(r"OBJETO\s*:\s*(.+?)(?:\.\s+|\s+)(?=ADJUDICATARI|RENGL|EMPRESA|FIRMA|PROVEEDOR)", re.I | re.S)
RE_ADJ = re.compile(
    r"(?:ADJUDICATARIO|EMPRESA ADJUDICATARIA|FIRMA ADJUDICATARIA|PROVEEDOR)\s*:\s*(?P<quien>[^:]+?)[.,;]?\s+"
    r"(?P<cita>(?:IMPORTE|MONTO|PRECIO)(?: TOTAL)?(?: ADJUDICADO)?\s*:?\s*(?P<moneda>\$|U\$S|USD|US\$)\s*(?P<monto>\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?))",
    re.I | re.S,
)


def _numero(txt: str) -> float:
    return float(txt.replace(".", "").replace(",", "."))


def leer_aviso(aviso: dict, texto: str, url: str) -> dict:
    """Arma una adjudicación a partir del listado y el texto del aviso."""
    plano = re.sub(r"\s+", " ", texto or "").strip()
    obj = RE_OBJETO.search(plano)
    adj = RE_ADJ.findall(plano)
    m = RE_ADJ.search(plano)
    d = {
        "id": f"bo3-{aviso['id']}",
        "organismo": re.sub(r"\s+", " ", aviso.get("organismo") or "").strip(" -"),
        "procedimiento": re.sub(r"\s+", " ", aviso.get("norma") or "").strip(),
        "objeto": (obj.group(1).strip().rstrip(".").capitalize() if obj else (aviso.get("sumario") or "Sin descripción en el aviso")),
        "fecha_boletin": f"{aviso['fecha'][6:]}/{aviso['fecha'][4:6]}/{aviso['fecha'][:4]}",
        "fecha": f"{aviso['fecha'][:4]}-{aviso['fecha'][4:6]}-{aviso['fecha'][6:]}",
        "aviso": aviso["id"],
        "url": url,
        "texto": plano,
    }
    if m and len(adj) == 1:
        d.update({
            "adjudicatarios": [m.group("quien").strip().rstrip(".,")],
            "monto": _numero(m.group("monto")),
            "moneda": "ARS" if m.group("moneda") == "$" else "USD",
            "cita": m.group("cita").strip(),
        })
    return d


def _guardar(guardadas: dict) -> None:
    ALMACEN.parent.mkdir(parents=True, exist_ok=True)
    ALMACEN.write_text(json.dumps(guardadas, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def descargar(dias: int = 30, hoy: date | None = None) -> int:
    from ingesta import http
    from ingesta.conectores.boletin_oficial import BASE, BoletinOficial, parsear_detalle

    guardadas = json.loads(ALMACEN.read_text(encoding="utf-8")) if ALMACEN.exists() else {}
    con = BoletinOficial.__new__(BoletinOficial)
    s = http.sesion()
    hoy = hoy or date.today()
    dia, habiles, nuevas = hoy, 0, 0
    while habiles < dias:
        if dia.weekday() < 5:
            habiles += 1
            avisos, completo = con.listar_dia(s, dia, seccion="tercera")
            if not completo:
                print(f"  [compras nación] listado del {dia} posiblemente incompleto")
            for a in avisos:
                if not (a.get("rubro") or "").upper().startswith("ADJUDICACIONES"):
                    continue
                clave = f"bo3-{a['id']}"
                if clave in guardadas:
                    continue
                url = f"{BASE}/detalleAviso/tercera/{a['id']}/{a['fecha']}"
                texto = parsear_detalle(http.get(s, url).text) or ""
                guardadas[clave] = leer_aviso(a, texto, url)
                nuevas += 1
            # Se guarda día por día: si la corrida se corta, lo bajado no se pierde.
            _guardar(guardadas)
            print(f"  [compras nación] {dia}: {len(guardadas)} adjudicaciones guardadas", file=sys.stderr, flush=True)
        dia -= timedelta(days=1)
    _guardar(guardadas)
    print(f"{nuevas} adjudicaciones nacionales nuevas; {len(guardadas)} guardadas", file=sys.stderr)
    return nuevas


def armar(almacen: Path = ALMACEN, anio: int | None = None) -> dict | None:
    if not almacen.exists():
        return None
    todas = list(json.loads(almacen.read_text(encoding="utf-8")).values())
    if anio:
        todas = [a for a in todas if a["fecha"].startswith(str(anio))]
    for a in todas:
        if a.get("cita") and a["cita"] not in a["texto"]:
            raise ValueError(f"{a['id']}: la cita no está en el texto del aviso")
    con_monto = [dict(a, decreto=a["procedimiento"] or "Aviso", boletin="") for a in todas if a.get("monto") is not None]
    pesos = sorted((a for a in con_monto if a["moneda"] == "ARS"), key=lambda a: -a["monto"])
    total = sum(a["monto"] for a in pesos)
    acum = 0.0
    for a in pesos:
        a["en_pareto"] = acum < PARETO * total
        acum += a["monto"]
        a["participacion"] = round(100 * a["monto"] / total, 1) if total else 0
    for a in con_monto:
        a.pop("texto", None)
    sin_monto = sorted(({k: a[k] for k in ("id", "organismo", "procedimiento", "objeto", "url", "fecha_boletin")}
                        for a in todas if a.get("monto") is None), key=lambda a: a["id"])
    fechas = sorted(a["fecha"] for a in todas)
    return {
        "version": 1,
        "jurisdiccion": "Nación",
        "anio": int(fechas[-1][:4]) if fechas else date.today().year,
        "fuente": "https://www.boletinoficial.gob.ar/seccion/tercera",
        "desde": fechas[0] if fechas else None,
        "buscado": fechas[-1] if fechas else None,
        "pareto": PARETO,
        "total_ars": round(total, 2),
        "adjudicaciones": pesos,
        "en_dolares": sorted((a for a in con_monto if a["moneda"] != "ARS"), key=lambda a: -a["monto"]),
        "organismos": [],
        "sin_adjudicacion_publicada": [],
        "sin_monto_legible": sin_monto,
    }


def main() -> int:
    datos = armar()
    if datos is None:
        print("Sin adjudicaciones nacionales descargadas todavía", file=sys.stderr)
        return 0
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(datos['adjudicaciones'])} adjudicaciones nacionales en pesos; "
          f"{len(datos['sin_monto_legible'])} sin monto legible", file=sys.stderr)
    return 0
