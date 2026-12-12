"""Tema "de la vida diaria" de un proyecto o una norma, por palabras del título.

Para que cualquiera encuentre lo que le toca (Doña Rosa o el pibe de la
esquina) sin conocer los nombres de las comisiones. Reglas públicas en
config/temas_cotidianos.yaml. Sin IA: es una lectura automática y la app lo
aclara.

    from piloto.cotidiano import clasificar, catalogo
    clasificar("Régimen de promoción de los clubes de barrio") -> "deporte_cultura"
"""
from __future__ import annotations

import re
import unicodedata
from functools import lru_cache
from pathlib import Path

import yaml

CONFIG = Path(__file__).resolve().parent.parent / "config" / "temas_cotidianos.yaml"


def _plano(t: str) -> str:
    t = unicodedata.normalize("NFD", t or "")
    return "".join(c for c in t if unicodedata.category(c) != "Mn").lower()


@lru_cache(maxsize=1)
def _reglas():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    reglas = [(clave, re.compile(r"\b(?:" + "|".join(re.escape(_plano(p)) for p in t["palabras"]) + r")"))
              for clave, t in cfg["temas"].items()]
    return cfg, reglas


def clasificar(titulo: str, tema_comision: str | None = None) -> str:
    cfg, reglas = _reglas()
    t = _plano(titulo)
    for clave, rx in reglas:
        if rx.search(t):
            return clave
    return cfg["por_tema_comision"].get(tema_comision or "", "otros")


def catalogo() -> dict:
    """{clave: {"nombre", "icono"}} en el orden de la configuración, con "otros" al final."""
    cfg, _ = _reglas()
    out = {k: {"nombre": v["nombre"], "icono": v["icono"]} for k, v in cfg["temas"].items()}
    out["otros"] = dict(cfg["otros"])
    return out
