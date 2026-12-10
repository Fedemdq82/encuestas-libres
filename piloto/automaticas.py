"""Fichas automáticas: lleva a la app los borradores que la ingesta diaria
genera con IA (datos/fichas/<id>.json), sin pasos a mano.

Entran solo si:
- el borrador terminó (tiene texto con citas y banco de preguntas),
- cada frase que se publica tiene una cita que aparece tal cual en el
  documento oficial descargado (las frases sin cita se dejan afuera),
- hay al menos una pregunta fácil, una media y una difícil con cita válida.

Se publican con `revisada: false` y `origen: automatica`, así la app las
marca como borrador de IA sin revisión humana. Una ficha escrita a mano en
piloto/fichas.yaml para el mismo documento tiene prioridad.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .armar import ITEMS, RAIZ, buscar_item, normalizar

FICHAS_IA = RAIZ / "datos" / "fichas"
CATEGORIAS = RAIZ / "config" / "categorias.yaml"
NIVEL = {"facil": "Fácil", "media": "Media", "dificil": "Difícil"}
ESTADOS = ("borrador", "en_revision_humana", "publicada")


def _temas() -> dict:
    import yaml
    try:
        return yaml.safe_load(CATEGORIAS.read_text(encoding="utf-8")).get("categorias", {})
    except FileNotFoundError:
        return {}


def _tema(item: dict, temas: dict) -> str:
    cat = (item.get("clasificacion") or {}).get("categoria")
    texto = temas.get(cat) or "General"
    return texto.split(",")[0].strip()


def _pregunta_opinion(item: dict) -> str:
    if item.get("tipo") == "proyecto_en_tramite":
        return "¿Querés que se apruebe este proyecto?"
    if item.get("tipo") == "consulta_publica":
        return "¿Estás de acuerdo con esta propuesta?"
    tipo = (item.get("norma") or item.get("titulo") or "").split(" ")[0].lower()
    return "¿Estás de acuerdo con este decreto?" if tipo.startswith("decreto") else \
        "¿Estás de acuerdo con esta ley?" if tipo.startswith("ley") else "¿Estás de acuerdo con esta norma?"


def _frases(ficha: dict, texto_doc: str) -> list[dict]:
    """Frases con cita verificada, en el orden del borrador."""
    salida = []
    for b in ficha.get("bloques") or []:
        frase = re.sub(r"\s+", " ", b.get("texto") or "").strip(" #\n")
        citas = [c.get("texto_citado", "").strip() for c in b.get("citas") or []]
        citas = [c for c in citas if len(c) >= 10 and normalizar(c) in texto_doc]
        if len(frase) >= 15 and citas:
            salida.append({"texto": frase, "cita": citas[0]})
    return salida


def _preguntas(ficha: dict, texto_doc: str) -> list[dict]:
    elegidas = []
    for dif in ("facil", "media", "dificil"):
        for p in ficha.get("preguntas") or []:
            if p.get("dificultad") == dif and normalizar(p.get("cita_textual", "")) in texto_doc \
                    and 0 <= p.get("indice_correcta", -1) < len(p.get("opciones", [])):
                elegidas.append({"texto": p["pregunta"], "nivel": NIVEL[dif], "opciones": p["opciones"],
                                 "correcta": p["indice_correcta"], "cita": p["cita_textual"]})
                break
    return elegidas


def convertir(ficha: dict, item: dict, temas: dict | None = None) -> dict | None:
    """Borrador de la ingesta -> ficha de la app, o None si no cumple las reglas."""
    if ficha.get("estado") not in ESTADOS:
        return None
    texto_doc = normalizar(item.get("texto") or "")
    frases = _frases(ficha, texto_doc)
    preguntas = _preguntas(ficha, texto_doc)
    if len(frases) < 2 or len(preguntas) < 3:
        return None
    titulo = re.sub(r"\s+", " ", ficha.get("titulo") or item.get("norma") or item.get("titulo") or "").strip()
    return {
        "id": re.sub(r"[^a-z0-9-]+", "-", item["id"].lower()).strip("-")[:60],
        "item": item["id"],
        "titulo": titulo[:160],
        "tema": _tema(item, temas if temas is not None else _temas()),
        "revisada": False,
        "origen": "automatica",
        "alertas": len(ficha.get("alertas") or []),
        "pregunta": _pregunta_opinion(item),
        "resumen": frases[0],
        "puntos": frases[1:9],
        "costo": {"texto": "La ficha automática no analiza el costo. Revisá el texto oficial."},
        "preguntas": preguntas,
    }


def recolectar(excluir_items: set[str]) -> list[dict]:
    if not FICHAS_IA.exists():
        return []
    temas = _temas()
    salida = []
    for p in sorted(FICHAS_IA.glob("*.json")):
        try:
            ficha = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        item_id = p.stem
        if item_id in excluir_items:
            continue
        try:
            item = buscar_item(item_id)
        except FileNotFoundError:
            continue
        f = convertir(ficha, item, temas)
        if f:
            salida.append(f)
    return salida
