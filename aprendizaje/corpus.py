"""Todo lo que ya se trató, en una sola lista de títulos.

Cada título es un dict {fuente, id, titulo, tipo, etiqueta}. "etiqueta" es el
tema de la vida diaria que sale de la comisión a la que Diputados mandó el
proyecto (config/aprendizaje.yaml); las demás fuentes no tienen etiqueta y
sirven para medir cuánto se entiende y para buscar abreviaturas y leyes.
"""
from __future__ import annotations

import csv
import gzip
import json
import sys
from functools import lru_cache
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
HISTORICO = RAIZ / "historico"
AGENDA = RAIZ / "docs" / "app" / "datos" / "agenda.json"
CONFIG = RAIZ / "config" / "aprendizaje.yaml"

csv.field_size_limit(min(sys.maxsize, 2**31 - 1))


@lru_cache(maxsize=1)
def config() -> dict:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))


def _filas(nombre: str, carpeta: Path):
    ruta = carpeta / f"{nombre}.csv.gz"
    if not ruta.exists():
        return
    with gzip.open(ruta, "rt", encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def primera_comision(carpeta: Path = HISTORICO) -> dict[str, str]:
    """proyecto_id -> comisión a la que se giró primero."""
    out: dict[str, str] = {}
    for r in _filas("hcdn--giro-a-comisiones", carpeta):
        if r.get("orden") == "1":
            out.setdefault(r["proyecto_id"], r["comision"].strip().upper())
    return out


def cargar(carpeta: Path = HISTORICO, agenda: Path | None = AGENDA) -> list[dict]:
    mapa = config()["comision_a_tema"]
    giro = primera_comision(carpeta)
    out: list[dict] = []
    for r in _filas("hcdn_proyectos", carpeta):
        com = giro.get(r["proyecto_id"])
        out.append({"fuente": "diputados", "id": r["proyecto_id"], "titulo": r["titulo"],
                    "tipo": (r.get("tipo") or "").lower(), "comision": com,
                    "etiqueta": mapa.get(com or "")})
    for r in _filas("senado_proyectos", carpeta):
        out.append({"fuente": "senado", "id": r["expediente"], "titulo": r["titulo"],
                    "tipo": "", "etiqueta": None})
    for r in _filas("infoleg", carpeta):
        titulo = " - ".join(x for x in (r.get("titulo_sumario"), r.get("titulo_resumido")) if x)
        out.append({"fuente": "boletin_nacion", "id": r["id_norma"], "titulo": titulo,
                    "tipo": (r.get("tipo_norma") or "").lower(), "etiqueta": None,
                    "_ley": r.get("numero_norma") if (r.get("tipo_norma") or "").lower() == "ley" else None})
    for r in _filas("tucuman_expedientes", carpeta):
        titulo = " - ".join(x for x in (r.get("tema"), r.get("resumen")) if x)
        out.append({"fuente": "legislatura_tucuman", "id": r["id"], "titulo": titulo,
                    "tipo": "", "etiqueta": None})
    for r in _filas("saij_provincial", carpeta):
        out.append({"fuente": "provincias", "id": r.get("nombre_norma") or "", "titulo": r.get("titulo_resumido") or "",
                    "tipo": (r.get("tipo_norma") or "").lower(), "etiqueta": None})
    if agenda and agenda.exists():  # lo que la app muestra hoy: lo que más importa entender
        for p in json.loads(agenda.read_text(encoding="utf-8")).get("proyectos", []):
            out.append({"fuente": "agenda", "id": p["id"], "titulo": p["titulo"], "tipo": "",
                        "etiqueta": None, "tema_comision": p.get("tema")})
    return [t for t in out if (t["titulo"] or "").strip()]


def leyes_sumario(carpeta: Path = HISTORICO):
    yield from _filas("hcdn--leyes-sumario", carpeta)
