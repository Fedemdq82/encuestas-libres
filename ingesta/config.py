"""Lectura de config/ y prompts/. Los prompts se versionan por su hash: cada
salida de la IA guarda qué versión exacta de las instrucciones la produjo."""
from __future__ import annotations

from functools import cache
from pathlib import Path

import yaml

from .modelo import sha256

RAIZ_REPO = Path(__file__).resolve().parent.parent


@cache
def ingesta() -> dict:
    return yaml.safe_load((RAIZ_REPO / "config" / "ingesta.yaml").read_text(encoding="utf-8"))


@cache
def categorias() -> dict[str, str]:
    return yaml.safe_load((RAIZ_REPO / "config" / "categorias.yaml").read_text(encoding="utf-8"))["categorias"]


@cache
def _reglas_organismos() -> list[tuple["re.Pattern", str]]:
    import re
    datos = yaml.safe_load((RAIZ_REPO / "config" / "organismos.yaml").read_text(encoding="utf-8"))
    return [(re.compile(r["patron"], re.IGNORECASE), r["categoria"]) for r in datos["reglas"]]


@cache
def comisiones() -> dict:
    return yaml.safe_load((RAIZ_REPO / "config" / "comisiones.yaml").read_text(encoding="utf-8"))


def categoria_por_organismo(organismo: str | None) -> str | None:
    """Primer criterio para normas sin comisión (config/organismos.yaml)."""
    for patron, categoria in _reglas_organismos():
        if organismo and patron.search(organismo):
            return categoria
    return None


def categoria_por_comision(comision: str | None) -> str | None:
    """Categoría de la comisión de primer giro (config/comisiones.yaml)."""
    clave = (comision or "").strip().upper()
    c = comisiones()
    return c["comisiones"].get(clave) or (c.get("comisiones_tucuman") or {}).get(clave)


@cache
def prompt(nombre: str) -> tuple[str, str]:
    """(texto, versión). La versión son los primeros 12 caracteres del SHA-256."""
    texto = (RAIZ_REPO / "prompts" / f"{nombre}.md").read_text(encoding="utf-8")
    return texto, sha256(texto)[:12]
