"""Relevamiento de un sitio antes de escribirle un conector.

    python -m ingesta relevar https://sitio/listado [...]

Muestra el estado HTTP, el título, los enlaces de la página (texto y href) y,
si la página arma el contenido con JavaScript, las rutas de API que aparecen
en sus scripts. Sirve para elegir `selector_enlaces` y `patron_href` de
config/fuentes.yaml, o para ver si conviene un conector propio. Se identifica
con el mismo User-Agent que la ingesta y respeta las mismas pausas.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

from bs4 import BeautifulSoup

from . import http

RE_RUTA = re.compile(r"""["'`]((?:https?://[^"'`\s]{4,200})|(?:/[a-zA-Z0-9_\-./]*(?:api|json|ajax|ws|rest)[a-zA-Z0-9_\-./?=&]*))["'`]""")
MAX_ENLACES = 120


def rutas_en_script(texto: str) -> list[str]:
    vistas = []
    for m in RE_RUTA.finditer(texto):
        r = m.group(1)
        if r not in vistas and not r.endswith((".png", ".jpg", ".svg", ".css", ".woff", ".woff2")):
            vistas.append(r)
    return vistas


def relevar(url: str, s=None, contextos: tuple[str, ...] = ()) -> None:
    s = s or http.sesion()
    print(f"\n===== {url}")
    try:
        http._esperar_turno(url)
        r = s.get(url, timeout=http.TIMEOUT)
    except Exception as e:  # noqa: BLE001 - es un diagnóstico, se informa y se sigue
        print(f"  ERROR {type(e).__name__}: {e}")
        return
    print(f"  {r.status_code} {r.url} [{r.headers.get('content-type', '')}] {len(r.content)} bytes")
    if "json" in r.headers.get("content-type", ""):
        print("  " + r.text[:3000].replace("\n", "\n  "))
        return
    if "html" not in r.headers.get("content-type", ""):
        return
    soup = BeautifulSoup(r.text, "lxml")
    print(f"  título: {soup.title.get_text(strip=True) if soup.title else '-'}")
    enlaces = soup.select("a[href]")
    print(f"  enlaces: {len(enlaces)}")
    for a in enlaces[:MAX_ENLACES]:
        clases = ".".join(a.get("class", []))
        print(f"    {a.get_text(' ', strip=True)[:70]!r:72} {urljoin(r.url, a['href'])}  {clases}")
    for f in soup.select("form"):
        campos = [i.get("name") for i in f.select("input,select") if i.get("name")]
        print(f"  form {f.get('method', 'get')} {f.get('action')}: {campos}")
        # Valores posibles y por defecto: hacen falta para armar la consulta a mano.
        for i in f.select("input[name],select[name]"):
            if i.name == "select":
                ops = [f"{o.get('value')}={o.get_text(' ', strip=True)[:30]}" for o in i.select("option")][:20]
                print(f"    {i['name']}: {ops}")
            elif i.get("type") not in ("hidden",) or not i["name"].startswith("__"):
                print(f"    {i['name']} type={i.get('type')} value={i.get('value')!r} placeholder={i.get('placeholder')!r}")
    for t in soup.select("table")[:3]:
        print("  tabla:", [th.get_text(' ', strip=True)[:30] for th in t.select("th")][:12])
    cuerpo = soup.select_one("main") or soup.body
    if cuerpo:
        print("  texto: " + cuerpo.get_text(" ", strip=True)[:1500])
    host = urlparse(r.url).netloc
    codigo = " ".join(sc.get_text() for sc in soup.select("script:not([src])"))
    for sc in soup.select("script[src]"):
        src = urljoin(r.url, sc["src"])
        if urlparse(src).netloc != host:
            continue
        try:
            http._esperar_turno(src)
            codigo += "\n" + s.get(src, timeout=http.TIMEOUT).text
        except Exception as e:  # noqa: BLE001
            print(f"  script {src}: {e}")
    rutas = rutas_en_script(codigo)
    for texto in contextos:
        apariciones = [m.start() for m in re.finditer(re.escape(texto), codigo)][:40]
        if apariciones:
            print(f"  contexto de {texto!r}:")
        for i in apariciones:
            print("    …" + codigo[max(0, i - 150):i + 900].replace("\n", " ") + "…")
    if rutas:
        print("  rutas en scripts:")
        for x in rutas[:80]:
            print(f"    {x}")
