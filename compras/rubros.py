"""Rubro "de la vida diaria" de una compra del Estado: en qué se va la plata.

Sin IA. Reglas públicas en config/rubros_compras.yaml:
1) si el portal trae el rubro oficial, se traduce;
2) si no, se buscan palabras del objeto (gana el primer rubro que coincide);
3) si nada coincide, "otros".

    from compras.rubros import clasificar
    clasificar("Provisión de leche entera en polvo")          -> ("comida", "palabras")
    clasificar("según pliego", rubro_portal="MEDICAMENTOS")   -> ("salud", "portal")

El motor de autoaprendizaje (aprendizaje/compras.py) propone palabras nuevas
usando como ejemplos las compras que sí traen rubro oficial.
"""
from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path

import yaml

from piloto.cotidiano import _plano

CONFIG = Path(__file__).resolve().parent.parent / "config" / "rubros_compras.yaml"


def rubros_del_portal(texto: str | None) -> list[str]:
    """El portal escribe un rubro ("LIBRERIA") o varios ("- LIBRERIA- PRODUCTOS DE PAPEL, ...")."""
    t = (texto or "").strip()
    if t.startswith("- "):
        return [x.strip() for x in re.split(r"- (?=[A-ZÑ])", t[2:]) if x.strip()]
    return [t] if t else []


@lru_cache(maxsize=1)
def _cfg():
    cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
    reglas = [(k, re.compile(r"\b(?:" + "|".join(re.escape(_plano(p)) for p in v["palabras"]) + r")"))
              for k, v in cfg["rubros"].items()]
    return cfg, reglas


def por_portal(rubro_portal: str | None) -> str | None:
    """Rubro de la vida diaria según el rubro oficial, si todos los rubros
    oficiales de la compra caen en el mismo; si no, None."""
    mapa = _cfg()[0]["por_rubro_portal"]
    claves = {mapa.get(r) for r in rubros_del_portal(rubro_portal)}
    return claves.pop() if len(claves) == 1 and None not in claves else None


def por_palabras(texto: str) -> str | None:
    t = _plano(texto)
    for k, rx in _cfg()[1]:
        if rx.search(t):
            return k
    return None


def clasificar(texto: str, rubro_portal: str | None = None) -> tuple[str, str]:
    """(rubro, cómo se decidió: "portal", "palabras" u "otros")."""
    k = por_portal(rubro_portal)
    if k:
        return k, "portal"
    k = por_palabras(texto)
    if k:
        return k, "palabras"
    return "otros", "otros"


def catalogo() -> dict:
    cfg = _cfg()[0]
    out = {k: {"nombre": v["nombre"], "icono": v["icono"]} for k, v in cfg["rubros"].items()}
    out["otros"] = dict(cfg["otros"])
    return out


def resumir(adjudicaciones: list[dict], texto=lambda a: a.get("objeto") or "") -> list[dict]:
    """Pone a cada adjudicación su rubro ("rubro", "rubro_por") y devuelve la
    plata adjudicada por rubro, de mayor a menor. Solo suma lo que está en pesos."""
    cat = catalogo()
    suma: dict[str, dict] = {}
    for a in adjudicaciones:
        k, como = clasificar(texto(a), a.get("rubro_portal"))
        a["rubro"], a["rubro_por"] = k, como
        if a.get("moneda", "ARS") != "ARS" or a.get("monto") is None:
            continue
        s = suma.setdefault(k, {"clave": k, **cat[k], "total": 0.0, "compras": 0})
        s["total"] += a["monto"]
        s["compras"] += 1
    total = sum(s["total"] for s in suma.values()) or 1
    out = sorted(suma.values(), key=lambda s: -s["total"])
    for s in out:
        s["total"] = round(s["total"], 2)
        s["participacion"] = round(100 * s["total"] / total, 1)
    return out
