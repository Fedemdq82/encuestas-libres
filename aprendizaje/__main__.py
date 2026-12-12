"""Motor de autoaprendizaje.

    python -m aprendizaje repasar            # repasa todo el histórico, sin IA (gratis)
    python -m aprendizaje aplicar            # pasa las palabras "seguras" a config/temas_cotidianos.yaml
    python -m aprendizaje probar "TÍTULO"    # muestra cómo queda un título en simple

Lo que escribe `repasar` (en datos/aprendizaje/):
- informe.md: para leer. Cómo andan las reglas y qué propone el motor.
- propuestas.json: lo mismo, para programas (y para la corrida con IA).
- leyes.json: número de ley -> nombre común. Lo usa el decodificador todos los días.
- dudosos.json: títulos que las reglas no entienden. Para la corrida con IA.
- historial.csv: una línea por corrida, para ver si cada vez se entiende más.

También repasa las compras del Estado (aprendizaje/compras.py): aprende
palabras para los rubros de config/rubros_compras.yaml usando las compras del
portal que traen rubro oficial. `aplicar` pasa también esas palabras seguras.
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from datetime import date

from . import compras, corpus, glosario, leyes, temas
from .corpus import RAIZ

SALIDA = RAIZ / "datos" / "aprendizaje"
NOMBRES_FUENTE = {"diputados": "Proyectos de Diputados", "senado": "Proyectos del Senado",
                  "boletin_nacion": "Boletín Oficial de la Nación", "legislatura_tucuman": "Legislatura de Tucumán",
                  "provincias": "Leyes de las provincias", "agenda": "Lo que muestra hoy la app"}


def _pct(x) -> str:
    return "–" if x is None else f"{round(x * 100)}%"


def repasar(carpeta=corpus.HISTORICO, salida=SALIDA, hoy: str | None = None, agenda=corpus.AGENDA) -> dict:
    cfg = corpus.config()
    titulos = corpus.cargar(carpeta, agenda)
    reglas = temas.reglas_actuales()
    clas = temas.Clasificador(reglas)
    temas.preparar(titulos, clas)

    evaluacion = temas.evaluar(titulos, clas)
    palabras = temas.proponer_palabras(titulos, reglas, cfg)
    flojas = temas.palabras_flojas(titulos, clas, cfg)
    leyes_ok = leyes.aprender(titulos, corpus.leyes_sumario(carpeta), cfg["leyes"]["minimo_menciones"])
    glos = glosario.proponer(titulos, glosario.cargar())
    dud = temas.dudosos(titulos)

    hoy = hoy or date.today().isoformat()
    propuestas = {"fecha": hoy, "titulos_repasados": len(titulos), "evaluacion": evaluacion,
                  "palabras_nuevas": palabras, "palabras_flojas": flojas, "glosario": glos,
                  "leyes_aprendidas": len(leyes_ok), "compras": compras.repasar(cfg)}
    salida.mkdir(parents=True, exist_ok=True)
    _json(salida / "propuestas.json", propuestas)
    _json(salida / "leyes.json", leyes_ok)
    _json(salida / "dudosos.json", dud)
    (salida / "informe.md").write_text(informe(propuestas, leyes_ok), encoding="utf-8")
    _historial(salida / "historial.csv", hoy, evaluacion, len(palabras), len(leyes_ok))
    return propuestas


def _json(ruta, datos):
    ruta.write_text(json.dumps(datos, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _historial(ruta, hoy, ev, n_palabras, n_leyes):
    filas = []
    if ruta.exists():
        with ruta.open(encoding="utf-8", newline="") as f:
            filas = [r for r in csv.DictReader(f) if r["fecha"] != hoy]
    dip = ev["por_fuente"].get("diputados", {})
    ag = ev["por_fuente"].get("agenda", {})
    filas.append({"fecha": hoy, "acierto_diputados": dip.get("acierto", ""),
                  "entendidos_diputados": dip.get("entendidos", ""), "entendidos_app": ag.get("entendidos", ""),
                  "palabras_propuestas": n_palabras, "leyes_conocidas": n_leyes})
    with ruta.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[-1]))
        w.writeheader()
        w.writerows(filas)


def informe(p: dict, leyes_ok: dict) -> str:
    ev = p["evaluacion"]
    L = [f"# Lo que aprendió el motor ({p['fecha']})", "",
         f"Repasó {p['titulos_repasados']:,} títulos de proyectos y normas. No usa IA.".replace(",", "."), "",
         "## Cuánto se entiende hoy", "",
         "\"Entendidos\": títulos a los que las reglas les encuentran un tema de la vida diaria. "
         "\"Acierto\": de los proyectos de Diputados, cuántos caen en el mismo tema que la comisión que los estudia.", "",
         "| Fuente | Títulos | Entendidos | Acierto |", "|---|---:|---:|---:|"]
    for f, d in ev["por_fuente"].items():
        L.append(f"| {NOMBRES_FUENTE.get(f, f)} | {d['titulos']:,} | {_pct(d['entendidos'])} | {_pct(d.get('acierto'))} |".replace(",", "."))
    L += ["", "| Tema | Proyectos con etiqueta | Los encuentra | Acierta cuando lo pone |", "|---|---:|---:|---:|"]
    for k, d in ev["por_tema"].items():
        L.append(f"| {k} | {d['etiquetados']} | {_pct(d['encuentra'])} | {_pct(d['acierta'])} |")
    L += ["", "## Palabras nuevas que propone", "",
          "Marcadas ✅ las seguras: entran solas en el PR semanal. Las otras quedan para que las mire la IA o una persona.", "",
          "| | Palabra | Tema | Títulos | Acierta | Arregla | Ejemplo |", "|---|---|---|---:|---:|---:|---|"]
    for m in p["palabras_nuevas"]:
        L.append(f"| {'✅' if m['segura'] else '·'} | {m['palabra']} | {m['tema']} | {m['titulos']} | {_pct(m['precision'])} | {m['ganancia']} | {_corto(m['ejemplos'][0])} |")
    L += ["", "## Palabras de las reglas que aciertan poco", "",
          "Cuando esta palabra decide el tema, la comisión casi nunca está de acuerdo. Puede ser que haya que sacarla, "
          "moverla a otro tema o cambiar el orden de los temas.", "",
          "| Palabra | Tema | Decide en | Acierta | Ejemplo de error |", "|---|---|---:|---:|---|"]
    for f in p["palabras_flojas"]:
        L.append(f"| {f['palabra']} | {f['tema']} | {f['decide_en']} | {_pct(f['acierta'])} | {_corto(f['ejemplos_mal'][0] if f['ejemplos_mal'] else '')} |")
    g = p["glosario"]
    L += ["", "## Para el glosario (config/glosario.yaml)", "", "Abreviaturas que se repiten y todavía no se traducen:", ""]
    L += [f"- `{a['abreviatura']}` ({a['veces']} veces), quizás \"{a['quizas']}\"" for a in g["abreviaturas"]]
    L += ["", "Comienzos de título frecuentes sin traducción simple:", ""]
    L += [f"- \"{c['comienzo']}…\" ({c['veces']} veces)" for c in g["comienzos"]]
    conocidas = sorted(leyes_ok.items(), key=lambda kv: -kv[1]["menciones"])[:15]
    L += ["", f"## Leyes que reconoce por número: {len(leyes_ok)}", "", "Las más citadas:", ""]
    L += [f"- Ley {n[:-3]}.{n[-3:]}: {d['nombre']} ({d['menciones']} menciones)" for n, d in conocidas]
    L += compras.informe(p["compras"]) if "compras" in p else []
    return "\n".join(L) + "\n"


def _corto(t: str, n: int = 90) -> str:
    t = t.replace("|", "/")
    return t if len(t) <= n else t[: n - 1] + "…"


def aplicar(solo_seguras: bool = True, propuestas_ruta=SALIDA / "propuestas.json", reglas_ruta=temas.TEMAS_CONFIG,
            compras_ruta=compras.RUBROS_CONFIG) -> list[dict]:
    """Agrega las palabras propuestas a config/temas_cotidianos.yaml (y las de
    compras a config/rubros_compras.yaml), sin tocar el resto del archivo."""
    p = json.loads(propuestas_ruta.read_text(encoding="utf-8"))
    hechas = _agregar(p["palabras_nuevas"], solo_seguras, reglas_ruta)
    if compras_ruta and "compras" in p:
        hechas += [dict(m, rubro_compras=True) for m in _agregar(p["compras"]["palabras_nuevas"], solo_seguras, compras_ruta)]
    return hechas


def _agregar(propuestas: list[dict], solo_seguras: bool, reglas_ruta) -> list[dict]:
    nuevas = [m for m in propuestas if m["segura"] or not solo_seguras]
    texto = reglas_ruta.read_text(encoding="utf-8")
    hechas = []
    for m in nuevas:
        # Busca el bloque del tema y su línea "palabras: [...]".
        rx = re.compile(r"(^  " + re.escape(m["tema"]) + r":\n(?:    .*\n)*?    palabras: \[)([^\]]*)(\])", re.M)
        coincide = rx.search(texto)
        if not coincide or m["palabra"] in [x.strip() for x in coincide.group(2).split(",")]:
            continue
        texto = texto[: coincide.end(2)] + f", {m['palabra']}" + texto[coincide.end(2):]
        hechas.append(m)
    reglas_ruta.write_text(texto, encoding="utf-8")
    return hechas


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python -m aprendizaje", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("repasar", help="repasa todo el histórico y escribe datos/aprendizaje/")
    a = sub.add_parser("aplicar", help="pasa las palabras propuestas a las reglas")
    a.add_argument("--todas", action="store_true", help="también las que no son seguras")
    pr = sub.add_parser("probar", help="muestra un título en simple y su tema")
    pr.add_argument("titulo")
    pr.add_argument("--tipo", default=None)
    args = ap.parse_args(argv)

    if args.cmd == "repasar":
        p = repasar()
        dip = p["evaluacion"]["por_fuente"].get("diputados", {})
        print(f"Repasados {p['titulos_repasados']} títulos. Acierto en Diputados: {_pct(dip.get('acierto'))}. "
              f"Palabras propuestas: {len(p['palabras_nuevas'])} "
              f"({sum(m['segura'] for m in p['palabras_nuevas'])} seguras). Leyes conocidas: {p['leyes_aprendidas']}.")
        c = p["compras"]
        print(f"Compras: {c['compras_repasadas']} repasadas, {c['con_rubro_oficial']} con rubro oficial; "
              f"palabras propuestas: {len(c['palabras_nuevas'])} ({sum(m['segura'] for m in c['palabras_nuevas'])} seguras).")
    elif args.cmd == "aplicar":
        hechas = aplicar(solo_seguras=not args.todas)
        for m in hechas:
            donde = "rubros_compras" if m.get("rubro_compras") else "temas_cotidianos"
            print(f"+ {m['palabra']} -> {m['tema']} en {donde} (arregla {m['ganancia']})")
        print(f"{len(hechas)} palabras agregadas")
    elif args.cmd == "probar":
        from piloto.cotidiano import clasificar

        from .decodificar import simplificar
        s = simplificar(args.titulo, args.tipo)
        print("En simple:", s["simple"])
        if s["que_es"]:
            print("Qué es:   ", s["que_es"])
        print("Tema:     ", clasificar(args.titulo))
    return 0


if __name__ == "__main__":
    sys.exit(main())
