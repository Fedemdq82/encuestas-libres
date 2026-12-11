"""Proyectos parlamentarios del portal de datos abiertos de Diputados.

Portal CKAN en https://datos.hcdn.gob.ar (licencia Creative Commons
Attribution). El paquete `proyectos-parlamentarios` trae un CSV con todos los
proyectos, de ambas cámaras de origen, con columnas PROYECTO_ID, TITULO,
PUBLICACION_FECHA, CAMARA_ORIGEN, EXP_DIPUTADOS, EXP_SENADO, TIPO y AUTOR.
Se baja entero y se quedan las filas publicadas desde la última corrida.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Iterator

from .. import http
from ..modelo import Item, Jurisdiccion, fecha_iso
from . import ckan
from .base import Conector, Descarga

PORTAL = "https://datos.hcdn.gob.ar"
PAQUETE = "proyectos-parlamentarios"
URL_PROYECTO = "https://www.hcdn.gob.ar/proyectos/proyecto.jsp?exp={exp}"

RE_EXP = re.compile(r"(\d+)\s*[-/]\s*([A-Z]{1,3})\s*[-/]\s*(\d{2,4})", re.IGNORECASE)


def normalizar_expediente(valor: str | None) -> str | None:
    """'1361-D-2026', '1361/D/26' -> '1361-D-2026'."""
    m = RE_EXP.search(valor or "")
    if not m:
        return None
    anio = m.group(3)
    if len(anio) == 2:
        anio = "20" + anio
    return f"{int(m.group(1))}-{m.group(2).upper()}-{anio}"


def _na(v: str | None) -> str | None:
    v = (v or "").strip()
    return None if not v or v.upper() == "NA" else v


def fila_a_item(fila: dict) -> Item | None:
    pid, titulo = _na(fila.get("proyecto_id")), _na(fila.get("titulo"))
    fecha = fecha_iso(fila.get("publicacion_fecha"))
    if not pid or not titulo or not fecha:
        return None
    exp = normalizar_expediente(fila.get("exp_diputados")) or normalizar_expediente(fila.get("exp_senado"))
    camara = _na(fila.get("camara_origen")) or ""
    tipo_proyecto = (_na(fila.get("tipo")) or "").upper()
    return Item(
        fuente="hcdn",
        id_externo=pid,
        tipo="proyecto_en_tramite",
        titulo=titulo,
        fecha=fecha,
        url=URL_PROYECTO.format(exp=exp) if exp and "-D-" in exp else "https://www.hcdn.gob.ar/proyectos/",
        jurisdiccion=Jurisdiccion("nacional"),
        norma=f"Proyecto de {tipo_proyecto.lower()} {exp or pid}".strip(),
        organismo=("Honorable Senado de la Nación" if camara.lower().startswith("senado")
                   else "Honorable Cámara de Diputados de la Nación"),
        sumario_oficial=titulo,
        extra={
            "expediente": exp,
            "tipo_proyecto": tipo_proyecto or None,
            "autor": _na(fila.get("autor")),
            "camara_origen": camara or None,
        },
    )


class Hcdn(Conector):
    nombre = "hcdn"
    descripcion = "Proyectos de ley, resolución y declaración (datos abiertos de Diputados)"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 0  # el CSV se actualiza con demora variable

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        recurso = ckan.elegir_recurso(ckan.recursos(s, PORTAL, PAQUETE), formatos=("CSV",))
        archivo = ckan.descargar_a_disco(s, recurso["url"])
        d, h = desde.isoformat(), hasta.isoformat()
        for fila in ckan.filas_csv(archivo):
            item = fila_a_item(fila)
            if item and (self.ultima_fecha_fuente or "") < item.fecha:
                # Hasta qué fecha llega el archivo: el portal se actualiza con
                # semanas de demora y sin esto solo se vería "no trajo nada".
                self.ultima_fecha_fuente = item.fecha
            if item and d <= item.fecha <= h:
                item.extra["recurso_ckan"] = recurso["url"]
                yield Descarga(item, None)
