"""Autoaprendizaje para los rubros de las compras del Estado.

Igual que con los proyectos de ley (aprendizaje/temas.py), pero los ejemplos
son las compras del portal de Tucumán que traen rubro oficial: el propio
Estado dice "MEDICAMENTOS" o "ALQUILER DE VEHICULOS", y eso se traduce a un
rubro de la vida diaria (config/rubros_compras.yaml). Con esos ejemplos se
mide cómo andan las palabras y se proponen palabras nuevas, para reconocer el
rubro de las compras que no lo traen (avisos del Boletín Oficial).

Sin IA. Las palabras "seguras" se aplican en el PR semanal.
"""
from __future__ import annotations

import yaml

from compras import portal_tucuman
from compras.rubros import CONFIG as RUBROS_CONFIG
from compras.rubros import por_portal
from piloto.cotidiano import _plano

from . import temas


def reglas_actuales(ruta=RUBROS_CONFIG) -> dict[str, list[str]]:
    cfg = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return {k: [_plano(p) for p in v["palabras"]] for k, v in cfg["rubros"].items()}


def cargar(filas: list[dict] | None = None) -> list[dict]:
    """Compras del portal como "títulos" para el motor: el texto es el primer
    renglón (lo que se compra) y la etiqueta, el rubro oficial traducido."""
    filas = portal_tucuman.leer_listado() if filas is None else filas
    out, vistos = [], set()
    for f in filas:
        texto = (f.get("renglon") or "").strip()
        clave = (texto.lower(), f.get("rubro"))
        if not texto or clave in vistos:  # el mismo llamado repetido no cuenta dos veces
            continue
        vistos.add(clave)
        out.append({"fuente": "portal_tucuman", "id": f.get("id_compra") or "", "titulo": texto,
                    "tipo": "", "etiqueta": por_portal(f.get("rubro")), "comision": f.get("rubro")})
    return out


def repasar(cfg: dict, filas: list[dict] | None = None) -> dict:
    compras = cargar(filas)
    reglas = reglas_actuales()
    clas = temas.Clasificador(reglas)
    temas.preparar(compras, clas)
    c = {"palabras": {**cfg["palabras"], **cfg.get("compras", {})}}
    return {"compras_repasadas": len(compras),
            "con_rubro_oficial": sum(1 for t in compras if t["etiqueta"]),
            "evaluacion": temas.evaluar(compras, clas),
            "palabras_nuevas": temas.proponer_palabras(compras, reglas, c),
            "palabras_flojas": temas.palabras_flojas(compras, clas, c)}


def informe(p: dict) -> list[str]:
    def pct(x):
        return "–" if x is None else f"{round(x * 100)}%"
    if not p["compras_repasadas"]:
        return ["", "## Compras del Estado", "",
                "Todavía no hay listado del portal (datos/compras/tucuman/portal_listado.csv.gz). "
                "Lo baja `python -m compras listado` desde el runner en Argentina."]
    ev = p["evaluacion"]["por_fuente"].get("portal_tucuman", {})
    L = ["", "## Compras del Estado: rubros de la vida diaria", "",
         f"Repasó {p['compras_repasadas']:,} compras del portal de Tucumán; {p['con_rubro_oficial']:,} traen un rubro oficial "
         "que se puede traducir. Esas sirven de ejemplo.".replace(",", "."), "",
         f"- Las palabras encuentran rubro en el {pct(ev.get('entendidos'))} de las compras.",
         f"- Cuando hay rubro oficial, aciertan el {pct(ev.get('acierto'))}.", "",
         "| Rubro | Con rubro oficial | Las palabras lo encuentran | Aciertan cuando lo ponen |", "|---|---:|---:|---:|"]
    for k, d in p["evaluacion"]["por_tema"].items():
        L.append(f"| {k} | {d['etiquetados']} | {pct(d['encuentra'])} | {pct(d['acierta'])} |")
    L += ["", "Palabras nuevas que propone (✅ seguras, entran solas en el PR):", "",
          "| | Palabra | Rubro | Compras | Acierta | Arregla | Ejemplo |", "|---|---|---|---:|---:|---:|---|"]
    for m in p["palabras_nuevas"]:
        ej = m["ejemplos"][0].replace("|", "/")[:90]
        L.append(f"| {'✅' if m['segura'] else '·'} | {m['palabra']} | {m['tema']} | {m['titulos']} | {pct(m['precision'])} | {m['ganancia']} | {ej} |")
    if p["palabras_flojas"]:
        L += ["", "Palabras de las reglas que aciertan poco:", ""]
        L += [f"- `{f['palabra']}` ({f['tema']}): acierta {pct(f['acierta'])} de {f['decide_en']} veces" for f in p["palabras_flojas"]]
    return L
