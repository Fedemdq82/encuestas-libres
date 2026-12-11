"""Senado de la Nación: senadores, actas de votación y proyectos de cada uno.

- Listado de senadores en ejercicio (datos abiertos, JSON):
  /micrositios/DatosAbiertos/ExportarListadoSenadores/json
- Actas de votación: /votaciones/actas (año en curso); para otro año, el mismo
  formulario por POST con busqueda_actas[anio]. Cada acta tiene su detalle en
  /votaciones/detalleActa/<id>, con una fila por senador: foto con enlace a
  /senadores/senador/<id>, nombre, bloque, provincia y "¿Cómo votó?".
- Ficha del senador /senadores/senador/<id>: pestaña "Proyectos" con
  expediente, fecha de mesa de entrada y extracto, de a 10 por página
  (?ProyectosSenador=N). El extracto empieza con el autor principal
  ("ABAD: ..." o "DE PEDRO Y OTROS: ..."), así se distingue autor de cofirmante.
"""
from __future__ import annotations

import re
from bs4 import BeautifulSoup

from ingesta import http

from .provincias import codigo, plano

BASE = "https://www.senado.gob.ar"
LISTADO = f"{BASE}/micrositios/DatosAbiertos/ExportarListadoSenadores/json"
ACTAS = f"{BASE}/votaciones/actas"
DETALLE = f"{BASE}/votaciones/detalleActa/{{id}}"
SENADOR = f"{BASE}/senadores/senador/{{id}}"

VOTOS = {"AFIRMATIVO": "A", "NEGATIVO": "N", "ABSTENCION": "B", "AUSENTE": "X", "PRESIDENTE": "P"}


def _texto(el) -> str:
    return re.sub(r"\s+", " ", el.get_text(" ", strip=True)).strip() if el is not None else ""


def titulo_propio(nombre: str) -> str:
    """'MARÍA CAROLINA' -> 'María Carolina'."""
    return " ".join(p[:1].upper() + p[1:].lower() for p in (nombre or "").split())


def voto(texto: str) -> str:
    return VOTOS.get(plano(texto).split(" ")[0] if texto else "", "?")


def leer_listado(datos: dict) -> list[dict]:
    filas = (datos.get("table") or {}).get("rows") or []
    out = []
    for f in filas:
        sid = str(f.get("ID") or "").strip()
        if not sid:
            continue
        hasta = f.get("C_LEGAL") or ""
        out.append({
            "id": f"s{sid}",
            "camara": "Senado",
            "apellido": titulo_propio(f.get("APELLIDO", "")),
            "nombre": titulo_propio(f.get("NOMBRE", "")),
            "provincia": codigo(f.get("PROVINCIA")),
            "bloque": (f.get("BLOQUE") or "").strip(),
            "desde": f.get("D_REAL") or f.get("D_LEGAL") or "",
            "hasta": hasta if re.match(r"\d{4}-\d\d-\d\d", hasta) else "",
            "foto": f.get("FOTO") or "",
            "url": SENADOR.format(id=sid),
        })
    return out


