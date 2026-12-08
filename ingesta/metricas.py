"""Métricas de sesgo que se calculan sin IA y se publican con cada ficha.

Son controles simples y verificables por cualquiera: cuántas frases tienen cita,
cuántas palabras valorativas aparecen y si las citas de las preguntas existen
de verdad en el documento oficial.
"""
from __future__ import annotations

import re
import unicodedata

# Lista pública y ampliable. Incluye términos que empujan hacia cualquier lado.
PALABRAS_VALORATIVAS = [
    "historico", "historica", "polemico", "polemica", "controvertido", "controvertida",
    "necesario", "necesaria", "urgente", "regresivo", "regresiva", "progresista",
    "ambicioso", "ambiciosa", "escandaloso", "escandalosa", "brutal", "drastico",
    "drastica", "draconiano", "salvaje", "ajuste", "motosierra", "casta", "relato",
    "populista", "demagogico", "demagogica", "injusto", "injusta", "justo", "justa",
    "acertado", "acertada", "desacertado", "lamentable", "positivo", "positiva",
    "negativo", "negativa", "beneficioso", "beneficiosa", "perjudicial", "grave",
    "excelente", "pesimo", "pesima", "clave", "fundamental", "crucial", "audaz",
    "insolito", "insolita", "vergonzoso", "vergonzosa", "privilegio", "privilegios",
]
SECCIONES_SIN_CITA = ("puntos para la revision experta",)


def normalizar(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "")
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", t).strip()


def palabras_valorativas(texto: str) -> list[str]:
    palabras = re.findall(r"[a-z]+", normalizar(texto))
    lista = set(PALABRAS_VALORATIVAS)
    return sorted({p for p in palabras if p in lista})


def cita_verificada(cita: str, documento: str, minimo: int = 15) -> bool:
    """La cita aparece literal en el documento (ignorando espacios y tildes)."""
    c = normalizar(cita)
    return len(c) >= minimo and c in normalizar(documento)


def frases(texto: str) -> list[str]:
    partes = re.split(r"(?<=[.!?])\s+|\n+", texto)
    return [p.strip(" -*•\t") for p in partes if len(p.strip(" -*•\t")) > 3 and not p.strip().startswith("#")]


def cobertura_citas(bloques: list[dict]) -> dict:
    """bloques: [{"texto": str, "citas": [...]}] en orden, como los devuelve la API.
    Cuenta frases con y sin cita fuera de las secciones exentas."""
    seccion, con, sin = "", 0, []
    for b in bloques:
        for linea in b["texto"].splitlines():
            if linea.startswith("## "):
                seccion = normalizar(linea[3:])
        if any(seccion.startswith(s) for s in SECCIONES_SIN_CITA):
            continue
        fs = frases(b["texto"])
        if b["citas"]:
            con += len(fs)
        else:
            sin.extend(fs)
    total = con + len(sin)
    return {
        "frases": total,
        "frases_con_cita": con,
        "porcentaje_con_cita": round(100 * con / total, 1) if total else 0.0,
        "frases_sin_cita": sin,
    }
