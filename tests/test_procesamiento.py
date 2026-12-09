from types import SimpleNamespace

from ingesta import almacen, clasificar, fichas, metricas
from ingesta.modelo import Item, Jurisdiccion


def _item(fuente, id_ext, **extra):
    return Item(fuente=fuente, id_externo=id_ext, tipo="norma_vigente", titulo="Decreto 1/2026",
                fecha="2026-12-07", url="https://ejemplo.gob.ar", extra=extra)


def test_guardar_item_con_hash_y_sin_duplicar():
    it = _item("prueba", "1")
    r = almacen.guardar_item(it, b"<html>original</html>")
    import hashlib
    assert r["original"]["sha256"] == hashlib.sha256(b"<html>original</html>").hexdigest()
    assert almacen.existe_id("prueba", "1")
    assert almacen.guardar_item(it, b"otra cosa") == {}  # no pisa


def test_duplicados_entre_fuentes():
    a = almacen.guardar_item(_item("bo_test", "10", clave_norma="decreto-9-2026"))
    almacen.actualizar(a, estado="clasificado")
    almacen.guardar_item(_item("infoleg_test", "99", clave_norma="decreto-9-2026"))
    nuevos = clasificar.marcar_duplicados()
    assert all(n["fuente"] != "infoleg_test" for n in nuevos)
    dup = almacen.buscar("infoleg_test--99")
    assert dup["estado"] == "duplicado" and dup["duplicado_de"] == "bo_test--10"


def test_jurisdiccion_clave():
    assert Jurisdiccion("provincial", "Mendoza").clave() == "provincial/mendoza"
    assert Jurisdiccion("municipal", "Buenos Aires", "General Pueyrredón").clave() == \
        "municipal/buenos-aires/general-pueyrredon"


def test_solicitud_de_clasificacion_tiene_esquema_y_categorias():
    r = almacen.guardar_item(_item("bo_sol", "5"))
    params = clasificar.solicitud(r)
    assert params["model"] == "claude-haiku-5-5"
    enum = params["output_config"]["format"]["schema"]["properties"]["categoria"]["enum"]
    assert "ceremonial" in enum and "ambiente" in enum


def test_metricas():
    assert metricas.palabras_valorativas("Una medida histórica y necesaria.") == ["historica", "necesaria"]
    doc = "ARTÍCULO 1°.- Elévase el mínimo no imponible a PESOS UN MILLÓN."
    assert metricas.cita_verificada("elevase el minimo  no imponible", doc)
    assert not metricas.cita_verificada("bájase el mínimo no imponible", doc)
    cob = metricas.cobertura_citas([
        {"texto": "## Resumen\n", "citas": []},
        {"texto": "El decreto eleva el mínimo.", "citas": [{"texto_citado": "x"}]},
        {"texto": " Esto es una frase sin cita.", "citas": []},
        {"texto": "\n## Puntos para la revisión experta\n¿Qué efecto tendrá?", "citas": []},
    ])
    assert cob["frases_con_cita"] == 1 and cob["frases_sin_cita"] == ["Esto es una frase sin cita."]


def test_manejo_de_ficha_y_preguntas():
    r = almacen.guardar_item(_item("bo_ficha", "7"))
    doc = "ARTÍCULO 1°.- Elévase el mínimo no imponible a PESOS UN MILLÓN ($1.000.000)."
    fichas.DIR.mkdir(parents=True, exist_ok=True)
    fichas.ruta(r["id"], "txt").write_text(doc)
    almacen.escribir(fichas.ruta(r["id"]), {"item_id": r["id"], "titulo": "Decreto 1/2026",
                                            "url_oficial": "https://ejemplo.gob.ar"})
    cita = SimpleNamespace(cited_text="Elévase el mínimo no imponible", start_char_index=14, end_char_index=44)
    msg_ficha = SimpleNamespace(model="claude-opus-5-5", content=[
        SimpleNamespace(type="text", text="## Resumen\n", citations=None),
        SimpleNamespace(type="text", text="El decreto eleva el mínimo no imponible.", citations=[cita]),
    ])
    fichas.manejar(r["id"], {"parte": "ficha", "prompt": "abc"}, msg_ficha)
    preguntas = {"preguntas": [
        {"pregunta": "¿A cuánto se eleva?", "opciones": ["$1.000.000", "$2", "$3", "$4"],
         "indice_correcta": 0, "cita_textual": "mínimo no imponible a PESOS UN MILLÓN", "dificultad": "facil"},
        {"pregunta": "Inventada", "opciones": ["a", "b", "c", "d"], "indice_correcta": 1,
         "cita_textual": "esto no está en el documento oficial", "dificultad": "media"},
    ]}
    import json
    msg_preg = SimpleNamespace(model="claude-opus-5-5",
                               content=[SimpleNamespace(type="text", text=json.dumps(preguntas))])
    fichas.manejar(r["id"], {"parte": "preguntas", "prompt": "def"}, msg_preg)
    f = fichas.leer_ficha(r["id"])
    assert f["estado"] == "borrador"
    assert len(f["preguntas"]) == 1 and len(f["preguntas_descartadas"]) == 1
    assert f["metricas"]["porcentaje_con_cita"] == 100.0
    md = fichas.ruta(r["id"], "md").read_text()
    assert "[^1]" in md and "«Elévase el mínimo no imponible»" in md
    assert almacen.buscar(r["id"])["estado"] == "ficha_borrador"


def test_categorias_siguen_comisiones_y_organismos():
    from ingesta import config
    cats = config.categorias()
    assert set(config.comisiones()["comisiones"].values()) <= set(cats)
    assert config.categoria_por_comision("Legislacion del Trabajo") == "trabajo_seguridad_social"
    assert config.categoria_por_organismo("ENTE NACIONAL REGULADOR DEL GAS") == "energia_mineria"
    assert config.categoria_por_organismo("SECRETARIA DE TRABAJO") == "trabajo_seguridad_social"
    assert config.categoria_por_organismo("PODER EJECUTIVO NACIONAL (P.E.N.)") is None
    assert config.categoria_por_comision("Salud Pública") == "salud_desarrollo_social"
    assert set(config.comisiones()["comisiones_tucuman"].values()) <= set(cats)
