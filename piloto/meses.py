"""Meses a recorrer al cargar un histórico, del más nuevo al más viejo.

Uso:  python -m piloto.meses 2026-01 [2026-12]
Escribe una línea por mes: "primer_día último_día" (el mes actual, hasta hoy).
"""
from __future__ import annotations

import calendar
import sys
from datetime import date


def meses(desde: str, hasta: str = "", hoy: date | None = None) -> list[tuple[date, date]]:
    hoy = hoy or date.today()
    a, m = (int(x) for x in (hasta or f"{hoy:%Y-%m}").split("-"))
    a0, m0 = (int(x) for x in desde.split("-"))
    out = []
    while (a, m) >= (a0, m0):
        ini = date(a, m, 1)
        if ini <= hoy:
            out.append((ini, min(date(a, m, calendar.monthrange(a, m)[1]), hoy)))
        a, m = (a, m - 1) if m > 1 else (a - 1, 12)
    return out


if __name__ == "__main__":
    for d, h in meses(*sys.argv[1:3]):
        print(d, h)
