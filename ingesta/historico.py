"""Descarga histórica sin IA, para explorar la información antes de fijar
categorías ("separadores") y medir tiempos de tramitación.

    python -m ingesta historico --desde 2021-01-01

Escribe en `historico/` un CSV comprimido por fuente, con todas las columnas
que publica la fuente (los textos largos se recortan) y `resumen.json` con
columnas, cantidad de filas y fecha más antigua y más reciente de cada uno.
No genera items ni llama a la IA: es material de análisis.

Fuentes:
- InfoLEG (normas nacionales) y SAIJ (normas provinciales), datos.jus.gob.ar.
- Datos abiertos de Diputados: proyectos y los datasets de trámite que haya
  (giros, dictámenes, sanciones, votaciones). Solo responde desde Argentina.
- Legislatura de Tucumán: expedientes legislativos (servicio público del
  buscador de expedientes).
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import traceback
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable, Iterator

from . import http
from .conectores import ckan, senado
from .modelo import fecha_iso

SALIDA = Path("historico")
MAX_TEXTO = 600
MAX_LISTA = 6000  # listas como el historial de trámites: se necesitan enteras para medir tiempos
JUS = "https://datos.jus.gob.ar"
HCDN = "https://datos.hcdn.gob.ar"
TUCUMAN_EXPEDIENTES = ("https://legislaturadetucuman.gob.ar/expedientedigital-back/expedientes/"
                       "expediente-legislativo?page={pagina}&limit={limite}")
RE_TRAMITE = re.compile(r"giro|dictam|sancion|tramite|movimiento|votacion|sesion|ley|comision|orden|"
                        r"expediente|resultado",
                        re.IGNORECASE)


def fecha_de(fila: dict) -> str | None:
    """La primera columna de fecha que se pueda leer (publicación, sanción, etc.)."""
    preferidas = [k for k in fila if "publicacion" in k and "fecha" in k] + \
                 [k for k in fila if "fecha" in k or k.endswith("_at") or k == "createdat"]
    for k in preferidas:
        v = fila.get(k)
        f = fecha_iso(v if isinstance(v, str) else None) if v else None
        if f:
            return f
    return None


def _plano(fila: dict, prefijo: str = "") -> dict:
    out = {}
    for k, v in fila.items():
        clave = f"{prefijo}{k}".lower()
        if isinstance(v, dict):
            out.update(_plano(v, clave + "."))
        elif isinstance(v, list):
            out[clave] = json.dumps(v, ensure_ascii=False)[:MAX_LISTA]
        else:
            texto = "" if v is None else str(v)
            out[clave] = texto[:MAX_TEXTO]
    return out


def exportar(nombre: str, filas: Iterable[dict], desde: str) -> dict:
    """Guarda las filas con fecha >= desde (o sin fecha reconocible)."""
    SALIDA.mkdir(exist_ok=True)
    destino = SALIDA / f"{nombre}.csv.gz"
    columnas: list[str] | None = None
    n, sin_fecha, minima, maxima = 0, 0, "", ""
    with gzip.open(destino, "wt", encoding="utf-8", newline="") as f:
        w = None
        for fila in filas:
            fila = _plano(fila)
            fecha = fecha_de(fila)
            if fecha and fecha < desde:
                continue
            if not fecha:
                sin_fecha += 1
            else:
                minima = min(minima or fecha, fecha)
                maxima = max(maxima, fecha)
            if w is None:
                columnas = list(fila)
                w = csv.DictWriter(f, fieldnames=columnas + ["_fecha"], extrasaction="ignore")
                w.writeheader()
            fila["_fecha"] = fecha or ""
            w.writerow(fila)
            n += 1
    res = {"filas": n, "sin_fecha": sin_fecha, "desde": minima, "hasta": maxima,
           "columnas": columnas or [], "bytes": destino.stat().st_size}
    print(f"  {nombre}: {n} filas ({minima} a {maxima}), {res['bytes'] // 1024} KB")
    return res


def filas_ckan(s, portal: str, paquete: str, contiene: str | None = None) -> Iterator[dict]:
    recurso = ckan.elegir_recurso(ckan.recursos(s, portal, paquete), formatos=("CSV", "ZIP"),
                                  contiene=contiene)
    print(f"  recurso: {recurso.get('name')} {recurso.get('url')}")
    yield from ckan.filas_csv(ckan.descargar_a_disco(s, recurso["url"]))


def recursos_votaciones(s, desde_periodo: int = 139) -> dict[str, callable]:
    """Votaciones nominales de Diputados: un CSV de cabecera (cada votación) y
    otro de detalle (cada legislador) por período legislativo. El período 139
    empieza en 2021."""
    tareas = {}
    for r in ckan.recursos(s, HCDN, "votaciones_nominales"):
        nombre = r.get("name") or ""
        print(f"    recurso: {nombre} [{r.get('format')}] {r.get('last_modified') or r.get('created')}")
        m = re.search(r"(\d{3})", nombre)
        if (r.get("format") or "").upper() not in ("CSV", "ZIP") or (m and int(m.group(1)) < desde_periodo):
            continue
        clave = "hcdn--votaciones--" + re.sub(r"[^a-z0-9]+", "-", ckan._norm(nombre)).strip("-")
        tareas[clave] = (lambda url=r["url"]: ckan.filas_csv(ckan.descargar_a_disco(s, url)))
    print(f"  votaciones nominales: {len(tareas)} archivos desde el período {desde_periodo}")
    return tareas


def paquetes_hcdn(s) -> list[str]:
    nombres = http.get(s, f"{HCDN}/api/3/action/package_list").json()["result"]
    print(f"  datasets de Diputados ({len(nombres)}): {', '.join(nombres)}")
    return nombres


def expedientes_tucuman(s, limite: int = 100) -> Iterator[dict]:
    """El servicio devuelve como máximo 100 por página e informa totalPages."""
    total_paginas = 1
    pagina = 1
    while pagina <= total_paginas:
        datos = http.get(s, TUCUMAN_EXPEDIENTES.format(pagina=pagina, limite=limite)).json()
        cuerpo = datos.get("data") or {}
        filas = cuerpo.get("data") if isinstance(cuerpo, dict) else cuerpo
        if pagina == 1 and isinstance(cuerpo, dict):
            total_paginas = int(cuerpo.get("totalPages") or 1)
            print(f"  {cuerpo.get('total')} expedientes en {total_paginas} páginas")
        if not filas:
            break
        yield from filas
        pagina += 1


def proyectos_senado(desde: str, hasta: date | None = None) -> Iterator[dict]:
    """Proyectos ingresados por Mesa de Entradas del Senado, consultados de a un
    mes (el buscador pagina dentro de una sesión y tiene un tope de páginas)."""
    inicio = date.fromisoformat(desde).replace(day=1)
    hasta = hasta or date.today()
    con = senado.Senado()
    while inicio <= hasta:
        fin = min((inicio.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1), hasta)
        n = 0
        for d in con.descargar(inicio, fin):
            it = d.item
            n += 1
            yield {"expediente": it.extra.get("expediente") or it.id_externo,
                   "tipo_proyecto": it.extra.get("tipo_proyecto"), "autor": it.extra.get("autor"),
                   "exp_hcd": it.extra.get("exp_hcd"), "titulo": it.titulo,
                   "extracto": it.sumario_oficial, "fecha": it.fecha, "url": it.url}
        print(f"    {inicio:%Y-%m}: {n} proyectos")
        inicio = fin + timedelta(days=1)


def main(desde: str, fuentes: list[str] | None = None) -> int:
    s = http.sesion()
    tareas = {
        "infoleg": lambda: filas_ckan(s, JUS, "base-de-datos-legislativos-infoleg"),
        "saij_provincial": lambda: filas_ckan(s, JUS, "base-saij-de-normativa-provincial",
                                              "normativa-provincial"),
        "hcdn_proyectos": lambda: filas_ckan(s, HCDN, "proyectos-parlamentarios"),
        "tucuman_expedientes": lambda: expedientes_tucuman(s),
        "senado_proyectos": lambda: proyectos_senado(max(desde, "2026-01-01")),
    }
    resumen_path = SALIDA / "resumen.json"
    resumen = json.loads(resumen_path.read_text(encoding="utf-8")) if resumen_path.exists() else {}
    errores = 0
    if not fuentes or "hcdn_tramite" in fuentes:
        try:
            for p in paquetes_hcdn(s):
                if p not in ("proyectos-parlamentarios", "votacionesnominales", "votaciones_nominales") \
                        and RE_TRAMITE.search(p):
                    tareas[f"hcdn--{p}"] = (lambda p=p: filas_ckan(s, HCDN, p))
            tareas.update(recursos_votaciones(s))
        except http.SoloDesdeArgentina as e:
            print(f"  OMITIDO hcdn: {e}")
    for nombre, tarea in tareas.items():
        if fuentes and not any(nombre.startswith(f) or (f == "hcdn_tramite" and nombre.startswith("hcdn--"))
                               for f in fuentes):
            continue
        print(f"[{nombre}]")
        try:
            resumen[nombre] = exportar(nombre, tarea(), desde)
        except http.SoloDesdeArgentina as e:
            print(f"  OMITIDO: {e}")
            resumen[nombre] = {"omitido": str(e)}
        except Exception as e:  # noqa: BLE001 - se informa y se sigue con las demás
            errores += 1
            traceback.print_exc()
            resumen[nombre] = {"error": f"{type(e).__name__}: {e}"}
    SALIDA.mkdir(exist_ok=True)
    resumen_path.write_text(json.dumps(resumen, ensure_ascii=False, indent=2), encoding="utf-8")
    return 1 if errores else 0