def leer_actas(html: str) -> list[dict]:
    """Filas del listado de actas de votación."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for tr in soup.select("tr"):
        tds = tr.find_all("td", recursive=False)
        det = tr.select_one('a[href*="/votaciones/detalleActa/"]')
        if len(tds) < 5 or det is None:
            continue
        aid = re.search(r"detalleActa/(\d+)", det["href"]).group(1)
        oculto = tds[0].find("span")
        f = re.search(r"(\d{4})(\d\d)(\d\d)", _texto(oculto) if oculto else "")
        if not f:
            f2 = re.search(r"(\d\d)/(\d\d)/(\d{4})", _texto(tds[0]))
            if not f2:
                continue
            fecha = f"{f2.group(3)}-{f2.group(2)}-{f2.group(1)}"
        else:
            fecha = f"{f.group(1)}-{f.group(2)}-{f.group(3)}"
        celda = tds[2]
        exps = [{"texto": _texto(a), "url": BASE + a["href"] if a["href"].startswith("/") else a["href"]}
                for a in celda.select("a[href]") if "verExp" in a["href"] or "ordenDelDia" in a["href"]]
        div = celda.find("div")
        if div:
            div.extract()
        for a in celda.find_all("a"):
            a.extract()
        titulo = _texto(celda).rstrip(" .") + "."
        res = tds[4].find("div")
        out.append({
            "id": f"s{aid}",
            "camara": "Senado",
            "fecha": fecha,
            "numero": _texto(tds[1]),
            "titulo": titulo,
            "tipo": _texto(tds[3]).capitalize(),
            "resultado": _texto(res if res else tds[4]).upper(),
            "mayoria": _texto(tds[6]).capitalize() if len(tds) > 6 else "",
            "expedientes": exps,
            "url": DETALLE.format(id=aid),
        })
    return out


def leer_detalle(html: str) -> list[dict]:
    """Votos de un acta: un renglón por senador."""
    soup = BeautifulSoup(html, "lxml")
    out = []
    for tr in soup.select("tr"):
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 5:
            continue
        a = tds[0].select_one('a[href*="/senadores/senador/"]')
        sid = re.search(r"senador/(\d+)", a["href"]).group(1) if a else None
        out.append({
            "id": f"s{sid}" if sid else None,
            "nombre": _texto(tds[1]),
            "bloque": _texto(tds[2]),
            "provincia": codigo(_texto(tds[3])),
            "voto": voto(_texto(tds[-1])),
        })
    return out


def leer_proyectos(html: str, apellido: str) -> tuple[list[dict], int]:
    """Proyectos de una página de la ficha del senador y la cantidad de páginas."""
    soup = BeautifulSoup(html, "lxml")
    propio = plano(apellido)
    out = []
    for a in soup.select('a[href*="/parlamentario/comisiones/verExp/"]'):
        tr = a.find_parent("tr")
        if tr is None:
            continue
        tds = tr.find_all("td", recursive=False)
        if len(tds) < 3:
            continue
        m = re.search(r"verExp/(\d+)\.(\d+)/([A-Z]+)/([A-Z]+)", a["href"])
        if not m:
            continue
        num, anio, origen, tipo = m.groups()
        f = re.search(r"(\d\d)-(\d\d)-(\d{4})", _texto(tds[1]))
        extracto = _texto(tds[2])
        autor = extracto.split(":", 1)[0] if ":" in extracto else ""
        principal = plano(re.split(r"\s+Y\s+", plano(autor))[0]) if autor else ""
        out.append({
            "exp": f"{num}-{origen}-20{anio}" if len(anio) == 2 else f"{num}-{origen}-{anio}",
            "tipo": tipo,
            "fecha": f"{f.group(3)}-{f.group(2)}-{f.group(1)}" if f else "",
            "titulo": extracto.split(":", 1)[1].strip() if ":" in extracto else extracto,
            "autor": bool(propio) and (principal == propio or principal.startswith(propio + " ")
                                       or propio.startswith(principal + " ")),
            "url": BASE + a["href"],
        })
    ultima = 1
    for p in soup.select('a[href*="ProyectosSenador="]'):
        # Desde la página 2 los enlaces repiten el parámetro
        # (?ProyectosSenador=2&ProyectosSenador=5): vale el número más alto.
        for n in re.findall(r"ProyectosSenador=(\d+)", p["href"]):
            ultima = max(ultima, int(n))
    return out, ultima


# ---------------------------------------------------------------- descarga

def descargar_listado(s) -> list[dict]:
    r = http.get(s, LISTADO)
    return leer_listado(r.json())


def descargar_actas(s, anio: int) -> list[dict]:
    """Actas de un año. La página sin formulario muestra el año en curso."""
    r = http.get(s, ACTAS)
    filas = leer_actas(r.text)
    if filas and all(f["fecha"][:4] == str(anio) for f in filas):
        return filas
    r = http.post(s, ACTAS, data={"busqueda_actas[anio]": str(anio), "busqueda_actas[titulo]": ""})
    return leer_actas(r.text)


def descargar_detalle(s, acta_id: str) -> list[dict]:
    r = http.get(s, DETALLE.format(id=acta_id.lstrip("s")))
    votos = leer_detalle(r.text)
    if not votos:
        raise ValueError(f"El acta {acta_id} del Senado no trajo votos")
    return votos


def descargar_proyectos(s, senador: dict, desde: str, conocidos: set[str], max_paginas: int = 40) -> list[dict]:
    """Proyectos firmados desde `desde`, de lo más nuevo a lo más viejo.

    Corta al llegar a un expediente ya guardado o a una fecha anterior a `desde`.
    """
    nuevos: list[dict] = []
    pagina, ultima = 1, 1
    while pagina <= min(ultima, max_paginas):
        url = senador["url"] + (f"?ProyectosSenador={pagina}" if pagina > 1 else "")
        r = http.get(s, url)
        filas, ultima = leer_proyectos(r.text, senador["apellido"])
        if not filas:
            break
        for f in filas:
            if f["exp"] in conocidos or (f["fecha"] and f["fecha"] < desde):
                return nuevos
            nuevos.append(f)
        pagina += 1
    return nuevos
