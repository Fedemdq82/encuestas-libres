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
def prompt(nombre: str) -> tuple[str, str]:
    """(texto, versión). La versión son los primeros 12 caracteres del SHA-256."""
    texto = (RAIZ_REPO / "prompts" / f"{nombre}.md").read_text(encoding="utf-8")
    return texto, sha256(texto)[:12]
