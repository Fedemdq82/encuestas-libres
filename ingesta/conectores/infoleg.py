"""Normativa nacional (InfoLEG) y provincial (SAIJ) desde datos.jus.gob.ar.

Son datasets completos que se actualizan con semanas de demora, así que
corren una vez por semana. Sirven para:
- InfoLEG: completar las normas nacionales con su texto actualizado y sus
  modificatorias (el Boletín Oficial ya da la novedad del día).
- SAIJ: leyes y decretos de las 24 jurisdicciones provinciales. Hasta que se
  sumen conectores propios de cada boletín provincial, es la única cobertura
  provincial con un formato común.
"""
from __future__ import annotations

from datetime import date
from typing import Iterator

from .. import http
from ..modelo import Item, Jurisdiccion, fecha_iso, slug
from . import ckan
from .base import Conector, Descarga

PORTAL = "https://datos.jus.gob.ar"


def clave_norma(tipo: str | None, numero: str | None, fecha: str | None) -> str | None:
    """'Decreto', '436', '2026-06-01' -> 'decreto-436-2026'. Sirve para detectar
    la misma norma llegada por dos fuentes distintas."""
    if not tipo or not numero:
        return None
    numero = numero.split("/")[0].strip()
    return slug(f"{tipo} {numero} {(fecha or '')[:4]}")


class Infoleg(Conector):
    nombre = "infoleg"
    descripcion = "Normativa nacional con texto actualizado y modificatorias (InfoLEG)"
    frecuencia = "semanal"
    paquete = "base-de-datos-legislativos-infoleg"

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        recurso = ckan.elegir_recurso(ckan.recursos(s, PORTAL, self.paquete),
                                      formatos=("ZIP", "CSV"), contiene="normativa-nacional")
        archivo = ckan.descargar_a_disco(s, recurso["url"])
        d, h = desde.isoformat(), hasta.isoformat()
        mas_reciente = ""
        for f in ckan.filas_csv(archivo):
            fecha = fecha_iso(f.get("fecha_boletin")) or fecha_iso(f.get("fecha_sancion"))
            mas_reciente = max(mas_reciente, fecha or "")
            if not f.get("id_norma") or not fecha or not (d <= fecha <= h):
                continue
            tipo, numero = f.get("tipo_norma"), f.get("numero_norma")
            norma = " ".join(filter(None, [tipo, numero])) or None
            yield Descarga(Item(
                fuente=self.nombre,
                id_externo=f["id_norma"],
                tipo="norma_vigente",
                titulo=f.get("titulo_resumido") or f.get("titulo_sumario") or norma or f["id_norma"],
                fecha=fecha,
                url=f.get("texto_original") or f.get("texto_actualizado")
                    or f"https://servicios.infoleg.gob.ar/infolegInternet/verNorma.do?id={f['id_norma']}",
                jurisdiccion=Jurisdiccion("nacional"),
                norma=norma,
                organismo=f.get("organismo_origen") or None,
                sumario_oficial=f.get("texto_resumido") or f.get("titulo_sumario") or None,
                url_texto=f.get("texto_actualizado") or f.get("texto_original") or None,
                extra={
                    "clave_norma": clave_norma(tipo, numero, fecha),
                    "modificada_por": f.get("modificada_por") or None,
                    "modifica_a": f.get("modifica_a") or None,
                },
            ))
        print(f"  [{self.nombre}] fecha más reciente en el dataset: {mas_reciente or 'ninguna'}")


class SaijProvincial(Conector):
    nombre = "saij_provincial"
    descripcion = "Leyes y decretos de las 24 jurisdicciones provinciales (SAIJ)"
    frecuencia = "semanal"
    paquete = "base-saij-de-normativa-provincial"

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        recurso = ckan.elegir_recurso(ckan.recursos(s, PORTAL, self.paquete),
                                      formatos=("CSV", "ZIP"), contiene="normativa-provincial")
        archivo = ckan.descargar_a_disco(s, recurso["url"])
        d, h = desde.isoformat(), hasta.isoformat()
        mas_reciente, columnas = "", None
        for f in ckan.filas_csv(archivo):
            columnas = columnas or list(f)
            provincia = f.get("provincia_nombre") or f.get("provincia")
            fecha = fecha_iso(f.get("fecha_publicacion")) or fecha_iso(f.get("fecha"))
            mas_reciente = max(mas_reciente, fecha or "")
            if not provincia or not fecha or not (d <= fecha <= h):
                continue
            tipo, numero = f.get("tipo_norma"), f.get("numero_norma")
            norma = " ".join(filter(None, [tipo, numero])) or None
            id_ext = f.get("id_norma") or f.get("id") or slug(f"{provincia} {norma} {fecha}")
            yield Descarga(Item(
                fuente=self.nombre,
                id_externo=id_ext,
                tipo="norma_vigente",
                titulo=f.get("nombre_norma") or f.get("titulo_resumido") or norma or id_ext,
                fecha=fecha,
                url=f.get("texto_actualizado") or f.get("texto_original")
                    or "https://www.saij.gob.ar/",
                jurisdiccion=Jurisdiccion("provincial", provincia=provincia.strip().title()),
                norma=norma,
                sumario_oficial=f.get("titulo_sumario") or f.get("titulo_resumido") or None,
                url_texto=f.get("texto_actualizado") or None,
                extra={
                    "estado_vigencia": f.get("estado_vigencia") or None,
                    # Prefijada con la provincia: los números se repiten entre
                    # jurisdicciones. Cruza con los boletines provinciales.
                    "clave_norma": (f"{slug(provincia)}/{clave}"
                                    if (clave := clave_norma(tipo, numero, fecha)) else None),
                },
            ))
        print(f"  [{self.nombre}] fecha más reciente en el dataset: {mas_reciente or 'ninguna'}; "
              f"columnas: {columnas}")
