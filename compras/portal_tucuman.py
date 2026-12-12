"""Portal de Compras Públicas de Tucumán: compras adjudicadas, renglón por renglón.

El portal (https://compras.tucuman.gov.ar) publica, para cada compra
adjudicada, una página con cada renglón: descripción, a quién se adjudicó,
cantidad y monto. Es HTML ordenado, así que lo lee un script sin IA.

    listado:  /ver_llamados_compras_avanzado.php?n=1&pagina_actual=N&estado_compra=3
    detalle:  /aplicacion/detalle_adjudicados.php?id_compra=ID
    pliego:   /aplicacion/a_pdf/LicitacionID.pdf

Cada página descargada se guarda tal cual (gzip) con su huella SHA-256, igual
que los documentos del Boletín Oficial.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

from bs4 import BeautifulSoup

BASE = "https://compras.tucuman.gov.ar"
URL_LISTADO = BASE + "/ver_llamados_compras_avanzado.php?n=1&pagina_actual={pagina}&estado_compra=3"
URL_DETALLE = BASE + "/aplicacion/detalle_adjudicados.php?id_compra={id}"
URL_PLIEGO = BASE + "/aplicacion/a_pdf/Licitacion{id}.pdf"

RAIZ = Path(__file__).resolve().parent.parent
CARPETA = RAIZ / "datos" / "compras" / "tucuman"

SIN_ADJUDICAR = ("DECLARADA DESIERTA", "DECLARADO DESIERTO", "FRACASADA", "FRACASADO", "SIN EFECTO")


def _texto(td) -> str:
    return re.sub(r"\s+", " ", td.get_text(" ", strip=True)).strip()


def monto(texto: str) -> float | None:
    """'$ 1.631.250,00' -> 1631250.0 (formato argentino)."""
    m = re.search(r"[\d.]+,\d+|\d[\d.]*", texto or "")
    if not m:
        return None
    return float(m.group(0).replace(".", "").replace(",", "."))


def parsear_detalle(html: bytes | str, id_compra: int) -> dict:
    """Lee la página de una compra adjudicada.

    Devuelve los datos de cabecera y la lista de renglones. Cada renglón guarda
    el texto tal como aparece en la página (para citarlo) y los números ya
    convertidos. No interpreta unidades: eso es trabajo de comparar.py.
    """
    if isinstance(html, bytes):
        html = html.decode("latin-1")
    sopa = BeautifulSoup(html, "lxml")
    parrafos = [re.sub(r"\s+", " ", p.get_text(" ", strip=True)) for p in sopa.find_all("p")]
    organismo = parrafos[0] if parrafos else ""
    procedimiento = parrafos[1] if len(parrafos) > 1 else ""
    expediente = ""
    for p in parrafos:
        if p.lower().startswith("nº de expediente") or p.lower().startswith("n° de expediente"):
            expediente = p.split(":", 1)[1].strip()

    compra = {
        "fuente": "compras_tucuman",
        "id_compra": id_compra,
        "url": URL_DETALLE.format(id=id_compra),
        "url_pliego": URL_PLIEGO.format(id=id_compra),
        "organismo": organismo,
        "procedimiento": procedimiento,
        "expediente": expediente,
        "fecha_adjudicacion": None,
        "tipo_acto": None,
        "renglones": [],
    }
    actual = None
    for fila in sopa.find_all("tr"):
        celdas = fila.find_all("td")
        if len(celdas) < 2:
            continue
        rotulo, valor = _texto(celdas[0]), _texto(celdas[1])
        if rotulo.startswith("Fecha adjudicaci"):
            m = re.search(r"(\d{2})/(\d{2})/(\d{4})", valor)
            if m:
                compra["fecha_adjudicacion"] = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
        elif rotulo.startswith("Tipo de acto"):
            compra["tipo_acto"] = valor or None
        elif m := re.match(r"Renglon N[º°o]\s*(\d+)", rotulo):
            actual = {
                "renglon": int(m.group(1)),
                "rotulo": rotulo,
                "descripcion": valor,
                "adjudicatarios": [],
            }
            compra["renglones"].append(actual)
        elif actual is not None and rotulo.startswith("Adjudicado a"):
            actual["adjudicatarios"].append({"proveedor": valor, "cantidad": None, "monto": None,
                                             "texto_cantidad": None, "texto_monto": None})
        elif actual is not None and rotulo.startswith("Cantidades") and actual["adjudicatarios"]:
            a = actual["adjudicatarios"][-1]
            a["texto_cantidad"] = valor
            a["cantidad"] = monto(valor)
        elif actual is not None and rotulo.startswith("Montos") and actual["adjudicatarios"]:
            a = actual["adjudicatarios"][-1]
            a["texto_monto"] = valor
            a["monto"] = monto(valor)
    for r in compra["renglones"]:
        r["adjudicado"] = any(a["monto"] for a in r["adjudicatarios"]) and not any(
            a["proveedor"].upper() in SIN_ADJUDICAR for a in r["adjudicatarios"])
    return compra


def guardar(html: bytes, compra: dict, carpeta: Path = CARPETA) -> dict:
    """Guarda el original (gzip) y la compra leída, con la huella del original."""
    (carpeta / "originales").mkdir(parents=True, exist_ok=True)
    id_ = compra["id_compra"]
    ruta = carpeta / "originales" / f"{id_}.html.gz"
    ruta.write_bytes(gzip.compress(html, mtime=0))
    compra = dict(compra)
    compra["original"] = {
        "ruta": ruta.relative_to(RAIZ).as_posix() if ruta.is_relative_to(RAIZ) else str(ruta),
        "sha256": hashlib.sha256(html).hexdigest(),
    }
    compra["descargado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    (carpeta / f"{id_}.json").write_text(json.dumps(compra, ensure_ascii=False, indent=1), encoding="utf-8")
    return compra


def ids_adjudicadas(sesion, paginas: int = 200) -> list[int]:
    """Recorre el listado de compras adjudicadas y junta los id_compra."""
    from ingesta import http

    ids: list[int] = []
    for p in range(1, paginas + 1):
        r = http.get(sesion, URL_LISTADO.format(pagina=p))
        nuevos = [int(x) for x in re.findall(r"detalle_adjudicados\.php\?id_compra=(\d+)", r.text)]
        if not nuevos:
            break
        ids.extend(i for i in nuevos if i not in ids)
    return ids


def descargar(ids: list[int] | None = None) -> list[dict]:
    """Descarga y guarda las compras indicadas (o todas las adjudicadas).

    Se corre desde una máquina en Argentina, como la ingesta del Boletín.
    Respeta una pausa de 1 segundo entre pedidos (ingesta/http.py).
    """
    from ingesta import http

    s = http.sesion()
    ids = ids or ids_adjudicadas(s)
    salida = []
    for id_ in ids:
        r = http.get(s, URL_DETALLE.format(id=id_))
        salida.append(guardar(r.content, parsear_detalle(r.content, id_)))
    return salida


def cargar(carpeta: Path = CARPETA) -> dict[int, dict]:
    """Compras ya descargadas: se vuelven a leer desde el original guardado."""
    compras = {}
    for ruta in sorted((carpeta / "originales").glob("*.html.gz")):
        html = gzip.decompress(ruta.read_bytes())
        id_ = int(ruta.name.split(".")[0])
        c = parsear_detalle(html, id_)
        c["original"] = {"ruta": ruta.relative_to(RAIZ).as_posix(), "sha256": hashlib.sha256(html).hexdigest()}
        compras[id_] = c
    return compras


# ---------- listado completo: rubro oficial de cada compra ----------
# Cada compra del listado trae el rubro que le puso el propio Estado
# ("MEDICAMENTOS", "ALQUILER DE VEHICULOS"...). Sirve de ejemplo para que el
# motor de autoaprendizaje aprenda a reconocer el rubro de las compras que no
# lo traen (las del Boletín Oficial). Ver compras/rubros.py.
URL_LISTADO_ESTADO = BASE + "/ver_llamados_compras_avanzado.php?n=1&pagina_actual={pagina}&estado_compra={estado}"
ESTADOS = {1: "convocatoria", 2: "en proceso", 3: "adjudicada"}
LISTADO_PORTAL = CARPETA / "portal_listado.csv.gz"
_INICIO_COMPRA = re.compile(r"<div class=['\"]column['\"] id=['\"]fondo_gris['\"]>\s*Repartici(?:&oacute;|ó)n:")
_CAMPOS = {"Tipo de compra": "tipo", "Rubro(s)": "rubro", "Renglón Nº 1": "renglon"}


def parsear_listado(html: bytes | str, estado: int) -> list[dict]:
    """Compras de una página del listado: id, organismo, tipo, expediente, rubro oficial y primer renglón."""
    if isinstance(html, bytes):
        html = html.decode("windows-1252", errors="replace")
    cortes = [m.start() for m in _INICIO_COMPRA.finditer(html)]
    out = []
    for a, b in zip(cortes, cortes[1:] + [len(html)]):
        trozo = html[a:b]
        sopa = BeautifulSoup(trozo, "lxml")
        filas = []
        for div in sopa.find_all("div", class_="column", id="fondo_gris"):
            valor = div.find_next_sibling("div")
            if valor is not None:
                filas.append((_texto(div).rstrip(":").strip(), _texto(valor)))
        if not filas:
            continue
        c = {"estado": ESTADOS.get(estado, str(estado)), "organismo": filas[0][1]}
        for k, v in filas[1:]:
            if k.startswith("Nº de expediente") or k.startswith("N° de expediente"):
                c["expediente"] = v
            elif k in _CAMPOS and _CAMPOS[k] not in c:
                c[_CAMPOS[k]] = v
        m = re.search(r"id_compra=(\d+)", trozo)
        c["id_compra"] = int(m.group(1)) if m else None
        out.append(c)
    return out


def bajar_listado(estados=(1, 2, 3), max_paginas: int = 2000) -> list[dict]:
    """Recorre el listado de cada estado hasta que una página viene vacía o
    repetida, y guarda todo en datos/compras/tucuman/portal_listado.csv.gz.
    Se corre desde una máquina que llegue al portal (runner en Argentina)."""
    import csv
    import io

    from ingesta import http

    s = http.sesion()
    todas: list[dict] = []
    vistas: set[tuple] = set()
    for estado in estados:
        anterior = None
        for p in range(1, max_paginas + 1):
            r = http.get(s, URL_LISTADO_ESTADO.format(pagina=p, estado=estado))
            pagina = parsear_listado(r.content, estado)
            if not pagina or pagina == anterior:
                break
            anterior = pagina
            for c in pagina:
                clave = (c["estado"], c.get("id_compra"), c.get("expediente"), c.get("renglon"))
                if clave not in vistas:
                    vistas.add(clave)
                    todas.append(c)
    campos = ["id_compra", "estado", "organismo", "tipo", "expediente", "rubro", "renglon"]
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, extrasaction="ignore")
    w.writeheader()
    w.writerows(todas)
    LISTADO_PORTAL.write_bytes(gzip.compress(buf.getvalue().encode("utf-8"), mtime=0))
    return todas


def leer_listado(ruta: Path = LISTADO_PORTAL) -> list[dict]:
    import csv
    import io

    if not ruta.exists():
        return []
    return list(csv.DictReader(io.StringIO(gzip.decompress(ruta.read_bytes()).decode("utf-8"))))
