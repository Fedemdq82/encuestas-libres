"""Cámara de Diputados: nómina, votaciones nominales y proyectos de cada diputado.

- Nómina actual: https://www.hcdn.gob.ar/diputados/ (tabla con foto, nombre con
  enlace a la ficha, distrito, bloque, mandato, inicio y fin).
- Votaciones: https://votaciones.hcdn.gob.ar/datos/listado.json trae todas las
  actas (id, fecha, título, tipo, resultado 0/1/3). Cada una tiene su página
  /votacion/<id> con la tabla "Votos por diputado": nombre, bloque, provincia
  y "¿Cómo votó?".
- Proyectos: /diputados/<ficha>/listado-proyectos.html, de a 20 por página y
  del más nuevo al más viejo (como firmante o cofirmante). El enlace
  "Siguiente" lleva a la página que sigue.

Todo eso solo responde desde Argentina.
"""
from __future__ import annotations

import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from ingesta import http

from .provincias import codigo, plano
from .senado import titulo_propio

BASE = "https://www.hcdn.gob.ar"
NOMINA = f"{BASE}/diputados/"
VOTACIONES = "https://votaciones.hcdn.gob.ar"
LISTADO_VOTACIONES = f"{VOTACIONES}/datos/listado.json"
VOTACION = f"{VOTACIONES}/votacion/{{id}}"
URL_PROYECTO = f"{BASE}/proyectos/proyecto.jsp?exp={{exp}}"

RESULTADOS = {0: "AFIRMATIVO", 1: "NEGATIVO", 3: "EMPATE"}
VOTOS = {"AFIRMATIVO": "A", "NEGATIVO": "N", "ABSTENCION": "B", "AUSENTE": "X", "PRESIDENTE": "P",
         "SIN VOTAR": "S"}


