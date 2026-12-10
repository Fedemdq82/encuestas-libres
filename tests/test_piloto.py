"""Las fichas del piloto citan el documento oficial tal cual y el JSON de la app está al día."""
import json

import yaml

from piloto import armar


def test_todas_las_citas_existen_en_el_documento_oficial():
    normas, errores = armar.armar()
    assert errores == []
    assert 5 <= len(normas) <= 10


def test_una_cita_inventada_se_rechaza(tmp_path):
    datos = yaml.safe_load(armar.FICHAS.read_text(encoding="utf-8"))
    datos["fichas"][0]["puntos"][0]["cita"] = "Texto que no está en el Boletín Oficial"
    falso = tmp_path / "fichas.yaml"
    falso.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")
    _, errores = armar.armar(falso)
    assert any("no aparece en el documento oficial" in e for e in errores)


def test_el_json_publicado_coincide_con_las_fichas():
    normas, _ = armar.armar()
    publicado = json.loads(armar.SALIDA.read_text(encoding="utf-8"))
    assert publicado["normas"] == normas, "Correr: python -m piloto"


def _item_falso():
    return {"id": "boletin_oficial--999", "tipo": "norma_vigente", "norma": "Decreto 999/2026",
            "titulo": "Decreto 999/2026", "clasificacion": {"categoria": "ambiente"},
            "texto": "Artículo 1°.- Créase el Parque Nacional Ejemplo en la provincia. "
                     "Artículo 2°.- El parque tendrá diez mil hectáreas. Artículo 3°.- Comuníquese."}


def _ficha_ia(**cambios):
    f = {"estado": "en_revision_humana", "titulo": "Nuevo Parque Nacional Ejemplo",
         "bloques": [
             {"texto": "El decreto crea un parque nacional.", "citas": [{"texto_citado": "Créase el Parque Nacional Ejemplo"}]},
             {"texto": "Tendrá diez mil hectáreas.", "citas": [{"texto_citado": "El parque tendrá diez mil hectáreas"}]},
             {"texto": "Es una gran noticia para todos.", "citas": []},
         ],
         "preguntas": [
             {"pregunta": "¿Qué crea?", "opciones": ["Un parque", "Un puerto", "Un tributo", "Nada"],
              "indice_correcta": 0, "cita_textual": "Créase el Parque Nacional Ejemplo", "dificultad": "facil"},
             {"pregunta": "¿Cuántas hectáreas?", "opciones": ["Mil", "Diez mil", "Cien", "Un millón"],
              "indice_correcta": 1, "cita_textual": "El parque tendrá diez mil hectáreas", "dificultad": "media"},
             {"pregunta": "¿Dónde?", "opciones": ["En la provincia", "En el mar", "Afuera", "No dice"],
              "indice_correcta": 0, "cita_textual": "Parque Nacional Ejemplo en la provincia", "dificultad": "dificil"},
         ]}
    f.update(cambios)
    return f


def test_ficha_automatica_entra_solo_con_citas_verificadas():
    from piloto import automaticas
    f = automaticas.convertir(_ficha_ia(), _item_falso(), {"ambiente": "Recursos naturales y ambiente"})
    assert f["origen"] == "automatica" and f["revisada"] is False
    assert f["tema"] == "Recursos naturales y ambiente"
    assert f["pregunta"] == "¿Estás de acuerdo con este decreto?"
    # La frase sin cita ("Es una gran noticia...") no se publica.
    assert [p["texto"] for p in f["puntos"]] == ["Tendrá diez mil hectáreas."]
    assert [q["nivel"] for q in f["preguntas"]] == ["Fácil", "Media", "Difícil"]


def test_ficha_automatica_incompleta_no_entra():
    from piloto import automaticas
    sin_dificil = _ficha_ia()
    sin_dificil["preguntas"] = sin_dificil["preguntas"][:2]
    assert automaticas.convertir(sin_dificil, _item_falso(), {}) is None
    inventada = _ficha_ia()
    for b in inventada["bloques"]:
        b["citas"] = [{"texto_citado": "Esto no está en el documento oficial"}]
    assert automaticas.convertir(inventada, _item_falso(), {}) is None
    assert automaticas.convertir(_ficha_ia(estado="redactando"), _item_falso(), {}) is None
