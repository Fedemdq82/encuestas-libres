"""Pasar un título oficial a palabras de todos los días, sin IA.

    from aprendizaje.decodificar import simplificar
    simplificar("IMPUESTO A LAS GANANCIAS - LEY 20628 - MODIFICACION DEL ART. 20", "ley")
    -> {"simple": "Impuesto a las ganancias - Ley 20.628 (impuesto a las ganancias) - Cambio del artículo 20",
        "que_es": "Si se aprueba en las dos cámaras, es obligatoria para todos.",
        "leyes": [{"numero": "20628", "nombre": "impuesto a las ganancias"}]}

Usa config/glosario.yaml (a mano, con propuestas del motor) y
datos/aprendizaje/leyes.json (lo arma el motor repasando el histórico).
"""
from __future__ import annotations

import json
import re
from functools import lru_cache

from piloto.cotidiano import _plano

from .corpus import RAIZ
from .glosario import cargar as cargar_glosario

LEYES = RAIZ / "datos" / "aprendizaje" / "leyes.json"
ACENTOS = {"a": "[aá]", "e": "[eé]", "i": "[ií]", "o": "[oó]", "u": "[uúü]", "n": "[nñ]"}
CITA_LEY = re.compile(r"\b(ley(?:es)?\s+(?:n[°º.]?\s*)?)(\d{1,2})\.?(\d{3})\b", re.I)


def _flexible(clave: str) -> str:
    """Regex que encuentra la clave con o sin acentos."""
    return "".join(ACENTOS.get(c, re.escape(c)) for c in clave)


@lru_cache(maxsize=1)
def _datos():
    g = cargar_glosario()
    leyes = json.loads(LEYES.read_text(encoding="utf-8")) if LEYES.exists() else {}
    abrev = [(re.compile(r"(?<![\w.])" + _flexible(_plano(k)) + r"(?=\s|,|;|$)", re.I), v)
             for k, v in sorted(g.get("abreviaturas", {}).items(), key=lambda kv: -len(kv[0]))]
    palabras = [(re.compile(r"\b" + _flexible(_plano(k)) + r"\b", re.I), v) for k, v in g.get("palabras", {}).items()]
    siglas = {_plano(k): v for k, v in g.get("siglas", {}).items()}
    frases = [(_plano(f["empieza"]), f["simple"]) for f in g.get("frases", [])]
    tipos = {_plano(k): v for k, v in g.get("tipos", {}).items()}
    return abrev, palabras, siglas, frases, tipos, leyes


def _oracion(t: str) -> str:
    """Títulos ENTEROS EN MAYÚSCULA -> Como una oración."""
    if t.isupper():
        t = t.lower()
        t = t[:1].upper() + t[1:]
    return t


def simplificar(titulo: str, tipo: str | None = None) -> dict:
    abrev, palabras, siglas, frases, tipos, leyes = _datos()
    original = titulo or ""
    era_mayuscula = original.isupper()
    t = _oracion(re.sub(r"\s+", " ", original).strip())

    plano = _plano(t)
    for empieza, simple in frases:
        if plano.startswith(empieza):
            resto = t[len(empieza):].lstrip(" ,.:")
            union = ": " if simple.endswith(")") else " "
            t = f"{simple}{union}{resto}" if resto else simple
            break

    for rx, v in abrev:
        t = rx.sub(v, t)
    for rx, v in palabras:
        t = rx.sub(lambda m, v=v: v.capitalize() if m.group(0)[:1].isupper() else v, t)

    citadas = []

    def _ley(m):
        num = m.group(2) + m.group(3)
        dato = leyes.get(num)
        texto = f"{m.group(1)}{m.group(2)}.{m.group(3)}"
        if dato:
            if num not in [c["numero"] for c in citadas]:
                citadas.append({"numero": num, "nombre": dato["nombre"]})
            # Si el título ya dice el nombre (antes o justo después), no repetirlo.
            cerca = _plano(t)[: m.start()] + _plano(t)[m.end(): m.end() + 60]
            if _plano(dato["nombre"])[:12] not in cerca:
                return f"{texto} ({dato['nombre']})"
        return texto
    t = CITA_LEY.sub(_ley, t)

    vistas = set()

    def _sigla(m):
        s = m.group(0)
        clave = _plano(s)
        if clave in siglas and clave not in vistas and (era_mayuscula or s.isupper()):
            vistas.add(clave)
            return f"{s.upper()} ({siglas[clave]})"
        return s
    t = re.sub(r"\b[A-Za-zÑñ]{3,8}\b", _sigla, t)

    t = t[:1].upper() + t[1:]
    return {"simple": t, "que_es": tipos.get(_plano(tipo or "")), "leyes": citadas}