def _texto(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def voto(texto: str) -> str:
    p = plano(texto)
    for k, v in VOTOS.items():
        if p.startswith(k):
            return v
    return "?"


def separar_nombre(completo: str) -> tuple[str, str]:
    """'Agüero, Guillermo César' -> ('Agüero', 'Guillermo César') con mayúscula inicial."""
    ap, _, no = (completo or "").partition(",")
    return titulo_propio(ap.strip()), titulo_propio(no.strip().strip('"'))


def clave(apellido: str, nombre: str, provincia: str | None) -> str:
    """Clave para cruzar un voto con la nómina: apellido, primer nombre y provincia."""
    primero = (plano(re.sub(r'"[^"]*"', " ", nombre)).split() or [""])[0]
    return f"{plano(apellido)}|{primero}|{provincia or ''}"


def leer_nomina(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for tr in soup.select("table tbody tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 7:
            continue
        a = tds[1].find("a", href=True)
        if a is None:
            continue
        ficha = a["href"].strip("/").split("/")[-1]
        ap, no = separar_nombre(_texto(a))
        img = tds[0].find("img", src=True)

        def iso(t: str) -> str:
            m = re.search(r"(\d\d)/(\d\d)/(\d{4})", t)
            return f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else ""
        out.append({
            "id": f"d-{ficha}",
            "camara": "Diputados",
            "apellido": ap,
            "nombre": no,
            "provincia": codigo(_texto(tds[2])),
            "bloque": _texto(tds[3]),
            "desde": iso(_texto(tds[5])),
            "hasta": iso(_texto(tds[6])),
            "foto": urljoin(NOMINA, img["src"]) if img else "",
            "url": urljoin(NOMINA, a["href"]),
        })
    return out


def leer_listado_votaciones(datos: dict, desde: str) -> list[dict]:
    out = []
    for a in datos.get("actas") or []:
        fecha = (a.get("fecha") or "")[:10]
        if not fecha or fecha < desde or "nominal" not in (a.get("tipo") or "").lower():
            continue
        out.append({
            "id": f"d{a['id']}",
            "camara": "Diputados",
            "fecha": fecha,
            "numero": str(a.get("numero") or ""),
            "titulo": (a.get("titulo") or "").strip(),
            "tipo": "",
            "resultado": RESULTADOS.get(a.get("resultado"), str(a.get("resultado"))),
            "mayoria": "",
            "expedientes": [],
            "url": VOTACION.format(id=a["id"]),
        })
    return out


def leer_votacion(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    tabla = soup.select_one("#tabla-votos") or soup.find("table")
    out = []
    for tr in (tabla.select("tbody tr") if tabla else []):
        celdas = tr.find_all(["td", "th"], recursive=False)
        if len(celdas) < 5:
            continue
        ap, no = separar_nombre(_texto(celdas[1]))
        out.append({
            "apellido": ap,
            "nombre": no,
            "bloque": _texto(celdas[2]),
            "provincia": codigo(_texto(celdas[3])),
            "voto": voto(_texto(celdas[4])),
        })
    return out


def leer_proyectos(html: str, url_pagina: str) -> tuple[list[dict], str | None]:
    soup = BeautifulSoup(html, "lxml")
    out = []
    for tr in soup.select("table tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 4:
            continue
        exp = _texto(tds[0])
        if not re.match(r"\d+-[A-Z]+-\d{4}$", exp):
            continue
        m = re.search(r"(\d\d)/(\d\d)/(\d{4})", _texto(tds[3]))
        out.append({
            "exp": exp,
            "tipo": _texto(tds[1]).capitalize(),
            "fecha": f"{m.group(3)}-{m.group(2)}-{m.group(1)}" if m else "",
            "titulo": _texto(tds[2]),
            "autor": None,
            "url": URL_PROYECTO.format(exp=exp),
        })
    siguiente = None
    for a in soup.select("a[href]"):
        if "siguiente" in _texto(a).lower():
            siguiente = urljoin(url_pagina, a["href"])
            break
    return out, siguiente


# Si un proyecto va a la Comisión de Presupuesto, la Cámara considera que
# cuesta plata (gasto o recursos del Estado): es la marca oficial más simple.
COMISIONES_PRESUPUESTO = ("PRESUPUESTO Y HACIENDA", "HACIENDA Y PRESUPUESTO")


def va_a_presupuesto(comisiones) -> bool:
    return any(plano(c) in COMISIONES_PRESUPUESTO for c in comisiones or [])


def leer_giros(filas) -> dict[str, list[str]]:
    """proyecto_id -> comisiones a las que se giró (datos abiertos)."""
    out: dict[str, list[str]] = {}
    for f in filas:
        pid, com = (f.get("proyecto_id") or "").strip(), (f.get("comision") or "").strip()
        if pid and com:
            out.setdefault(pid, []).append(com)
    return out


def leer_datos_abiertos(filas, desde: str, giros: dict[str, list[str]] | None = None) -> list[dict]:
    """Proyectos de Diputados del portal de datos abiertos (columna AUTOR: el
    autor principal). El portal llega con meses de atraso; lo más nuevo sale
    del listado de cada diputado."""
    from ingesta.conectores.hcdn import normalizar_expediente
    out = []
    for f in filas:
        fecha = (f.get("publicacion_fecha") or "")[:10]
        exp = normalizar_expediente(f.get("exp_diputados"))
        autor = (f.get("autor") or "").strip()
        if not fecha or fecha < desde or not exp or "-D-" not in exp or "," not in autor:
            continue
        ap, no = separar_nombre(autor)
        out.append({
            "exp": exp,
            "tipo": (f.get("tipo") or "").capitalize(),
            "fecha": fecha,
            "titulo": (f.get("titulo") or "").strip(),
            "autor_ap": ap,
            "autor_no": no,
            "url": URL_PROYECTO.format(exp=exp),
            # None si todavía no tiene giro a comisiones (no se sabe si cuesta plata).
            "presupuesto": (va_a_presupuesto(giros[f.get("proyecto_id") or ""])
                            if giros is not None and (f.get("proyecto_id") or "") in giros else None),
        })
    return out


def leer_items_buscador(items, desde: str) -> list[dict]:
    """Proyectos que guarda la lectura diaria (datos/items/hcdn), leídos del
    buscador nuevo de Diputados: está al día y trae el autor principal."""
    out = []
    for it in items:
        ex = it.get("extra") or {}
        exp = ex.get("expediente") or ""
        autor = (ex.get("autor") or "").strip()
        if "-D-" not in exp or "," not in autor or (it.get("fecha") or "") < desde:
            continue
        ap, no = separar_nombre(autor)
        out.append({
            "exp": exp,
            "tipo": (ex.get("tipo_proyecto") or "").capitalize(),
            "fecha": it["fecha"],
            "titulo": (it.get("titulo") or "").strip(),
            "autor_ap": ap,
            "autor_no": no,
            "url": it.get("url") or URL_PROYECTO.format(exp=exp),
            "presupuesto": va_a_presupuesto(ex["comisiones"]) if ex.get("comisiones") else None,
        })
    return out


def unir_proyectos(listado: list[dict], abiertos: list[dict]) -> list[dict]:
    """Une el listado del diputado (firmados, sin decir si es autor) con los
    proyectos donde figura como autor principal en datos abiertos."""
    from ingesta.conectores.hcdn import normalizar_expediente
    por_exp: dict[str, dict] = {}
    for p in abiertos:
        por_exp[p["exp"]] = {k: p.get(k) for k in ("exp", "tipo", "fecha", "titulo", "url", "presupuesto")} | {"autor": True}
    for p in listado:
        exp = normalizar_expediente(p["exp"]) or p["exp"]
        if exp in por_exp:
            continue
        por_exp[exp] = dict(p, exp=exp)
    return sorted(por_exp.values(), key=lambda p: (p.get("fecha") or "", p["exp"]), reverse=True)


# ---------------------------------------------------------------- descarga

def descargar_datos_abiertos(s, desde: str) -> list[dict]:
    from ingesta.conectores import ckan
    from ingesta.conectores.hcdn import PAQUETE, PORTAL
    def filas(paquete):
        recurso = ckan.elegir_recurso(ckan.recursos(s, PORTAL, paquete), formatos=("CSV",))
        return ckan.filas_csv(ckan.descargar_a_disco(s, recurso["url"]))
    try:
        giros = leer_giros(filas("giro-a-comisiones"))
    except Exception:  # sin giros igual sirve para saber el autor
        giros = None
    return leer_datos_abiertos(filas(PAQUETE), desde, giros)


def _utf8(r):
    """Diputados no declara la codificación en la respuesta: sin esto se lee
    "RaÃºl" en vez de "Raúl"."""
    if "charset" not in r.headers.get("content-type", "").lower():
        r.encoding = "utf-8"
    return r


def descargar_nomina(s) -> list[dict]:
    r = _utf8(http.get(s, NOMINA))
    out = leer_nomina(r.text)
    if len(out) < 200:
        raise ValueError(f"La nómina de Diputados trajo {len(out)} diputados (se esperan 257)")
    return out


def descargar_votaciones(s, desde: str) -> list[dict]:
    r = http.get(s, LISTADO_VOTACIONES)
    return leer_listado_votaciones(r.json(), desde)


def descargar_votacion(s, vid: str) -> list[dict]:
    r = _utf8(http.get(s, VOTACION.format(id=vid.lstrip("d"))))
    votos = leer_votacion(r.text)
    if not votos:
        raise ValueError(f"La votación {vid} de Diputados no trajo votos")
    return votos


def descargar_proyectos(s, diputado: dict, desde: str, conocidos: set[str], max_paginas: int = 40) -> list[dict]:
    url: str | None = urljoin(diputado["url"], "listado-proyectos.html")
    nuevos: list[dict] = []
    for _ in range(max_paginas):
        if not url:
            break
        r = _utf8(http.get(s, url))
        if "Redirigiendo" in r.text[:2000]:
            # Las páginas siguientes del listado a veces no existen y el sitio
            # vuelve a la primera: se corta acá. Lo que falta lo completan los
            # datos abiertos y, día a día, la primera página.
            break
        filas, url = leer_proyectos(r.text, url)
        if not filas:
            break
        for f in filas:
            if f["exp"] in conocidos or (f["fecha"] and f["fecha"] < desde):
                return nuevos
            nuevos.append(f)
    return nuevos
