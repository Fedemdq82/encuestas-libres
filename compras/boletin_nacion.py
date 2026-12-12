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

from compras.rubros import resumir

RAIZ = Path(__file__).resolve().parent.parent
ALMACEN = RAIZ / "datos" / "compras" / "nacion" / "adjudicaciones.json"
SALIDA = RAIZ / "docs" / "app" / "datos" / "compras_nacion.json"
PARETO = 0.80

RE_OBJETO = re.compile(r"OBJETO(?: DE LA (?:CONTRATACI[OÓ]N|LICITACI[OÓ]N))?\s*:\s*(.+?)(?:\.\s+|\s+-\s+|\s+)(?=ADJUDICATARI|RENGL|EMPRESA|FIRMA|PROVEEDOR|TEXTO DEL AVISO|CLASE|LUGAR|CONSULTA|EXPEDIENTE|OBSERVACIONES|SE ENCUENTRA|PUESTA)", re.I | re.S)
# Montos: "$ 207.116.559,21", "($ 259.546.000,00)", "U$D 374.376,62", "$8.327699,89"
RE_MONTO = re.compile(r"(?P<moneda>U\$[SD]|USD|US\$|\$)\s*(?P<monto>\d[\d.]*(?:,\d{1,2})?)")
# Frase que introduce el monto total, para la cita.
RE_TOTAL = re.compile(r"(?:IMPORTE\s+TOTAL\s+ADJUDICADO|TOTAL\s+ADJUDICADO|MONTO\s+TOTAL(?:\s+ADJUDICADO)?|totalizando\s+la\s+suma)", re.I)
RE_INTRO = re.compile(r"(?:por\s+(?:un|el)\s+(?:importe|monto)(?:\s+total)?(?:\s+de)?|por\s+la\s+suma(?:\s+total)?(?:\s+de)?|IMPORTE(?:\s+TOTAL)?\s+ADJUDICADO\s*:?|TOTAL\s+ADJUDICADO\s*:?|MONTO\s+TOTAL[^:$]{0,40}:?|totalizando\s+la\s+suma\s+de)", re.I)
RE_QUIEN = [
    re.compile(r"(?:ADJUDICATARIO|PROVEEDOR ADJUDICADO|EMPRESA ADJUDICATARIA)\s*:\s*(?:RENGL[OÓ]N[^a-z]{0,20}a favor de\s+)?(?P<q>[^:(\-–]+?)(?=\s*(?:\(|CUIT|\.\s|\s[-–]\s|,|IMPORTE|MONTO|TOTAL|$))", re.I),
    re.compile(r"(?:a la firma(?: comercial)?|a favor de|firma comercial)\s*,?\s*(?P<q>[^,(]+?)(?=\s*(?:\(|,|CUIT|N[uú]mero de CUIT|por\s|el\s+[Rr]englón|$))"),
    re.compile(r"Oferente Adjudicado Monto Total Adjudicado\s+\S+\s+(?P<q>.+?)\s+CUIT", re.I),
]
DESCARTE = re.compile(r"FRACASAD|DEJAR SIN EFECTO|SIN EFECTO el presente|AMPLIACI[OÓ]N|REDETERMINACI[OÓ]N|DECLARA DESIERT", re.I)


def _numero(txt: str) -> float:
    if "," in txt:
        entero, dec = txt.rsplit(",", 1)
        return float(entero.replace(".", "") + "." + dec)
    return float(txt.replace(".", ""))


def _cita_desde(plano: str, desde: int) -> int:
    intro = list(RE_INTRO.finditer(plano, max(0, desde - 220), desde))
    return intro[-1].start() if intro else desde


