"""Almacenamiento en archivos dentro del repositorio.

Para el MVP todo queda en `datos/` y se versiona con git: cualquiera puede ver
qué se descargó, cuándo y con qué hash. Cuando el volumen crezca, esto se
reemplaza por PostgreSQL y un bucket para los originales sin cambiar los
conectores.

    datos/
      items/<fuente>/<AAAA-MM>/<id>.json      metadatos + clasificación + estado
      originales/<fuente>/<AAAA-MM>/<id>.<ext>.gz documento tal como se descargó
      fichas/<id>.json  y  <id>.md            borradores para revisión humana
      indices/<fuente>.txt                    ids ya guardados (evita repetir descargas)
      estado/<fuente>.json                    cursor de la última corrida
      corridas/<AAAA-MM-DD>.json              reporte de salud de cada día
      lotes/pendientes.json                   lotes de IA aún sin resultado
"""
from __future__ import annotations

import gzip
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator

from .modelo import Item, sha256

RAIZ = Path(os.environ.get("ENCUESTAS_DATOS", Path(__file__).resolve().parent.parent / "datos"))


def _mes(item: Item) -> str:
    return (item.fecha or "sin-fecha")[:7]


def ruta_item(item: Item) -> Path:
    return RAIZ / "items" / item.fuente / _mes(item) / f"{item.id}.json"


_indices: dict[str, set[str]] = {}


def _ruta_indice(fuente: str) -> Path:
    return RAIZ / "indices" / f"{fuente}.txt"


def indice(fuente: str) -> set[str]:
    """Ids ya guardados de una fuente (un archivo de texto, una línea por id)."""
    if fuente not in _indices:
        p = _ruta_indice(fuente)
        _indices[fuente] = set(p.read_text(encoding="utf-8").split()) if p.exists() else set()
    return _indices[fuente]


def existe_id(fuente: str, id_externo: str) -> bool:
    return Item(fuente=fuente, id_externo=id_externo, tipo="", titulo="", fecha="", url="").id in indice(fuente)


def existe(item: Item) -> bool:
    return item.id in indice(item.fuente) or ruta_item(item).exists()


def guardar_item(item: Item, original: bytes | None = None, extension: str = "html",
                 estado: str = "descargado") -> dict:
    """Guarda un item nuevo con el hash de su original. No pisa uno existente.
    Lo traído como histórico queda en estado "historico": se lista en la app
    con su título oficial, pero la IA no lo procesa."""
    ruta = ruta_item(item)
    if existe(item):
        return {}
    registro = item.to_dict()
    registro["descargado"] = ahora()
    if original is not None:
        # Comprimido para que el repositorio no crezca de más. El hash es del
        # original sin comprimir: `gunzip -c archivo | sha256sum` lo verifica.
        ruta_orig = RAIZ / "originales" / item.fuente / _mes(item) / f"{item.id}.{extension}.gz"
        ruta_orig.parent.mkdir(parents=True, exist_ok=True)
        ruta_orig.write_bytes(gzip.compress(original, mtime=0))
        registro["original"] = {
            "ruta": str(ruta_orig.relative_to(RAIZ)),
            "sha256": sha256(original),
            "bytes": len(original),
        }
    if item.texto:
        registro["texto_sha256"] = sha256(item.texto)
    registro["estado"] = estado  # descargado -> clasificado -> ficha_borrador -> auditado
    escribir(ruta, registro)
    indice(item.fuente).add(item.id)
    p = _ruta_indice(item.fuente)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as f:
        f.write(item.id + "\n")
    return registro


def actualizar(registro: dict, **cambios) -> dict:
    registro.update(cambios)
    item = Item.from_dict(registro)
    escribir(ruta_item(item), registro)
    return registro


def items(estado: str | None = None, fuente: str | None = None) -> Iterator[dict]:
    base = RAIZ / "items"
    if fuente:
        base = base / fuente
    if not base.exists():
        return
    for p in sorted(base.rglob("*.json")):
        r = leer(p)
        if estado is None or r.get("estado") == estado:
            yield r


def buscar(item_id: str) -> dict | None:
    for p in (RAIZ / "items").rglob(f"{item_id}.json"):
        return leer(p)
    return None


def leer_estado(fuente: str) -> dict:
    p = RAIZ / "estado" / f"{fuente}.json"
    return leer(p) if p.exists() else {}


def guardar_estado(fuente: str, estado: dict) -> None:
    escribir(RAIZ / "estado" / f"{fuente}.json", estado)


def leer(p: Path) -> dict:
    return json.loads(p.read_text(encoding="utf-8"))


def escribir(p: Path, datos: dict | list) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(datos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def ahora() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")
