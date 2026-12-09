"""Ayudas para portales de datos abiertos CKAN (datos.hcdn.gob.ar, datos.jus.gob.ar,
datos.gob.ar y la mayoría de los portales provinciales).

Las URLs de descarga cambian con cada versión del dataset, así que nunca se
fijan en el código: se resuelven con la API `package_show` en cada corrida.
"""
from __future__ import annotations

import csv
import tempfile
import unicodedata
import zipfile
from pathlib import Path
from typing import Iterator

from .. import http


def _norm(t: str | None) -> str:
    t = unicodedata.normalize("NFKD", t or "")
    return "".join(c for c in t if not unicodedata.combining(c)).lower()


def recursos(s, portal: str, paquete: str) -> list[dict]:
    r = http.get(s, f"{portal}/api/3/action/package_show", params={"id": paquete})
    return r.json()["result"]["resources"]


def elegir_recurso(lista: list[dict], formatos=("CSV", "ZIP"), contiene: str | None = None,
                   excluye: tuple[str, ...] = ("muestreo", "muestra", "diccionario")) -> dict:
    """Primer recurso con formato aceptado cuyo nombre o URL contiene `contiene`."""
    candidatos = []
    for r in lista:
        nombre = _norm(r.get("name")) + " " + _norm(r.get("url"))
        if any(x in nombre for x in excluye):
            continue
        if (r.get("format") or "").upper() not in formatos:
            continue
        if contiene and _norm(contiene) not in nombre:
            continue
        candidatos.append(r)
    if not candidatos:
        raise ValueError(f"No hay recurso {formatos} que contenga {contiene!r}")
    return candidatos[0]


def descargar_a_disco(s, url: str) -> Path:
    """Baja el archivo en streaming (los datasets pueden pesar cientos de MB)."""
    http._esperar_turno(url)
    destino = Path(tempfile.mkdtemp()) / (url.rsplit("/", 1)[-1] or "recurso")
    with s.get(url, stream=True, timeout=600) as r:
        r.raise_for_status()
        with destino.open("wb") as f:
            for bloque in r.iter_content(1024 * 256):
                f.write(bloque)
    return destino


def filas_csv(archivo: Path) -> Iterator[dict]:
    """Filas de un CSV, o del CSV más grande dentro de un ZIP. Claves en minúscula."""
    if zipfile.is_zipfile(archivo):
        with zipfile.ZipFile(archivo) as z:
            info = max((i for i in z.infolist() if i.filename.lower().endswith(".csv")),
                       key=lambda i: i.file_size)
            archivo = Path(z.extract(info, archivo.parent))
    with archivo.open(encoding="utf-8-sig", errors="replace", newline="") as texto:
        muestra = texto.read(16384)
        texto.seek(0)
        try:
            dialecto = csv.Sniffer().sniff(muestra, delimiters=",;|\t")
        except csv.Error:
            dialecto = csv.excel
        csv.field_size_limit(1 << 30)
        for fila in csv.DictReader(texto, dialect=dialecto):
            # Filas con más campos que el encabezado: DictReader junta el
            # sobrante en una lista bajo la clave None.
            yield {(k or "_sobrante").strip().lower():
                   (" | ".join(v) if isinstance(v, list) else (v or "")).strip()
                   for k, v in fila.items()}
