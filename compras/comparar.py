"""Auditoría ciudadana de compras: precio unitario frente a una referencia.

Para cada ítem de config/compras_equivalencias.yaml compara la compra más
reciente con la anterior, en tres vistas que se muestran juntas:

1. Misma época: otra compra pública del mismo ítem con menos de 90 días de
   diferencia. No necesita ajuste. Si no hay, se dice "no encontrada".
2. Ajustada por inflación: el precio anterior multiplicado por la variación
   del IPC del INDEC (región del organismo) entre los dos meses.
3. En dólares oficiales: cada precio dividido por el tipo de cambio de
   referencia del BCRA (Com. A 3500) del día de adjudicación.

El resultado es un número ("X % por encima / por debajo de la referencia"),
nunca una calificación. Antes de escribir nada se verifica que cada texto
citado (descripción, cantidad y monto) aparezca tal cual en la página oficial
descargada.
"""
from __future__ import annotations

import gzip
import json
import re
import sys
from datetime import date
from pathlib import Path

import yaml

from compras import portal_tucuman

RAIZ = Path(__file__).resolve().parent.parent
EQUIVALENCIAS = RAIZ / "config" / "compras_equivalencias.yaml"
IPC = RAIZ / "datos" / "referencias" / "ipc_indec.csv"
DOLAR = RAIZ / "datos" / "referencias" / "dolar_bcra.csv"
SALIDA = RAIZ / "docs" / "app" / "datos" / "compras.json"
LISTADO = RAIZ / "datos" / "compras" / "tucuman" / "listado.yaml"

# Pareto: se audita en detalle el grupo de compras más grandes que suma este
# porcentaje del monto total; el resto queda listado con su fuente.
PARETO = 0.80

# Rubros grandes. Cada uno tiene su propio método (docs/COMPRAS.md).
RUBROS = {
    "bienes": {"nombre": "Bienes", "metodo": "Precio por unidad frente a otras compras del mismo ítem, ajustado por IPC y en dólares."},
    "obras": {"nombre": "Obras públicas", "metodo": "Precio de cada ítem del cómputo (m³ de hormigón, m² de pavimento) frente a otras obras, ajustado por el Índice del Costo de la Construcción; adicionales, redeterminaciones y plazos."},
    "servicios": {"nombre": "Servicios", "metodo": "Costo por hora o por m² frente al costo reconstruido con el convenio colectivo del rubro."},
}
# Rubro del portal -> rubro grande. Lo que no está acá queda sin clasificar.
RUBRO_PORTAL = {"LIBRERIA": "bienes", "NEUMATICOS": "bienes", "ROPA E INDUMENTARIA": "bienes",
                "LIMPIEZA ASEO Y FUMIGACION": "servicios",
                "MANTENIMIENTO Y REPARACION DE EDIFICIOS": "obras"}

FUENTE_IPC = "https://www.indec.gob.ar/ftp/cuadros/economia/serie_ipc_divisiones.csv"
FUENTE_DOLAR = "https://api.bcra.gob.ar/estadisticascambiarias/v1.0/Cotizaciones/USD"
MISMA_EPOCA_DIAS = 90

# Cobertura del portal: compras adjudicadas con montos publicados, por año de
# adjudicación. Contado el 2026-12-09 recorriendo las 64 páginas del listado
# "Compras adjudicadas" (313 compras; 284 con montos). Sirve para no leer un
# hueco de datos como buena o mala gestión.
COBERTURA = {
    "contado": "2026-12-09",
    "fuente": "https://compras.tucuman.gov.ar/ver_llamados_compras_avanzado.php?estado_compra=3",
    "por_anio": {"2009": 53, "2010": 59, "2011": 48, "2012": 12, "2013": 25, "2014": 47,
                 "2015": 30, "2016": 0, "2017": 0, "2018": 0, "2019": 0, "2020": 0,
                 "2021": 0, "2022": 8, "2023": 2, "2024": 0, "2025": 0, "2026": 0},
    "nota": ("Compras con montos por renglón publicados en la sección 'Compras adjudicadas'. "
             "Un año con 0 no quiere decir que no hubo compras: quiere decir que no las encontramos "
             "publicadas con montos en este portal."),
}


