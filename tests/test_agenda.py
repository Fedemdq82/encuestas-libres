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


def test_diputados_diarios_completan_el_historico(tmp_path, monkeypatch):
    def item(pid, exp, tipo="LEY", camara="Diputados", titulo="MODIFICACION DE LA LEY 24449, DE TRANSITO"):
        return {"id_externo": pid, "fecha": "2026-12-02", "titulo": titulo,
                "url": f"https://www.hcdn.gob.ar/proyectos/buscador/?proyecto=pap-{pid}",
                "extra": {"fuente_api": "buscador", "tipo_proyecto": tipo, "camara_origen": camara,
                          "expediente": exp, "autor": "SCAGLIA, GISELA",
                          "comisiones": ["PRESUPUESTO Y HACIENDA", "JUSTICIA"]}}
    d = tmp_path / "2026-12"
    d.mkdir()
    for i, it in enumerate([item("1", "6526-D-2026"), item("2", "6527-D-2026", tipo="RESOLUCION"),
                            item("3", "6528-D-2026"), item("4", "10-S-2026", camara="Senado")]):
        (d / f"{i}.json").write_text(json.dumps(it), encoding="utf-8")
    monkeypatch.setattr(agenda, "ITEMS_HCDN", tmp_path)
    r = agenda.cargar_reglas()
    ps = agenda.proyectos_nacion_diarios(r, {"3"})  # el 3 ya está en el histórico
    assert [p["expediente"] for p in ps] == ["6526-D-2026"]
    p = ps[0]
    assert p["id"] == "hcdn-6526-d-2026" and p["impacto_fiscal"] and p["autor"] == "Scaglia, Gisela"
    assert p["url"].endswith("pap-1") and p["estado"] == "En comisión"
