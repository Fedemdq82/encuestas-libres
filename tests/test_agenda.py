"""La agenda ciudadana (provisoria) sale del histórico oficial y el JSON de la app está al día."""
import json
import re

from piloto import agenda


def test_el_json_publicado_coincide_con_el_historico():
    datos = agenda.armar()
    publicado = json.loads(agenda.SALIDA.read_text(encoding="utf-8"))
    assert publicado == datos, "Correr: python -m piloto.agenda"


def test_proyectos_validos_y_sin_ceremoniales():
    datos = agenda.armar()
    reglas = agenda.cargar_reglas()
    ids = [p["id"] for p in datos["proyectos"]]
    assert len(ids) == len(set(ids))
    assert {p["jurisdiccion"] for p in datos["proyectos"]} == {"Nación", "Tucumán"}
    for p in datos["proyectos"]:
        assert re.fullmatch(r"[a-z0-9.-]{3,40}", p["id"]), p["id"]  # lo exige el servidor (Codigo.gs)
        assert not reglas.es_ceremonial(p["titulo"]), p["titulo"]
        assert p["tema"] in datos["temas"]
        assert p["ingreso"] >= datos["desde"]
        assert "&deg;" not in p["titulo"]


def test_a_quien_afecta_por_palabras_del_titulo():
    reglas = agenda.cargar_reglas()
    assert "Jubilados y personas mayores" in reglas.grupos("MOVILIDAD JUBILATORIA. Haberes de jubilación")
    assert "Niñas, niños y adolescentes" in reglas.grupos("Protección de niñas, niños y adolescentes")
    assert reglas.es_ceremonial("Declárase Capital Nacional del Limón a la ciudad de Famaillá")


def test_tema_por_titulo_para_el_senado():
    reglas = agenda.cargar_reglas()
    assert reglas.tema_por_titulo("Modifica la Ley 24.241 sobre movilidad jubilatoria") == "trabajo_seguridad_social"
    assert reglas.tema_por_titulo("Régimen de protección de glaciares") == "ambiente"
    assert reglas.tema_por_titulo("Algo sin palabras conocidas") == "sin_tema"