def _monto(plano: str, una_firma: bool):
    """Un único monto total con su cita, o None si no queda claro.

    - Si el aviso dice un total ("IMPORTE TOTAL ADJUDICADO", "totalizando..."), se
      toma el monto que sigue. Con varias firmas, solo si ese total aparece una vez.
    - Si hay un solo monto, ese.
    - Si hay una sola firma y varios renglones sin total, se suman y la cita
      abarca todos los renglones (nota "suma de renglones").
    """
    montos = list(RE_MONTO.finditer(plano))
    if not montos:
        return None
    elegido = None
    tot = list(RE_TOTAL.finditer(plano))
    if tot and (una_firma or len(tot) == 1):
        despues = [m for m in montos if m.start() > tot[-1].start()]
        elegido = despues[0] if despues else None
    elif len({m.group("monto") for m in montos}) == 1:
        elegido = montos[0]
    elif una_firma and not tot and len({m.group("moneda") for m in montos}) == 1:
        inicio = _cita_desde(plano, montos[0].start())
        fin = montos[-1].end() + (1 if plano[montos[-1].end():montos[-1].end() + 1] == ")" else 0)
        if fin - inicio > 1500:
            return None
        total = round(sum(_numero(m.group("monto")) for m in montos), 2)
        moneda = "ARS" if montos[0].group("moneda") == "$" else "USD"
        return total, moneda, plano[inicio:fin].strip(), f"Suma de los {len(montos)} renglones del aviso"
    if not elegido:
        return None
    inicio = _cita_desde(plano, elegido.start())
    fin = elegido.end() + (1 if plano[elegido.end():elegido.end() + 1] == ")" else 0)
    moneda = "ARS" if elegido.group("moneda") == "$" else "USD"
    return _numero(elegido.group("monto")), moneda, plano[inicio:fin].strip(), None


def _quienes(plano: str) -> list[str]:
    for r in RE_QUIEN:
        nombres = []
        for m in r.finditer(plano):
            q = re.sub(r"\s+", " ", m.group("q")).strip(" ,;-–")
            if q.endswith(".") and not re.search(r"\b[A-Z]\.[A-Z]\.$", q):
                q = q.rstrip(".")
            elif re.search(r"\b[A-Z]\.[A-Z]$", q):
                q += "."
            q = re.sub(r"^(?:la\s+)?firma(?:\s+comercial)?\s+", "", q, flags=re.I)
            if re.search(r"a favor de", q, re.I):
                continue
            if 2 < len(q) < 90 and q.upper() not in {n.upper() for n in nombres}:
                nombres.append(q)
        if nombres:
            return nombres
    return []


def leer_aviso(aviso: dict, texto: str, url: str) -> dict:
    """Arma una adjudicación a partir del listado y el texto del aviso."""
    plano = re.sub(r"\s+", " ", texto or "").strip()
    obj = RE_OBJETO.search(plano)
    objeto = obj.group(1).strip().rstrip(".") if obj else (aviso.get("sumario") or "Sin descripción en el aviso")
    if objeto.isupper():
        objeto = objeto.capitalize()
    d = {
        "id": f"bo3-{aviso['id']}",
        "organismo": re.sub(r"\s+", " ", aviso.get("organismo") or "").strip(" -"),
        "procedimiento": re.sub(r"\s+", " ", aviso.get("norma") or "").strip(),
        "objeto": objeto[:300],
        "fecha_boletin": f"{aviso['fecha'][6:]}/{aviso['fecha'][4:6]}/{aviso['fecha'][:4]}",
        "fecha": f"{aviso['fecha'][:4]}-{aviso['fecha'][4:6]}-{aviso['fecha'][6:]}",
        "aviso": aviso["id"],
        "url": url,
        "texto": plano,
    }
    if DESCARTE.search(plano):
        d["descartado"] = True
        return d
    quienes = _quienes(plano)
    m = _monto(plano, len(quienes) == 1) if quienes else None
    if m:
        d.update({"adjudicatarios": quienes, "monto": m[0], "moneda": m[1], "cita": m[2]})
        if m[3]:
            d["nota"] = m[3]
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
    todas = []
    for g in json.loads(almacen.read_text(encoding="utf-8")).values():
        # Se vuelve a leer el texto guardado: las mejoras del lector valen también para lo ya bajado.
        aviso = {"id": g["aviso"], "fecha": g["fecha"].replace("-", ""), "organismo": g["organismo"],
                 "norma": g["procedimiento"], "sumario": None}
        todas.append(leer_aviso(aviso, g["texto"], g["url"]))
    # El mismo aviso suele publicarse varios días seguidos: queda el primero.
    vistos, unicas = set(), []
    for a in sorted(todas, key=lambda a: (a["fecha"], a["aviso"])):
        clave = (a["organismo"], a["procedimiento"], a.get("monto"))
        if clave in vistos:
            continue
        vistos.add(clave)
        unicas.append(a)
    todas = [a for a in unicas if not a.get("descartado")]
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
    def _texto(a):
        o = a.get("objeto") or ""
        return o if o and not o.startswith("Sin descripci") else (a.get("texto") or "")[:400]
    por_rubro = resumir(pesos, _texto)
    resumir([a for a in con_monto if a["moneda"] != "ARS"], _texto)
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
        "por_rubro": por_rubro,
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
