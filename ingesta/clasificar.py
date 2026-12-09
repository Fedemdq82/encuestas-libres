"""Clasificación diaria de todo lo descargado: categoría, importancia, afectados
y si conviene convertirlo en asunto. Modelo chico y barato (ver config)."""
from __future__ import annotations

import json

from . import almacen, config, lotes

LARGO_EXTRACTO = 6000  # la clasificación mira el comienzo del texto, no la norma entera


def esquema() -> dict:
    return {
        "type": "object",
        "properties": {
            "categoria": {"type": "string", "enum": list(config.categorias())},
            "subtema": {"type": "string"},
            "importancia": {"type": "integer", "enum": [1, 2, 3, 4, 5]},
            "motivo_importancia": {"type": "string"},
            "afectados": {"type": "array", "items": {"type": "string"}},
            "ambito_territorial": {"type": "string"},
            "candidato_asunto": {"type": "boolean"},
        },
        "required": ["categoria", "subtema", "importancia", "motivo_importancia",
                     "afectados", "ambito_territorial", "candidato_asunto"],
        "additionalProperties": False,
    }


def _claves(r: dict) -> list[str]:
    ex = r.get("extra") or {}
    return [k for k in (ex.get("clave_norma"), ex.get("expediente")) if k]


def marcar_duplicados() -> list[dict]:
    """La misma norma o expediente puede llegar por dos fuentes (por ejemplo
    Boletín Oficial e InfoLEG, o Diputados y Senado). Se clasifica una sola vez
    y las demás quedan enlazadas como duplicadas."""
    conocidas: dict[str, str] = {}
    for r in almacen.items():
        if r.get("estado") not in ("descargado", "duplicado"):
            for k in _claves(r):
                conocidas.setdefault(k, r["id"])
    nuevos = []
    for r in almacen.items(estado="descargado"):
        original = next((conocidas[k] for k in _claves(r) if k in conocidas), None)
        if original and original != r["id"]:
            almacen.actualizar(r, estado="duplicado", duplicado_de=original)
            continue
        for k in _claves(r):
            conocidas.setdefault(k, r["id"])
        nuevos.append(r)
    return nuevos


def solicitud(r: dict) -> dict:
    texto_prompt, _ = config.prompt("clasificar")
    cats = "\n".join(f"- {k}: {v}" for k, v in config.categorias().items())
    datos = {
        "fuente": r["fuente"], "tipo": r["tipo"], "jurisdiccion": r["jurisdiccion_clave"],
        "norma": r.get("norma"), "organismo": r.get("organismo"), "titulo": r.get("titulo"),
        "sumario_oficial": r.get("sumario_oficial"),
        "comienzo_del_texto": (r.get("texto") or "")[:LARGO_EXTRACTO] or None,
        # Criterio oficial previo: comisión de primer giro u organismo que dicta.
        "categoria_sugerida": (config.categoria_por_comision((r.get("extra") or {}).get("comision"))
                               or config.categoria_por_organismo(r.get("organismo"))),
    }
    cfg = config.ingesta()
    return {
        "model": cfg["modelos"]["clasificar"],
        "max_tokens": 4000,
        "system": f"{texto_prompt}\n\nCategorías posibles:\n{cats}",
        "messages": [{"role": "user", "content":
                      "Clasificá esta publicación. Si viene texto, es solo el comienzo "
                      f"(primeros {LARGO_EXTRACTO} caracteres).\n\n"
                      + json.dumps(datos, ensure_ascii=False, indent=1)}],
        "output_config": {"effort": cfg["esfuerzo"]["clasificar"],
                          "format": {"type": "json_schema", "schema": esquema()}},
    }


def enviar() -> str | None:
    nuevos = marcar_duplicados()
    print(f"  {len(nuevos)} publicaciones para clasificar")
    _, version = config.prompt("clasificar")
    solicitudes = [(r["id"], solicitud(r), {"prompt": version}) for r in nuevos]
    for r in nuevos:  # antes de enviar: con Claude Code la respuesta llega enseguida
        almacen.actualizar(r, estado="clasificando")
    try:
        return lotes.enviar("clasificar", solicitudes)
    except Exception:
        for r in nuevos:
            revertir(r["id"])
        raise


def revertir(item_id: str) -> None:
    r = almacen.buscar(item_id)
    if r and r.get("estado") == "clasificando":
        almacen.actualizar(r, estado="descargado")


def manejar(item_id: str, meta: dict, msg) -> None:
    r = almacen.buscar(item_id)
    if r is None:
        return
    texto = next((b.text for b in msg.content if b.type == "text"), "")
    try:
        c = json.loads(texto)
    except json.JSONDecodeError:
        print(f"  [clasificar] {item_id}: respuesta no es JSON válido")
        revertir(item_id)
        return
    if c["categoria"] in ("administrativo_rutinario", "ceremonial"):
        c["candidato_asunto"] = False  # regla dura, no depende del modelo
    c.update(modelo=msg.model, prompt=meta.get("prompt"), fecha=almacen.ahora())
    almacen.actualizar(r, clasificacion=c, estado="clasificado")
