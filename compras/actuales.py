"""Compras actuales: qué se adjudicó, a quién y por cuánto.

Lee datos/compras/tucuman/boletin_adjudicaciones.yaml (decretos de
adjudicación publicados en el Boletín Oficial, con la cita textual de cada
monto) y arma docs/app/datos/compras_actuales.json para la app.

Orden: de mayor a menor monto en pesos. Se marca el grupo que suma el 80 %
(Pareto). Lo adjudicado en dólares se lista aparte y no se suma.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

from compras.rubros import resumir

RAIZ = Path(__file__).resolve().parent.parent
FUENTE = RAIZ / "datos" / "compras" / "tucuman" / "boletin_adjudicaciones.yaml"
SALIDA = RAIZ / "docs" / "app" / "datos" / "compras_actuales.json"
PARETO = 0.80


def armar(fuente: Path = FUENTE) -> dict:
    d = yaml.safe_load(fuente.read_text(encoding="utf-8"))
    adj = d["adjudicaciones"]
    for a in adj:
        if not a.get("cita") or not a.get("url"):
            raise ValueError(f"{a['id']}: falta cita o url")
    pesos = sorted((a for a in adj if a["moneda"] == "ARS"), key=lambda a: -a["monto"])
    total = sum(a["monto"] for a in pesos)
    acum = 0.0
    for a in pesos:
        a["en_pareto"] = acum < PARETO * total
        acum += a["monto"]
        a["participacion"] = round(100 * a["monto"] / total, 1)
    dolares = sorted((a for a in adj if a["moneda"] != "ARS"), key=lambda a: -a["monto"])
    por_rubro = resumir(pesos)
    resumir(dolares)
    orgs: dict[str, dict] = {}
    for a in pesos:
        o = orgs.setdefault(a["organismo"], {"nombre": a["organismo"], "total": 0.0, "compras": 0})
        o["total"] += a["monto"]
        o["compras"] += 1
    return {
        "version": 1,
        "jurisdiccion": "Provincia de Tucumán",
        "anio": 2026,
        "fuente": d["fuente"],
        "buscado": d["buscado"],
        "pareto": PARETO,
        "total_ars": round(total, 2),
        "adjudicaciones": pesos,
        "en_dolares": dolares,
        "organismos": sorted(orgs.values(), key=lambda o: -o["total"]),
        "por_rubro": por_rubro,
        "sin_adjudicacion_publicada": d.get("sin_adjudicacion_publicada", []),
    }


def main() -> int:
    datos = armar()
    SALIDA.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    n = sum(a["en_pareto"] for a in datos["adjudicaciones"])
    print(f"{len(datos['adjudicaciones'])} adjudicaciones en pesos (${datos['total_ars']:,.0f}); "
          f"{n} suman el {int(PARETO * 100)} %; {len(datos['en_dolares'])} en dólares", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
