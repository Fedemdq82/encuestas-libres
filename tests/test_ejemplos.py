"""Ejemplos de entrenamiento (piloto/ejemplos.py): solo fichas revisadas y con citas verificadas."""
import json

import yaml

from piloto import ejemplos


def test_solo_entran_las_revisadas(tmp_path, monkeypatch):
    item = {"id": "boletin_tucuman--1", "titulo": "LEY 1", "fecha": "2026-12-01", "url": "https://x/1",
            "texto": "Artículo 1: Créase el programa. Artículo 2: Comuníquese."}
    monkeypatch.setattr(ejemplos, "buscar_item", lambda i: item)
    def ficha(id_, revisada, cita="Créase el programa."):
        bloque = {"texto": "Crea un programa.", "cita": cita}
        return {"id": id_, "item": "boletin_tucuman--1", "titulo": "Programa", "revisada": revisada,
                "pregunta": "¿Estás de acuerdo?", "resumen": bloque, "puntos": [bloque],
                "a_quien": {"texto": "El documento no nombra grupos."}, "costo": {"texto": "No informa costo."},
                "preguntas": [{"nivel": n, "pregunta": "¿Qué crea?", "opciones": ["Un programa", "Nada"],
                               "correcta": 0, "cita": cita} for n in ("Fácil", "Media", "Difícil")]}
    fichas = {"fichas": [ficha("a", True), ficha("b", False), ficha("c", True, "Esto no está en el texto.")]}
    f = tmp_path / "fichas.yaml"
    f.write_text(yaml.safe_dump(fichas, allow_unicode=True), encoding="utf-8")
    ej = ejemplos.armar(f)
    assert [e["id"] for e in ej] == ["a"]
    m = ej[0]["messages"]
    assert [x["role"] for x in m] == ["system", "user", "assistant"]
    assert "Créase el programa" in m[1]["content"]
    assert json.loads(m[2]["content"])["resumen"]["texto"] == "Crea un programa."
