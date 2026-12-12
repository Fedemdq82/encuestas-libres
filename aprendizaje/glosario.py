"""Buscar en el histórico lo que todavía no está en el glosario.

- Abreviaturas ("cdad.", "pcia.", "dpto."): palabras cortas con punto que se
  repiten. Se adivina la palabra completa buscando la palabra frecuente que
  empieza igual y tiene esas letras en orden (cdad -> ciudad). Es una pista;
  la corrida con IA o una persona la confirma.
- Siglas (ANSES, PAMI...): palabras en mayúscula que se repiten.
- Comienzos de título frecuentes ("Solicitar al Poder Ejecutivo..."): los que
  todavía no tienen traducción simple.
"""
from __future__ import annotations

import re
from collections import Counter

import yaml

from piloto.cotidiano import _plano

from .corpus import RAIZ

GLOSARIO = RAIZ / "config" / "glosario.yaml"
# Palabra corta con punto y algo más después (al final de una oración no cuenta).
ABREV = re.compile(r"(?<![a-zñ.])([a-zñ]{1,5}\.)(?=,|\s+[a-z0-9ñ\"(])")
SIGLA = re.compile(r"\b([A-ZÑ]{3,8})\b")
PALABRAS_COMUNES = {"del", "por", "los", "las", "que", "para", "sobre", "con", "ley", "una", "uno", "sus"}
PROYECTOS = {"diputados", "senado", "legislatura_tucuman", "agenda"}
COMUNES_CON_PUNTO = {"etc.", "ley.", "art.", "inc.", "sr.", "sra.", "dr.", "dra.", "ano.", "dia.", "mes."}


def cargar() -> dict:
    return yaml.safe_load(GLOSARIO.read_text(encoding="utf-8"))


def _subsecuencia(corta: str, larga: str) -> bool:
    it = iter(larga)
    return all(c in it for c in corta)


def _expansion(abrev: str, vocab: Counter) -> str | None:
    base = abrev.rstrip(".")
    # Primero las que empiezan igual ("modif." -> modificación); si no hay,
    # las que tienen las letras en orden ("cdad." -> ciudad).
    for prueba in (lambda w: w.startswith(base), lambda w: w[0] == base[0] and _subsecuencia(base, w)):
        mejores = [(n, w) for w, n in vocab.items() if len(w) > len(base) + 1 and prueba(w)]
        if mejores:
            return max(mejores)[1]
    return None


def proponer(titulos: list[dict], glosario: dict, minimo: int = 15) -> dict:
    conocidas = {_plano(k) for k in glosario.get("abreviaturas", {})}
    siglas_conocidas = {_plano(k) for k in glosario.get("siglas", {})}
    frases = [_plano(f["empieza"]) for f in glosario.get("frases", [])]

    abrevs: Counter = Counter()
    vocab: Counter = Counter()
    siglas: Counter = Counter()
    comienzos: Counter = Counter()
    sin_punto: Counter = Counter()
    ejemplos: dict[str, str] = {}
    for t in titulos:
        plano = t.get("_plano") or _plano(t["titulo"])
        palabras_t = re.findall(r"[a-zñ]+", plano)
        vocab.update(w for w in palabras_t if len(w) >= 4)
        sin_punto.update(re.findall(r"\b([a-zñ]{1,5})\b(?!\.)", plano))
        for a in set(ABREV.findall(plano)):
            if a not in conocidas and a not in COMUNES_CON_PUNTO and len(a) >= 3:
                abrevs[a] += 1
                ejemplos.setdefault(a, t["titulo"][:140])
        # Siglas: solo en títulos que no están enteros en mayúscula.
        letras = [c for c in t["titulo"] if c.isalpha()]
        if letras and sum(c.isupper() for c in letras) / len(letras) < 0.3:
            for s in set(SIGLA.findall(t["titulo"])):
                if _plano(s) not in siglas_conocidas:
                    siglas[s] += 1
                    ejemplos.setdefault(s, t["titulo"][:140])
        palabras = re.findall(r"[a-zñ.]+", plano)[:4]
        if len(palabras) >= 3 and t["fuente"] in PROYECTOS:
            inicio = " ".join(palabras[:3])
            if not any(plano.startswith(f) for f in frases):
                comienzos[inicio] += 1
                ejemplos.setdefault(inicio, t["titulo"][:140])
    # Si la "abreviatura" también aparece mucho sin punto, es una palabra común
    # que terminó una frase ("aires.", "salta.").
    siglas = Counter({x: n for x, n in siglas.items() if x.lower() not in PALABRAS_COMUNES and not re.fullmatch(r"[IVXLC]+", x)})
    abrevs = Counter({a: n for a, n in abrevs.items() if sin_punto[a.rstrip(".")] < n})
    return {
        "abreviaturas": [{"abreviatura": a, "veces": n, "quizas": _expansion(a, vocab), "ejemplo": ejemplos[a]}
                         for a, n in abrevs.most_common(30) if n >= minimo],
        "siglas": [{"sigla": s, "veces": n, "ejemplo": ejemplos[s]} for s, n in siglas.most_common(30) if n >= minimo],
        "comienzos": [{"comienzo": c, "veces": n, "ejemplo": ejemplos[c]} for c, n in comienzos.most_common(30) if n >= minimo * 4],
    }
