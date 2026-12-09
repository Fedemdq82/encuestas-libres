"""Boletín Oficial de la Provincia de Tucumán (boletin.tucuman.gob.ar).

La portada del boletín se arma con un servicio JSON público que devuelve la
última edición agrupada por tipo de aviso:

    /api/frontend/GetAvisosFromTodayBoletin/2   normas (leyes, decretos,
                                                acordadas, resoluciones, varios)
    /api/frontend/GetAvisosFromTodayBoletin/1   licitaciones, edictos y avisos
                                                de terceros (no se ingesta)

Cada aviso trae su texto en `sumario` y un enlace al detalle
(/Aviso/Detalle/<id>/<clase>), que se guarda como original. El servicio solo
da la última edición; la corrida diaria la toma cada mañana. Para recuperar
días salteados está el buscador /Aviso/Search (MinDate/MaxDate), pendiente.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Iterator

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion, slug
from .base import Conector, Descarga
from .infoleg import clave_norma

BASE = "https://boletin.tucuman.gob.ar"
PROVINCIA = "Tucumán"
CLASES = (2,)

RE_NORMA = re.compile(
    r"^(?P<tipo>LEY|DECRETO(?:\s+ACUERDO)?|RESOLUCI[OÓ]N(?:ES)?|ACORDADA|DISPOSICI[OÓ]N(?:ES)?)"
    r"\s+N[°ºo.]*\s*(?P<numero>[\d.]+(?:/\d+)?)"
    r"(?:\s*\((?P<organismo>[^)]+)\))?"
    r"(?:.*?\bdel?\s+(?P<fecha>\d{1,2}/\d{1,2}/\d{4}))?",
    re.IGNORECASE,
)
TIPOS_SINGULAR = {"resoluciones": "Resolución", "resolucion": "Resolución", "resolución": "Resolución",
                  "disposiciones": "Disposición", "disposicion": "Disposición"}


def norma_de_titulo(titulo: str, fecha_aviso: str) -> dict:
    """'DECRETO N° 2898/3 (SH) del 18/11/2026' -> tipo, número, organismo y
    clave para cruzar con otras fuentes (prefijada con la provincia, porque
    los números se repiten entre jurisdicciones)."""
    m = RE_NORMA.match((titulo or "").strip())
    if not m:
        return {}
    tipo = m.group("tipo").strip().title()
    tipo = TIPOS_SINGULAR.get(tipo.lower(), tipo)
    numero = m.group("numero").replace(".", "")
    anio = fecha_aviso[:4]
    if m.group("fecha"):
        anio = m.group("fecha")[-4:]
    clave = clave_norma(tipo, numero, anio)
    return {
        "norma": f"{tipo} {numero}",
        "organismo": m.group("organismo"),
        "clave_norma": f"{slug(PROVINCIA)}/{clave}" if clave else None,
    }


def avisos(datos: dict) -> Iterator[tuple[str, dict]]:
    for grupo in datos.get("tiposAviso") or []:
        for a in grupo.get("avisos") or []:
            yield grupo.get("tipoAviso") or "", a


def texto_detalle(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for basura in soup.select("nav, header, footer, script, style, .no-print"):
        basura.decompose()
    cuerpo = soup.select_one("main") or soup.body or soup
    return cuerpo.get_text("\n", strip=True)


class BoletinTucuman(Conector):
    nombre = "boletin_tucuman"
    descripcion = "Boletín Oficial de la Provincia de Tucumán (leyes, decretos, resoluciones)"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 1

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        juris = Jurisdiccion("provincial", provincia=PROVINCIA)
        for clase in CLASES:
            datos = http.get(s, f"{BASE}/api/frontend/GetAvisosFromTodayBoletin/{clase}").json()
            edicion = (datos.get("boletinDelDia") or {}).get("titulo")
            print(f"  [{self.nombre}] clase {clase}: {edicion}")
            for rubro, a in avisos(datos):
                id_ext = str(a["detalleBoletinId"])
                if self.ya_guardado(id_ext):
                    continue
                fecha = (a.get("fecha") or hasta.isoformat())[:10]
                url = BASE + (a.get("url") or f"/Aviso/Detalle/{id_ext}/{clase}")
                norma = norma_de_titulo(a.get("titulo", ""), fecha)
                sumario = (a.get("sumario") or "").strip()
                original, ext, texto = json.dumps(a, ensure_ascii=False).encode("utf-8"), "json", sumario
                try:
                    r = http.get(s, url)
                    detalle = texto_detalle(r.text)
                    original, ext = r.content, "html"
                    if len(detalle) > len(sumario):
                        texto = detalle
                except Exception as e:  # noqa: BLE001 - el sumario ya trae el texto
                    print(f"  [{self.nombre}] detalle {url}: {e}")
                yield Descarga(Item(
                    fuente=self.nombre,
                    id_externo=id_ext,
                    tipo="norma_vigente",
                    titulo=(a.get("titulo") or norma.get("norma") or id_ext)[:300],
                    fecha=fecha,
                    url=url,
                    jurisdiccion=juris,
                    norma=norma.get("norma"),
                    organismo=norma.get("organismo"),
                    sumario_oficial=sumario[:1000] or None,
                    texto=texto or None,
                    url_texto=url,
                    extra={
                        "clave_norma": norma.get("clave_norma"),
                        "rubro": rubro,
                        "numero_boletin": a.get("numeroBoletin"),
                        "numero_aviso": a.get("numeroAviso"),
                        "edicion": edicion,
                    },
                ), original, ext)