class CitaNoEncontrada(Exception):
    pass


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip()


def _csv(ruta: Path) -> list[list[str]]:
    filas = [l for l in ruta.read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    return [f.split(";") for f in filas[1:]]


def _num(s: str) -> float:
    return float(s.replace(".", "").replace(",", "."))


def cargar_ipc(ruta: Path = IPC) -> dict[tuple[str, str], float]:
    return {(p, r): _num(v) for p, r, v in _csv(ruta)}


def cargar_dolar(ruta: Path = DOLAR) -> dict[str, float]:
    return {f: _num(v) for f, v in _csv(ruta)}


def dolar_del_dia(tabla: dict[str, float], fecha: str) -> tuple[str, float]:
    """Cotización del día o, si ese día no hubo, la del último día hábil anterior."""
    previas = sorted(f for f in tabla if f <= fecha)
    if not previas:
        raise KeyError(f"No hay cotización del dólar para {fecha} ni días anteriores")
    return previas[-1], tabla[previas[-1]]


def texto_oficial(compra: dict) -> str:
    html = gzip.decompress((RAIZ / compra["original"]["ruta"]).read_bytes()).decode("latin-1")
    from bs4 import BeautifulSoup
    return normalizar(BeautifulSoup(html, "lxml").get_text(" "))


def verificar(cita: str, texto: str, donde: str) -> None:
    if normalizar(cita) not in texto:
        raise CitaNoEncontrada(f"{donde}: no aparece en la página oficial: {cita!r}")


def punto(compra: dict, renglon: int, contenido: float | None, texto: str) -> dict:
    """Un renglón de una compra, con su cita y su precio por unidad base."""
    r = next((x for x in compra["renglones"] if x["renglon"] == renglon), None)
    if r is None:
        raise KeyError(f"La compra {compra['id_compra']} no tiene renglón {renglon}")
    donde = f"compra {compra['id_compra']}, renglón {renglon}"
    verificar(r["descripcion"], texto, donde)
    adj = [a for a in r["adjudicatarios"] if a["monto"]]
    p = {
        "compra": compra["id_compra"],
        "organismo": compra["organismo"],
        "procedimiento": compra["procedimiento"],
        "expediente": compra["expediente"],
        "fecha": compra["fecha_adjudicacion"],
        "url": compra["url"],
        "url_pliego": compra["url_pliego"],
        "sha256": compra["original"]["sha256"],
        "renglon": renglon,
        "cita": {"descripcion": r["descripcion"]},
        "adjudicado": r["adjudicado"],
    }
    if not r["adjudicado"] or len(adj) != 1:
        p["motivo"] = "Renglón sin adjudicar o con más de un proveedor."
        return p
    a = adj[0]
    verificar(a["proveedor"], texto, donde)
    verificar(a["texto_cantidad"], texto, donde)
    verificar(a["texto_monto"], texto, donde)
    p["cita"].update({"proveedor": a["proveedor"], "cantidad": a["texto_cantidad"], "monto": a["texto_monto"]})
    p["proveedor"] = a["proveedor"]
    p["cantidad"] = a["cantidad"]
    p["monto"] = a["monto"]
    p["contenido"] = contenido
    if contenido:
        p["precio_unitario"] = round(a["monto"] / a["cantidad"] / contenido, 4)
    else:
        p["motivo"] = "La fuente no dice cuántas unidades trae cada unidad comprada."
    return p


def _desvio(valor: float, referencia: float) -> float:
    return round(100 * (valor / referencia - 1), 1)


def comparar_item(item: dict, compras: dict[int, dict], textos: dict[int, str],
                  ipc: dict, dolar: dict, region: str) -> dict:
    puntos = [punto(compras[c["compra"]], c["renglon"], c.get("contenido"), textos[c["compra"]])
              for c in item["compras"]]
    puntos.sort(key=lambda p: p["fecha"])
    salida = {k: item.get(k) for k in ("id", "nombre", "unidad", "comparabilidad", "nota",
                                       "propuesta_por", "revisada")}
    salida["puntos"] = puntos
    con_precio = [p for p in puntos if p.get("precio_unitario")]
    if len(con_precio) < 2:
        salida["comparable"] = False
        salida["motivo"] = next((p["motivo"] for p in puntos if p.get("motivo")),
                                "Hay una sola compra con precio.")
        return salida
    actual, anterior = con_precio[-1], con_precio[-2]
    dias = (date.fromisoformat(actual["fecha"]) - date.fromisoformat(anterior["fecha"])).days
    vistas = {}

    # 1. Misma época
    cercanas = [p for p in con_precio[:-1]
                if abs((date.fromisoformat(actual["fecha"]) - date.fromisoformat(p["fecha"])).days) <= MISMA_EPOCA_DIAS]
    if cercanas:
        ref = sorted(p["precio_unitario"] for p in cercanas)[len(cercanas) // 2]
        vistas["misma_epoca"] = {"referencia": ref, "desvio": _desvio(actual["precio_unitario"], ref),
                                 "casos": len(cercanas)}
    else:
        vistas["misma_epoca"] = {"referencia": None, "desvio": None, "casos": 0,
                                 "texto": f"No encontramos otra compra pública de este ítem con menos de {MISMA_EPOCA_DIAS} días de diferencia."}

    # 2. Inflación (IPC INDEC de la región)
    m_ant, m_act = anterior["fecha"][:7].replace("-", ""), actual["fecha"][:7].replace("-", "")
    i_ant, i_act = ipc[(m_ant, region)], ipc[(m_act, region)]
    factor = i_act / i_ant
    ref = anterior["precio_unitario"] * factor
    vistas["ipc"] = {"referencia": round(ref, 2), "desvio": _desvio(actual["precio_unitario"], ref),
                     "factor": round(factor, 4), "region": region,
                     "indice_anterior": {"periodo": m_ant, "valor": i_ant},
                     "indice_actual": {"periodo": m_act, "valor": i_act}, "fuente": FUENTE_IPC}

    # 3. Dólar oficial del día de adjudicación
    f_ant, d_ant = dolar_del_dia(dolar, anterior["fecha"])
    f_act, d_act = dolar_del_dia(dolar, actual["fecha"])
    u_ant, u_act = anterior["precio_unitario"] / d_ant, actual["precio_unitario"] / d_act
    vistas["dolar"] = {"anterior_usd": round(u_ant, 4), "actual_usd": round(u_act, 4),
                       "desvio": _desvio(u_act, u_ant),
                       "cotizacion_anterior": {"fecha": f_ant, "valor": d_ant},
                       "cotizacion_actual": {"fecha": f_act, "valor": d_act}, "fuente": FUENTE_DOLAR}

    desvios = [v["desvio"] for v in vistas.values() if v.get("desvio") is not None]
    salida.update({
        "comparable": True,
        "actual": actual["compra"], "anterior": anterior["compra"], "dias_entre_compras": dias,
        "vistas": vistas,
        # Si las vistas no coinciden en el signo, se avisa en vez de elegir una.
        "vistas_coinciden": len({d > 0 for d in desvios if abs(d) >= 0.5}) <= 1,
    })
    return salida


def mediana(xs: list[float]) -> float | None:
    xs = sorted(xs)
    if not xs:
        return None
    m = len(xs) // 2
    return xs[m] if len(xs) % 2 else round((xs[m - 1] + xs[m]) / 2, 1)


def pareto(compras: list[dict], corte: float = PARETO) -> None:
    """Marca las compras más grandes que juntas suman `corte` del monto total."""
    total = sum(c["total_adjudicado"] for c in compras) or 1
    acumulado = 0.0
    for c in sorted(compras, key=lambda c: -c["total_adjudicado"]):
        c["en_pareto"] = acumulado < corte * total
        acumulado += c["total_adjudicado"]
        c["participacion"] = round(100 * c["total_adjudicado"] / total, 1)


def organismos(compras: list[dict], items: list[dict]) -> list[dict]:
    """Nivel 1: tres indicadores por organismo."""
    salida = []
    for nombre in sorted({c["organismo"] for c in compras}):
        cs = [c for c in compras if c["organismo"] == nombre]
        ids = {c["id_compra"] for c in cs}
        con_pres = [c for c in cs if c.get("presupuesto_oficial")]
        adj = sum(c["total_adjudicado"] for c in con_pres)
        pres = sum(c["presupuesto_oficial"] for c in con_pres)
        comp = [i for i in items if i["comparable"] and i["actual"] in ids]
        altas = [i for i in comp if i["comparabilidad"] == "alta"]
        rubros = {}
        for c in cs:
            r = RUBRO_PORTAL.get(c.get("rubro") or "", "sin_clasificar")
            rubros.setdefault(r, []).append(c["id_compra"])
        salida.append({
            "id": re.sub(r"[^a-z0-9]+", "-", nombre.lower()).strip("-"),
            "nombre": nombre,
            "compras": sorted(ids),
            "total_adjudicado": round(sum(c["total_adjudicado"] for c in cs), 2),
            "indicadores": {
                "adjudicado_vs_presupuesto": {
                    "adjudicado": round(adj, 2), "presupuesto": round(pres, 2),
                    "desvio": _desvio(adj, pres) if pres else None, "compras": len(con_pres)},
                "desvio_mediano_precio": {
                    "ipc": mediana([i["vistas"]["ipc"]["desvio"] for i in altas]),
                    "dolar": mediana([i["vistas"]["dolar"]["desvio"] for i in altas]),
                    "items": len(altas),
                    "nota": "Solo ítems con comparabilidad alta."},
                "cobertura": {"compras_con_montos": len(cs),
                              "items_comparados": len(comp),
                              "items_sin_comparar": len([i for i in items if not i["comparable"] and i["puntos"][-1]["compra"] in ids])},
            },
            "rubros": rubros,
        })
    return salida


def armar(equivalencias: Path = EQUIVALENCIAS) -> dict:
    conf = yaml.safe_load(equivalencias.read_text(encoding="utf-8"))
    compras = portal_tucuman.cargar()
    textos = {i: texto_oficial(c) for i, c in compras.items()}
    ipc, dolar = cargar_ipc(), cargar_dolar()
    items = [comparar_item(it, compras, textos, ipc, dolar, conf["region_ipc"]) for it in conf["items"]]
    items.sort(key=lambda x: (not x["comparable"], -abs(x.get("vistas", {}).get("ipc", {}).get("desvio") or 0)))
    resumen_compras = [{k: c[k] for k in ("id_compra", "organismo", "procedimiento", "expediente",
                                          "fecha_adjudicacion", "url", "url_pliego")} |
                       {"sha256": c["original"]["sha256"],
                        "total_adjudicado": round(sum(a["monto"] or 0 for r in c["renglones"] for a in r["adjudicatarios"]), 2),
                        "renglones": len(c["renglones"])}
                       for c in sorted(compras.values(), key=lambda c: c["fecha_adjudicacion"])]
    listado = yaml.safe_load(LISTADO.read_text(encoding="utf-8")) if LISTADO.exists() else {}
    for c in resumen_compras:
        extra = listado.get(c["id_compra"]) or {}
        for k in ("presupuesto_oficial", "cita_presupuesto", "rubro", "tipo", "fuente", "sha256_listado", "consultado"):
            if k in extra:
                c[k if k != "fuente" else "fuente_listado"] = extra[k]
        if extra:
            c["presupuesto_verificado"] = "a mano"
    pareto(resumen_compras)
    return {"version": 2, "jurisdiccion": "Provincia de Tucumán", "pareto": PARETO, "rubros": RUBROS,
            "organismos": organismos(resumen_compras, items), "compras": resumen_compras,
            "items": items, "cobertura": COBERTURA,
            "metodologia": "https://github.com/fedemdq82/encuestas-libres/blob/main/docs/COMPRAS.md"}


def main() -> int:
    try:
        datos = armar()
    except CitaNoEncontrada as e:
        print(f"ERROR: {e}. No se escribió nada.", file=sys.stderr)
        return 1
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    comparables = [i for i in datos["items"] if i["comparable"]]
    print(f"{len(comparables)} ítems comparados, {len(datos['items']) - len(comparables)} sin comparar -> {SALIDA.relative_to(RAIZ)}")
    for i in comparables:
        v = i["vistas"]
        print(f"  {i['nombre']:<40} IPC {v['ipc']['desvio']:+7.1f} %   USD {v['dolar']['desvio']:+7.1f} %   ({i['comparabilidad']})")
    return 0
