"""Diagnóstico de acceso a las fuentes: qué responde cada sitio oficial a la
ingesta (estado HTTP, tipo de contenido, título de la página). Sirve para
entender por qué un conector trae cero resultados: sitio caído, acceso
denegado o cambio de formato.

    python -m ingesta diagnostico
"""
from __future__ import annotations

import re
from datetime import date, timedelta

from bs4 import BeautifulSoup

from . import http


def _habil(hoy: date, atras: int) -> date:
    d = hoy - timedelta(days=atras)
    while d.weekday() >= 5:
        d -= timedelta(days=1)
    return d


def objetivos(hoy: date) -> list[tuple[str, str]]:
    d = _habil(hoy, 4)
    return [
        ("BO listado", f"https://www.boletinoficial.gob.ar/seccion/primera/{d:%Y%m%d}"),
        ("HCDN CKAN", "https://datos.hcdn.gob.ar/api/3/action/package_show?id=proyectos-parlamentarios"),
        ("HCDN web", "https://www.hcdn.gob.ar/proyectos/index.html"),
        ("Senado form", "https://www.senado.gob.ar/parlamentario/parlamentaria/"),
        ("jus CKAN", "https://datos.jus.gob.ar/api/3/action/package_show?id=base-saij-de-normativa-provincial"),
    ]


def probar(s, nombre: str, url: str) -> None:
    try:
        r = s.get(url, timeout=40)
    except Exception as e:  # noqa: BLE001
        print(f"  {nombre:12} EXCEPCIÓN {type(e).__name__}: {e}")
        return
    tipo = r.headers.get("content-type", "")
    titulo = ""
    if "html" in tipo:
        t = BeautifulSoup(r.text, "lxml").title
        titulo = t.get_text(strip=True)[:80] if t else ""
    avisos = len(re.findall(r"/detalleAviso/primera/", r.text))
    print(f"  {nombre:12} {r.status_code} {tipo[:30]} {len(r.content)} bytes "
          f"título={titulo!r} enlaces_a_avisos={avisos}")
    if nombre == "Senado form" and r.status_code == 200:
        for f in BeautifulSoup(r.text, "lxml").select("form"):
            campos = [c.get("name") for c in f.select("input[name], select[name]")]
            print(f"      form action={f.get('action')!r} method={f.get('method')!r} campos={campos[:40]}")
    if r.status_code != 200 or (nombre == "BO listado" and avisos == 0):
        cuerpo = re.sub(r"\s+", " ", BeautifulSoup(r.text, "lxml").get_text(" ")).strip()
        print(f"      comienzo de la respuesta: {cuerpo[:400]}")


def main() -> int:
    s = http.sesion()
    s.mount("https://", http.HTTPAdapter())  # sin reintentos: queremos ver la primera respuesta
    for nombre, url in objetivos(date.today()):
        print(url)
        probar(s, nombre, url)
    return 0
