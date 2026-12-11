"""Las 24 jurisdicciones, sus nombres en las fuentes y su lugar en el mapa.

El mapa de la app es un mapa de cuadraditos (uno por provincia, ubicados como
en el mapa real) para que cada provincia, incluida la Ciudad de Buenos Aires,
sea un botón grande y fácil de tocar en el celular.
"""
from __future__ import annotations

import re
import unicodedata

# código: (nombre, columna, fila)
PROVINCIAS: dict[str, tuple[str, int, int]] = {
    "JUJ": ("Jujuy", 1, 0),
    "SAL": ("Salta", 2, 0),
    "FOR": ("Formosa", 3, 0),
    "MIS": ("Misiones", 4, 0),
    "CAT": ("Catamarca", 1, 1),
    "TUC": ("Tucumán", 2, 1),
    "CHA": ("Chaco", 3, 1),
    "COR": ("Corrientes", 4, 1),
    "LRJ": ("La Rioja", 1, 2),
    "SDE": ("Santiago del Estero", 2, 2),
    "SFE": ("Santa Fe", 3, 2),
    "ERI": ("Entre Ríos", 4, 2),
    "SJU": ("San Juan", 0, 2),
    "CBA": ("Córdoba", 2, 3),
    "BAS": ("Buenos Aires", 3, 3),
    "CABA": ("Ciudad de Buenos Aires", 4, 3),
    "MZA": ("Mendoza", 0, 3),
    "SLU": ("San Luis", 1, 3),
    "NQN": ("Neuquén", 0, 4),
    "LPA": ("La Pampa", 1, 4),
    "RNE": ("Río Negro", 1, 5),
    "CHU": ("Chubut", 1, 6),
    "SCR": ("Santa Cruz", 1, 7),
    "TDF": ("Tierra del Fuego", 2, 8),
}


def plano(texto: str | None) -> str:
    """Mayúsculas sin acentos ni signos: 'Córdoba' -> 'CORDOBA'."""
    t = unicodedata.normalize("NFKD", texto or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).upper()
    return re.sub(r"[^A-Z0-9 ]+", " ", t).strip()


_ALIAS = {plano(n): c for c, (n, _, _) in PROVINCIAS.items()}
_ALIAS.update({
    "CABA": "CABA", "C A B A": "CABA", "CAPITAL FEDERAL": "CABA",
    "CIUDAD AUTONOMA DE BUENOS AIRES": "CABA", "CIUDAD AUTONOMA DE BS AS": "CABA",
    "CIUDAD DE BS AS": "CABA",
    "BUENOS AIRES": "BAS", "PROVINCIA DE BUENOS AIRES": "BAS", "BS AS": "BAS",
    "SANTIAGO DEL ESTERO": "SDE",
})


def codigo(nombre: str | None) -> str | None:
    """Código de provincia a partir de como la escribe cada fuente."""
    p = re.sub(r"\s+", " ", plano(nombre))
    if not p:
        return None
    if p in _ALIAS:
        return _ALIAS[p]
    if p.startswith("TIERRA DEL FUEGO"):
        return "TDF"
    for alias, c in sorted(_ALIAS.items(), key=lambda x: -len(x[0])):
        if p.startswith(alias):
            return c
    return None
