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


def avisos_generales_tucuman(s) -> None:
    """Qué trae hoy la sección de avisos generales del Boletín de Tucumán y
    cuáles reconoce el conector como municipales o comunales."""
    from .conectores import boletin_tucuman as bt
    url = f"{bt.BASE}/api/frontend/GetAvisosFromTodayBoletin/{bt.CLASE_GENERALES}"
    print(url)
    try:
        datos = s.get(url, timeout=40).json()
    except Exception as e:  # noqa: BLE001
        print(f"  Tucumán avisos generales EXCEPCIÓN {type(e).__name__}: {e}")
        return
    print(f"  edición: {(datos.get('boletinDelDia') or {}).get('titulo')}")
    for grupo in datos.get("tiposAviso") or []:
        lista = grupo.get("avisos") or []
        print(f"  rubro {grupo.get('tipoAviso')!r}: {len(lista)} avisos")
        for a in lista[:8]:
            sumario = re.sub(r"\s+", " ", a.get("sumario") or "")[:90]
            local = bt.emisor_local(a.get("titulo", ""), a.get("sumario", ""))
            marca = f" -> {local['nivel']}/{local['municipio']}" if local else ""
            print(f"      {(a.get('titulo') or '')[:70]!r} | {sumario!r}{marca}")


def compras_nacionales(s, hoy: date | None = None) -> None:
    """Qué trae la tercera sección (contrataciones) del Boletín Oficial de la
    Nación: rubros, cuántos avisos y un par de adjudicaciones de muestra. Sirve
    para diseñar el lector de compras nacionales sin adivinar el formato."""
    from .conectores import boletin_oficial as bo
    hoy = hoy or date.today()
    for atras in (1, 2, 3):
        d = _habil(hoy, atras)
        url = f"{bo.BASE}/seccion/tercera/{d:%Y%m%d}"
        print(url)
        try:
            r = s.get(url, timeout=40)
        except Exception as e:  # noqa: BLE001
            print(f"  BO tercera EXCEPCIÓN {type(e).__name__}: {e}")
            continue
        avisos = bo.parsear_listado(r.text, seccion="tercera")
        rubros: dict[str, int] = {}
        for a in avisos:
            rubros[a.get("rubro") or "?"] = rubros.get(a.get("rubro") or "?", 0) + 1
        print(f"  HTTP {r.status_code}, {len(avisos)} avisos en la primera página; rubros: {rubros}")
        muestras = 0
        for a in avisos:
            texto_lista = " ".join(str(a.get(k) or "") for k in ("rubro", "organismo", "norma", "sumario"))
            print(f"    [{a.get('rubro')}] {texto_lista[:150]!r}")
            if muestras < 2 and re.search(r"adjudic", texto_lista, re.IGNORECASE):
                det = s.get(f"{bo.BASE}/detalleAviso/tercera/{a['id']}/{a['fecha']}", timeout=40)
                texto = bo.parsear_detalle(det.text) or ""
                print("      TEXTO: " + re.sub(r"\s+", " ", texto)[:1200])
                muestras += 1
        if avisos:
            return


def main() -> int:
    s = http.sesion()
    s.mount("https://", http.HTTPAdapter())  # sin reintentos: queremos ver la primera respuesta
    for nombre, url in objetivos(date.today()):
        print(url)
        probar(s, nombre, url)
    avisos_generales_tucuman(s)
    compras_nacionales(s)
    return 0
