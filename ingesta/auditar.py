"""Auditoría automática de cada borrador con un segundo modelo.

El auditor no escribió la ficha: recibe el documento oficial y el borrador y
señala afirmaciones sin respaldo, lenguaje valorativo, desequilibrios y
omisiones. El diseño prevé sumar más adelante un auditor de otro proveedor;
el formato de salida ya admite varios auditores en una lista.
"""
from __future__ import annotations

import json

from . import almacen, config, fichas, lotes

TIPOS = ["sin_respaldo", "lenguaje_valorativo", "desequilibrio", "omision_relevante", "atribucion"]


def esquema() -> dict:
    return {
        "type": "object",
        "properties": {
            "problemas": {"type": "array", "items": {
                "type": "object",
                "properties": {
                    "frase": {"type": "string"},
                    "tipo": {"type": "string", "enum": TIPOS},
                    "explicacion": {"type": "string"},
                },
                "required": ["frase", "tipo", "explicacion"],
                "additionalProperties": False,
            }},
            "veredicto": {"type": "string", "enum": ["aprobable", "revisar"]},
        },
        "required": ["problemas", "veredicto"],
        "additionalProperties": False,
    }


def solicitud(ficha: dict, texto_doc: str) -> dict:
    cfg = config.ingesta()
    sistema, _ = config.prompt("auditar_ficha")
    borrador = "".join(b["texto"] for b in ficha["bloques"])
    preguntas = json.dumps(ficha.get("preguntas", []), ensure_ascii=False, indent=1)
    return {
        "model": cfg["modelos"]["auditar"],
        "max_tokens": 16000,
        "system": sistema,
        "messages": [{"role": "user", "content": [
            {"type": "document", "source": {"type": "text", "media_type": "text/plain", "data": texto_doc},
             "title": "Documento oficial"},
            {"type": "text", "text": f"<borrador_ficha>\n{borrador}\n</borrador_ficha>\n\n"
                                     f"<banco_preguntas>\n{preguntas}\n</banco_preguntas>\n\n"
                                     "Auditá el borrador y el banco de preguntas."},
        ]}],
        "output_config": {"effort": cfg["esfuerzo"]["auditar"],
                          "format": {"type": "json_schema", "schema": esquema()}},
    }


def enviar() -> str | None:
    solicitudes = []
    _, version = config.prompt("auditar_ficha")
    for r in almacen.items(estado="ficha_borrador"):
        ficha = fichas.leer_ficha(r["id"])
        if ficha.get("estado") != "borrador":
            continue
        texto_doc = fichas.ruta(r["id"], "txt").read_text(encoding="utf-8")
        solicitudes.append((r["id"], solicitud(ficha, texto_doc), {"prompt": version}))
        almacen.actualizar(r, estado="auditando")
    print(f"  {len(solicitudes)} fichas para auditar")
    return lotes.enviar("auditar", solicitudes)


def manejar(item_id: str, meta: dict, msg) -> None:
    ficha = fichas.leer_ficha(item_id)
    r = almacen.buscar(item_id)
    if not ficha or not r:
        return
    resultado = json.loads(next(b.text for b in msg.content if b.type == "text"))
    resultado.update(modelo=msg.model, prompt=meta["prompt"], fecha=almacen.ahora())
    ficha.setdefault("auditorias", []).append(resultado)
    # Regla dura además del veredicto del modelo: con menos del 90 % de frases
    # citadas o con palabras valorativas, la ficha va a revisión sí o sí.
    m = ficha.get("metricas", {})
    ficha["alertas"] = [a for a in [
        "menos del 90 % de frases con cita" if m.get("porcentaje_con_cita", 0) < 90 else None,
        "contiene palabras valorativas" if m.get("palabras_valorativas") else None,
        "auditor pide revisar" if resultado["veredicto"] == "revisar" else None,
        "menos de 6 preguntas con cita verificada" if len(ficha.get("preguntas", [])) < 6 else None,
    ] if a]
    ficha["estado"] = "en_revision_humana"
    almacen.escribir(fichas.ruta(item_id), ficha)
    md = fichas._markdown(ficha)
    if ficha["alertas"] or resultado["problemas"]:
        md += "\n## Auditoría automática\n\n"
        md += "".join(f"- Alerta: {a}\n" for a in ficha["alertas"])
        md += "".join(f"- {p['tipo']}: «{p['frase']}». {p['explicacion']}\n" for p in resultado["problemas"])
    fichas.ruta(item_id, "md").write_text(md, encoding="utf-8")
    almacen.actualizar(r, estado="en_revision_humana")


def revertir(item_id: str) -> None:
    r = almacen.buscar(item_id)
    if r and r.get("estado") == "auditando":
        almacen.actualizar(r, estado="ficha_borrador")
