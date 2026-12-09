"""Registro de conectores. Para sumar una fuente con código propio, agregala a
`CONECTORES`; para un listado HTML simple, alcanza con `config/fuentes.yaml`."""
from __future__ import annotations

from pathlib import Path

import yaml

from .base import Conector, Descarga
from .boletin_oficial import BoletinOficial
from .boletin_tucuman import BoletinTucuman
from .hcdn import Hcdn
from .infoleg import Infoleg, SaijProvincial
from .pagina_listado import PaginaListado
from .senado import Senado

CONFIG = Path(__file__).resolve().parents[2] / "config" / "fuentes.yaml"

CONECTORES: list[type[Conector]] = [BoletinOficial, Hcdn, Senado, Infoleg, SaijProvincial,
                                    BoletinTucuman]


def todos() -> list[Conector]:
    lista: list[Conector] = [c() for c in CONECTORES]
    if CONFIG.exists():
        cfg = yaml.safe_load(CONFIG.read_text(encoding="utf-8")) or {}
        for entrada in cfg.get("listados", []) or []:
            if entrada.get("activo", True):
                lista.append(PaginaListado(entrada))
    return lista


__all__ = ["Conector", "Descarga", "todos"]
