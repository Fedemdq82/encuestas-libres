"""Baja y arma los datos de "Qué hace cada legislador".

    python -m congreso                  # Senado y Diputados
    python -m congreso --camara senado  # una sola cámara
    python -m congreso --solo-armar     # rearma la app con lo ya bajado

Guarda lo bajado en datos/congreso/ (así cada corrida solo baja lo nuevo) y
escribe los archivos de la app en docs/app/datos/congreso/.
"""
from __future__ import annotations

import argparse
import json
import sys
import traceback
from datetime import date
from pathlib import Path

from ingesta import http

from . import armar, diputados, senado

# Desde el 10/12/2025 el Congreso tiene su composición actual. Las votaciones y
# los proyectos se cuentan desde esa fecha, igual para todos.
DESDE = "2025-12-10"
DATOS = Path("datos/congreso")


def _leer(p: Path, defecto):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return defecto


def _guardar(p: Path, datos) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def bajar(camara: str, modulo, s, max_proyectos: int) -> list[str]:
    """Baja una cámara. Devuelve los problemas encontrados (vacío si anduvo bien)."""
    base = DATOS / camara
    problemas: list[str] = []

    if camara == "senado":
        legis = modulo.descargar_listado(s)
    else:
        legis = modulo.descargar_nomina(s)
        try:
            _guardar(base / "datos_abiertos.json", modulo.descargar_datos_abiertos(s, DESDE))
        except Exception as e:
            problemas.append(f"datos abiertos de Diputados: {e}")
    _guardar(base / "legisladores.json", legis)
    print(f"{camara}: {len(legis)} legisladores")

    if camara == "senado":
        actas: list[dict] = []
        for anio in range(int(DESDE[:4]), date.today().year + 1):
            actas += [a for a in modulo.descargar_actas(s, anio) if a["fecha"] >= DESDE]
    else:
        actas = modulo.descargar_votaciones(s, DESDE)
    _guardar(base / "votaciones.json", actas)
    nuevas = [a for a in actas if not (base / "votos" / f"{a['id']}.json").exists()]
    print(f"{camara}: {len(actas)} votaciones desde {DESDE}, {len(nuevas)} sin bajar")
    for a in nuevas:
        try:
            votos = modulo.descargar_detalle(s, a["id"]) if camara == "senado" else modulo.descargar_votacion(s, a["id"])
            _guardar(base / "votos" / f"{a['id']}.json", votos)
        except Exception as e:  # una votación caída no frena las demás
            problemas.append(f"votación {a['id']}: {e}")

    # Proyectos: se recorre a cada legislador de lo más nuevo hacia atrás hasta
    # llegar a lo ya guardado. Con max_proyectos se reparte la primera carga en
    # varias corridas.
    hechos = 0
    for l in legis:
        if hechos >= max_proyectos:
            print(f"{camara}: tope de {max_proyectos} legisladores por corrida; el resto sigue la próxima")
            break
        p = base / "proyectos" / f"{l['id']}.json"
        previos = _leer(p, None)
        try:
            nuevos = modulo.descargar_proyectos(s, l, DESDE, {x["exp"] for x in previos or []})
        except Exception as e:
            problemas.append(f"proyectos de {l['apellido']}: {e}")
            continue
        if previos is None or nuevos:
            _guardar(p, nuevos + (previos or []))
        if previos is None:
            hechos += 1
    return problemas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m congreso")
    ap.add_argument("--camara", choices=["senado", "diputados"], action="append")
    ap.add_argument("--solo-armar", action="store_true")
    ap.add_argument("--max-nuevos", type=int, default=400,
                    help="legisladores nuevos (sin proyectos guardados) a recorrer por corrida")
    args = ap.parse_args(argv)
    camaras = args.camara or ["senado", "diputados"]
    problemas: list[str] = []
    caidas: list[str] = []
    if not args.solo_armar:
        s = http.sesion()
        for c in camaras:
            try:
                problemas += bajar(c, senado if c == "senado" else diputados, s, args.max_nuevos)
            except Exception as e:
                traceback.print_exc()
                caidas.append(c)
                problemas.append(f"{c}: {type(e).__name__}: {e}")
    resumen = armar.armar(DATOS, DESDE)
    print(json.dumps(resumen, ensure_ascii=False))
    for p in problemas:
        print("Problema:", p, file=sys.stderr)
    return 1 if caidas else 0


if __name__ == "__main__":
    sys.exit(main())
