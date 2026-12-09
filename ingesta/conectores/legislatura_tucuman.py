"""Legislatura de Tucumán: sesiones con sus documentos.

El sitio publica las sesiones en un servicio JSON público (el mismo que usa
la página de sesiones):

    /carganoticiasback/module_noticias/sesiones?limit=N&page=1&order=desc

Cada sesión trae `sesiones_pdfs` (nómina de asuntos entrados, orden del día,
y a veces otros) y `asuntos` (texto HTML, por ejemplo los asuntos
sancionados). La nómina de asuntos entrados es la lista de proyectos nuevos
que toman estado parlamentario: es el equivalente provincial de los
proyectos de Diputados y Senado.

El buscador de expedientes (/consultaexpedientes) usa otro servicio que
todavía no se relevó; queda como mejora.
"""
from __future__ import annotations

from datetime import date
from typing import Iterator
from urllib.parse import quote

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion
from .base import Conector, Descarga

BASE = "https://legislaturadetucuman.gob.ar"
SESIONES = BASE + "/carganoticiasback/module_noticias/sesiones?limit={n}&page=1&order=desc"
PROVINCIA = "Tucumán"
PREFIJO_DISCO = "/home/apps/FILES-CargaNoticias"
NOMBRES_DOC = {"nomina": "Nómina de asuntos entrados", "ordendeldia": "Orden del día",
               "diariosesion": "Diario de sesión", "versiontaq": "Versión taquigráfica"}


def reparar(texto: str) -> str:
    """El servicio devuelve algunos nombres con doble codificación
    ('NÃ³mina'). Si se puede deshacer, se deshace."""
    try:
        return texto.encode("latin-1").decode("utf-8")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return texto


def url_pdf(doc: dict) -> str:
    """Como arma el enlace la propia página: la ruta en disco sin el prefijo
    del servidor. El nombre se usa tal cual viene (con su doble codificación),
    porque así está guardado el archivo."""
    ruta = (doc.get("ruta") or "").replace(PREFIJO_DISCO, "") \
        or (doc.get("rutaBase") or "/pdfs") + (doc.get("url") or "")
    return BASE + quote(ruta, safe="/()-_.")


def sesiones(datos: dict) -> list[dict]:
    d = datos.get("data") or {}
    return d.get("data") if isinstance(d, dict) else d or []


def texto_html(html: str) -> str:
    return BeautifulSoup(html or "", "lxml").get_text("\n", strip=True)


class LegislaturaTucuman(Conector):
    nombre = "legislatura_tucuman"
    descripcion = "Legislatura de Tucumán: nóminas de asuntos entrados, órdenes del día y asuntos sancionados"
    frecuencia = "diaria"

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        juris = Jurisdiccion("provincial", provincia=PROVINCIA)
        d, h = desde.isoformat(), hasta.isoformat()
        for ses in sesiones(http.get(s, SESIONES.format(n=20)).json()):
            fecha = ses.get("fechainicio") or ""
            if not (d <= fecha <= h):
                continue
            nombre_ses = f"Sesión {(ses.get('tipo') or '').lower()} del {fecha}".replace("  ", " ")
            base_extra = {"sesion_id": ses.get("idsesion"), "sesion_tipo": ses.get("tipo")}
            for doc in ses.get("sesiones_pdfs") or []:
                id_ext = f"pdf-{doc['id']}"
                if self.ya_guardado(id_ext):
                    continue
                url = url_pdf(doc)
                tipo_doc = doc.get("tipo") or "documento"
                r = http.get(s, url)
                yield Descarga(Item(
                    fuente=self.nombre,
                    id_externo=id_ext,
                    tipo="proyecto_en_tramite",
                    titulo=f"{NOMBRES_DOC.get(tipo_doc, tipo_doc.capitalize())}, {nombre_ses}",
                    fecha=doc.get("fecha") or fecha,
                    url=url,
                    jurisdiccion=juris,
                    organismo="Legislatura de Tucumán",
                    url_texto=url,
                    extra={**base_extra, "documento": tipo_doc, "archivo": reparar(doc.get("nombre") or "")},
                ), r.content, "pdf")
            for asunto in ses.get("asuntos") or []:
                id_ext = f"asunto-{asunto.get('idasunto')}"
                html = asunto.get("textoasunto") or ""
                if not html or self.ya_guardado(id_ext):
                    continue
                texto = texto_html(html)
                encabezado = " ".join(texto.split("\n")[:2])[:120]
                yield Descarga(Item(
                    fuente=self.nombre,
                    id_externo=id_ext,
                    tipo="proyecto_en_tramite",
                    titulo=f"{encabezado or 'Asuntos'}, {nombre_ses}",
                    fecha=fecha,
                    url=BASE + "/sesiones",
                    jurisdiccion=juris,
                    organismo="Legislatura de Tucumán",
                    texto=texto,
                    extra={**base_extra, "documento": "asuntos"},
                ), html.encode("utf-8"), "html")
