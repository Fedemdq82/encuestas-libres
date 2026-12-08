"""Molde para boletines provinciales, municipales y comunales sin código nuevo.

Muchos boletines oficiales locales publican una página con un listado de
enlaces a cada norma. Para sumar uno alcanza con una entrada en
`config/fuentes.yaml`:

    - nombre: boletin_mendoza
      descripcion: Boletín Oficial de Mendoza
      nivel: provincial
      provincia: Mendoza
      url: https://.../listado
      selector_enlaces: "a.norma"          # CSS que encuentra cada norma
      patron_href: "/norma/\\d+"           # opcional: regex que debe cumplir el enlace
      tipo: norma_vigente                  # o proyecto_en_tramite, consulta_publica
      activo: true

El conector guarda cada enlace nuevo con su texto como título y la página de
destino como original (con su hash). La fecha es la de la descarga, porque
cada sitio la muestra distinto; si un sitio necesita más precisión, conviene
escribirle un conector propio como `boletin_oficial.py`.
"""
from __future__ import annotations

import re
from datetime import date
from typing import Iterator
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion, sha256
from .base import Conector, Descarga

MAX_ENLACES = 200


class PaginaListado(Conector):
    frecuencia = "diaria"

    def __init__(self, cfg: dict):
        self.cfg = cfg
        self.nombre = cfg["nombre"]
        self.descripcion = cfg.get("descripcion", self.nombre)
        self.frecuencia = cfg.get("frecuencia", "diaria")
        self.minimo_esperado_dia_habil = 0

    def enlaces(self, html: str) -> list[tuple[str, str]]:
        soup = BeautifulSoup(html, "lxml")
        patron = re.compile(self.cfg["patron_href"]) if self.cfg.get("patron_href") else None
        vistos, out = set(), []
        for a in soup.select(self.cfg.get("selector_enlaces", "a[href]")):
            href = urljoin(self.cfg["url"], a.get("href", ""))
            texto = a.get_text(" ", strip=True)
            if not texto or href in vistos or (patron and not patron.search(href)):
                continue
            vistos.add(href)
            out.append((href, texto))
        return out[:MAX_ENLACES]

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        juris = Jurisdiccion(self.cfg.get("nivel", "provincial"), self.cfg.get("provincia"),
                             self.cfg.get("municipio"))
        for href, texto in self.enlaces(http.get(s, self.cfg["url"]).text):
            item = Item(
                fuente=self.nombre,
                id_externo=sha256(href)[:16],
                tipo=self.cfg.get("tipo", "norma_vigente"),
                titulo=texto[:300],
                fecha=hasta.isoformat(),
                url=href,
                jurisdiccion=juris,
                url_texto=href,
            )
            if self.ya_guardado(item.id_externo):
                continue
            r = http.get(s, href)
            ext = "pdf" if "pdf" in r.headers.get("content-type", "") else "html"
            if ext == "html":
                item.texto = BeautifulSoup(r.text, "lxml").get_text("\n", strip=True)[:200_000]
            yield Descarga(item, r.content, ext)
