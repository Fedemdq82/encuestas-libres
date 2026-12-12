"""Ejemplos para entrenar, más adelante, un modelo de lenguaje abierto y local.

Hoy Claude redacta el resumen y las preguntas de cada ficha y una persona los
revisa. Cada ficha revisada (`revisada: true` en piloto/fichas.yaml) es un
ejemplo resuelto: el texto oficial de entrada y la ficha corregida de salida.
Con mil o dos mil ejemplos se puede ajustar un modelo abierto chico (Llama,
Qwen, Mistral) que corra en una PC, con datos y entrenamiento públicos.

Solo entran las fichas revisadas por una persona: un borrador de la IA sin
revisar no enseña nada que valga la pena copiar. Tampoco entra nada que no
esté ya publicado en el repositorio.

Uso:  python -m piloto.ejemplos
Escribe datos/entrenamiento/fichas.jsonl: una línea por ficha, en el formato
de mensajes que aceptan las herramientas de ajuste más usadas.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import yaml

from piloto.armar import FICHAS, RAIZ, buscar_item, errores_de

SALIDA = RAIZ / "datos" / "entrenamiento" / "fichas.jsonl"
INSTRUCCION = RAIZ / "prompts" / "redactar_ficha.md"
CAMPOS_SALIDA = ("titulo", "resumen", "puntos", "a_quien", "costo", "fundamentos", "fechas", "preguntas")
SISTEMA_CORTO = ("Explicá esta norma oficial en palabras simples, en español rioplatense neutral. "
                 "Cada afirmación lleva una cita textual del documento. Si el documento no informa algo, "
                 "decilo. Agregá tres preguntas para comprobar si se entendió: fácil, media y difícil. "
                 "Respondé solo con JSON.")


def armar(fichas_path: Path = FICHAS) -> list[dict]:
    fichas = yaml.safe_load(fichas_path.read_text(encoding="utf-8"))["fichas"]
    ejemplos = []
    for f in fichas:
        if not f.get("revisada"):
            continue
        item = buscar_item(f["item"])
        if errores_de(f, item):  # citas que no están en el texto oficial: no sirve como ejemplo
            continue
        salida = {k: f[k] for k in CAMPOS_SALIDA if f.get(k) is not None}
        entrada = (f"Título oficial: {item.get('titulo', '')}\n"
                   f"Publicado: {item.get('fecha', '')}\n\n{item.get('texto') or ''}")
        ejemplos.append({
            "id": f["id"],
            "item": f["item"],
            "url_oficial": item.get("url"),
            "messages": [
                {"role": "system", "content": SISTEMA_CORTO},
                {"role": "user", "content": entrada},
                {"role": "assistant", "content": json.dumps(salida, ensure_ascii=False)},
            ],
        })
    return ejemplos


def main() -> int:
    ejemplos = armar()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    texto = "".join(json.dumps(e, ensure_ascii=False) + "\n" for e in ejemplos)
    if not SALIDA.exists() or SALIDA.read_text(encoding="utf-8") != texto:
        SALIDA.write_text(texto, encoding="utf-8")
    print(f"{len(ejemplos)} fichas revisadas como ejemplo → {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
