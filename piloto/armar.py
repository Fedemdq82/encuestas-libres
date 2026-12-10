"""Verifica las fichas del piloto contra el texto oficial y arma el JSON de la app.

Cada `cita` de piloto/fichas.yaml tiene que aparecer tal cual en el texto que
la ingesta descargó del Boletín Oficial (se comparan con los espacios y saltos
de línea normalizados). Si una cita no aparece, no se escribe nada.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).resolve().parent.parent
FICHAS = RAIZ / "piloto" / "fichas.yaml"
ITEMS = RAIZ / "datos" / "items"
SALIDA = RAIZ / "docs" / "app" / "datos" / "normas.json"

NIVELES = ("Fácil", "Media", "Difícil")


def normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto.replace("\r", "")).strip()


def buscar_item(item_id: str) -> dict:
    fuente = item_id.split("--", 1)[0]
    hallados = sorted((ITEMS / fuente).glob(f"*/{item_id}.json"))
    if not hallados:
        raise FileNotFoundError(f"No está descargado el item {item_id} en datos/items/{fuente}/")
    return json.loads(hallados[-1].read_text(encoding="utf-8"))


def citas_de(ficha: dict):
    """Recorre todos los bloques con cita de una ficha: (lugar, cita)."""
    for clave in ("resumen", "a_quien", "costo", "fundamentos", "fechas"):
        bloque = ficha.get(clave)
        if bloque and bloque.get("cita"):
            yield clave, bloque["cita"]
    for i, p in enumerate(ficha.get("puntos", [])):
        yield f"puntos[{i}]", p.get("cita")
    for i, q in enumerate(ficha.get("preguntas", [])):
        yield f"preguntas[{i}]", q.get("cita")


def errores_de(ficha: dict, item: dict) -> list[str]:
    errores = []
    texto = normalizar(item.get("texto") or "")
    for lugar, cita in citas_de(ficha):
        if not cita:
            errores.append(f"{lugar}: falta la cita")
        elif normalizar(cita) not in texto:
            errores.append(f"{lugar}: la cita no aparece en el documento oficial: {cita[:80]!r}")
    for i, q in enumerate(ficha.get("preguntas", [])):
        if q.get("nivel") not in NIVELES:
            errores.append(f"preguntas[{i}]: nivel tiene que ser uno de {NIVELES}")
        if not 0 <= q.get("correcta", -1) < len(q.get("opciones", [])):
            errores.append(f"preguntas[{i}]: 'correcta' fuera de rango")
    requeridas = ("id", "titulo", "pregunta", "resumen", "puntos", "costo", "preguntas")
    if ficha.get("origen") != "automatica":
        requeridas += ("a_quien",)
    for clave in requeridas:
        if not ficha.get(clave):
            errores.append(f"falta '{clave}'")
    return errores


def tipo_de(item: dict) -> str:
    titulo = item.get("titulo", "").upper()
    for prefijo, tipo in (("LEY", "Ley"), ("DECRETO", "Decreto"), ("RESOLUCI", "Resolución"), ("ACORDADA", "Acordada")):
        if titulo.startswith(prefijo):
            return tipo
    return "Norma"


def nombre_jurisdiccion(item: dict) -> str:
    j = item.get("jurisdiccion") or {}
    if j.get("nivel") == "nacional":
        return "Nación"
    if j.get("nivel") in ("municipal", "comunal") and j.get("municipio"):
        return j["municipio"] if j.get("nivel") == "comunal" else f"Municipio de {j['municipio']}"
    return f"Provincia de {j.get('provincia') or 'Tucumán'}"


def armar(fichas_path: Path = FICHAS, automaticas: bool = True) -> tuple[list[dict], list[str]]:
    datos = yaml.safe_load(fichas_path.read_text(encoding="utf-8"))
    if automaticas:
        from .automaticas import recolectar
        manuales = {f["item"] for f in datos["fichas"]}
        datos["fichas"] = datos["fichas"] + recolectar(manuales)
    normas, errores = [], []
    ids = set()
    for ficha in datos["fichas"]:
        if ficha["id"] in ids:
            errores.append(f"{ficha['id']}: id repetido")
        ids.add(ficha["id"])
        try:
            item = buscar_item(ficha["item"])
        except FileNotFoundError as e:
            errores.append(f"{ficha['id']}: {e}")
            continue
        errores += [f"{ficha['id']}: {e}" for e in errores_de(ficha, item)]
        extra = item.get("extra") or {}
        normas.append({
            **{k: v for k, v in ficha.items() if k != "item"},
            "fuente": {
                "item": item["id"],
                "titulo_oficial": item.get("titulo"),
                "tipo": tipo_de(item),
                "organismo": item.get("organismo"),
                "jurisdiccion": nombre_jurisdiccion(item),
                "nivel": (item.get("jurisdiccion") or {}).get("nivel") or "provincial",
                "municipio": (item.get("jurisdiccion") or {}).get("municipio"),
                "publicado": item.get("fecha"),
                "edicion": extra.get("edicion"),
                "url": item.get("url"),
                "sha256": (item.get("original") or {}).get("sha256"),
                "texto": item.get("texto", "").replace("\r", ""),
            },
        })
    return normas, errores


def main() -> int:
    normas, errores = armar()
    if errores:
        print("No se publica nada. Hay que corregir:", file=sys.stderr)
        for e in errores:
            print("  -", e, file=sys.stderr)
        return 1
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    salida = {"version": 1, "lugar": "San Miguel de Tucumán", "normas": normas}
    SALIDA.write_text(json.dumps(salida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(normas)} fichas verificadas → {SALIDA.relative_to(RAIZ)}")
    return 0
