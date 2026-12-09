"""Concejo Deliberante de San Miguel de Tucumán (hcdtucuman.com.ar).

El sitio es un WordPress. Los órdenes del día y temarios de cada sesión se
suben como PDF a la biblioteca de medios, que WordPress expone en su API
pública:

    /wp-json/wp/v2/media?mime_type=application/pdf&after=AAAA-MM-DDT00:00:00

El orden del día lista los proyectos de ordenanza, resolución y
comunicación que trata cada sesión. Se toma cada PDF nuevo; la
clasificación con IA decide después cuáles merecen ficha.
"""
from __future__ import annotations

import html
from datetime import date
from typing import Iterator

from .. import http
from ..modelo import Item, Jurisdiccion
from .base import Conector, Descarga

BASE = "https://hcdtucuman.com.ar"
MEDIOS = (BASE + "/wp-json/wp/v2/media?mime_type=application/pdf&per_page=50&page={pagina}"
          "&after={desde}T00:00:00&before={hasta}T23:59:59&orderby=date&order=desc"
          "&_fields=id,date,title,source_url,post")
MAX_PAGINAS = 5


class ConcejoSmt(Conector):
    nombre = "concejo_smt"
    descripcion = "Concejo Deliberante de San Miguel de Tucumán: órdenes del día y documentos de sesión"
    frecuencia = "diaria"

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        juris = Jurisdiccion("municipal", provincia="Tucumán", municipio="San Miguel de Tucumán")
        for pagina in range(1, MAX_PAGINAS + 1):
            r = http.get(s, MEDIOS.format(pagina=pagina, desde=desde.isoformat(), hasta=hasta.isoformat()))
            medios = r.json()
            for m in medios:
                id_ext = str(m["id"])
                if self.ya_guardado(id_ext):
                    continue
                titulo = html.unescape((m.get("title") or {}).get("rendered") or "") or id_ext
                url = m["source_url"]
                pdf = http.get(s, url)
                es_orden = any(p in titulo.lower() for p in ("orden del d", "temario"))
                yield Descarga(Item(
                    fuente=self.nombre,
                    id_externo=id_ext,
                    tipo="proyecto_en_tramite",
                    titulo=titulo[:300],
                    fecha=(m.get("date") or hasta.isoformat())[:10],
                    url=url,
                    jurisdiccion=juris,
                    organismo="Concejo Deliberante de San Miguel de Tucumán",
                    url_texto=url,
                    extra={"documento": "orden_del_dia" if es_orden else "documento",
                           "entrada_wp": m.get("post")},
                ), pdf.content, "pdf")
            if len(medios) < 50 or int(r.headers.get("X-WP-TotalPages", pagina)) <= pagina:
                break
