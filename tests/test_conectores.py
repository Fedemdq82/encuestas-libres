
from conftest import FIXTURES
from ingesta.conectores import boletin_oficial as bo
from ingesta.conectores import ckan, hcdn, senado
from ingesta.conectores.infoleg import clave_norma


def test_bo_listado_parsea_avisos_y_rubros():
    avisos = bo.parsear_listado((FIXTURES / "bo_listado.html").read_text())
    assert [a["id"] for a in avisos] == ["330001", "330002"]  # sin duplicar el ?anexos=1
    assert avisos[0]["rubro"] == "Decretos"
    assert avisos[0]["organismo"] == "MINISTERIO DE ECONOMÍA"
    assert avisos[0]["norma"] == "Decreto 850/2026"
    assert avisos[1]["rubro"] == "Resoluciones"


def test_bo_detalle_y_deteccion_de_dnu_y_consulta():
    texto = bo.parsear_detalle((FIXTURES / "bo_detalle.html").read_text())
    assert "mínimo no imponible" in texto
    assert bo.RE_DNU.search(texto)
    avisos = bo.parsear_listado((FIXTURES / "bo_listado.html").read_text())
    assert bo.clasificar_tipo(avisos[0], texto) == "norma_vigente"
    assert bo.clasificar_tipo(avisos[1], None) == "consulta_publica"
    assert bo._clave("Decreto 850/2026") == "decreto-850-2026"


def test_clave_norma_coincide_entre_fuentes():
    assert clave_norma("Decreto", "850", "2026-12-07") == bo._clave("Decreto 850/2026")


def test_hcdn_filas(tmp_path):
    filas = list(ckan.filas_csv(FIXTURES / "hcdn.csv"))
    items = [hcdn.fila_a_item(f) for f in filas]
    assert items[0].fecha == "2026-12-01"
    assert items[0].extra["expediente"] == "7001-D-2026"
    assert "proyecto.jsp?exp=7001-D-2026" in items[0].url
    assert items[2].organismo == "Honorable Senado de la Nación"


def test_expedientes_se_normalizan():
    assert hcdn.normalizar_expediente("1361/S/26") == "1361-S-2026"
    assert hcdn.normalizar_expediente("0045-D-2026") == "45-D-2026"
    assert hcdn.normalizar_expediente("NA") is None


def test_senado_tabla():
    filas = senado.parsear_tabla((FIXTURES / "senado_tabla.html").read_text())
    assert len(filas) == 2
    item = senado.fila_a_item(filas[0])
    assert item.id_externo == "1361-S-2026"
    assert item.fecha == "2026-08-12"
    assert item.extra["autor"] == "GARCÍA"
    assert item.url.startswith("https://www.senado.gob.ar/parlamentario/comisiones/verExp/")
    assert item.jurisdiccion.clave() == "nacional"


def test_senado_formulario():
    from datetime import date
    datos = senado.armar_formulario((FIXTURES / "senado_form.html").read_text(),
                                    date(2026, 12, 1), date(2026, 12, 8))
    assert datos["busqueda_proyectos[_token]"] == "tok123"
    assert datos["busqueda_proyectos[fechaDesdeMesa][day]"] == "1"
    assert datos["busqueda_proyectos[fechaHastaMesa][day]"] == "08"
    assert datos["busqueda_proyectos[fechaHastaMesa][year]"] == "2026"
    assert "busqueda_proyectos[ley]" not in datos


def test_bloqueo_geografico_se_reconoce():
    import pytest
    import requests

    from ingesta import http
    r = requests.Response()
    r.status_code = 403
    r._content = "Acceso no disponible desde tu ubicación. Este sitio solo admite conexiones desde la República Argentina.".encode()
    r.url = "https://datos.hcdn.gob.ar/x"
    with pytest.raises(http.SoloDesdeArgentina):
        http._verificar(r)


def test_boletin_tucuman_avisos_y_normas():
    import json
    from ingesta.conectores import boletin_tucuman as bt
    datos = json.loads((FIXTURES / "tucuman_boletin.json").read_text(encoding="utf-8"))
    lista = list(bt.avisos(datos))
    assert len(lista) == 5 and lista[0][0] == "LEYES"
    ley = bt.norma_de_titulo(lista[0][1]["titulo"], "2026-12-04")
    assert ley == {"norma": "Ley 10029", "organismo": None, "clave_norma": "tucuman/ley-10029-2026"}
    dec = bt.norma_de_titulo("DECRETO N° 2898/3 (SH) del 18/11/2026", "2026-12-04")
    assert dec["norma"] == "Decreto 2898/3" and dec["organismo"] == "SH"
    assert dec["clave_norma"] == "tucuman/decreto-2898-2026"
    res = bt.norma_de_titulo("RESOLUCIONES N° 525 (SI.PRO.SA.) del 20/11/2026", "2026-12-04")
    assert res["norma"] == "Resolución 525" and res["organismo"] == "SI.PRO.SA."
    assert bt.norma_de_titulo("ACORDADA Nº 1189 CSJ", "2026-12-04")["clave_norma"] == "tucuman/acordada-1189-2026"
    assert bt.norma_de_titulo("ESTADOS CONTABLES OCTUBRE 2026", "2026-12-04") == {}


def test_legislatura_tucuman_documentos():
    from ingesta.conectores import legislatura_tucuman as lt
    doc = {"id": 3579, "rutaBase": "/pdfs", "tipo": "nomina",
           "ruta": "/home/apps/FILES-CargaNoticias/pdfs/sesiones/nominas/NÃ³mina 25-11-26  (1)-1795718802489.pdf",
           "url": "/sesiones/nominas/NÃ³mina 25-11-26  (1)-1795718802489.pdf"}
    assert lt.reparar("NÃ³mina") == "Nómina"
    assert lt.reparar("Nómina") == "Nómina"
    assert lt.url_pdf(doc) == ("https://legislaturadetucuman.gob.ar/pdfs/sesiones/nominas/"
                               "N%C3%83%C2%B3mina%2025-11-26%20%20(1)-1795718802489.pdf")
    del doc["ruta"]
    assert lt.url_pdf(doc).endswith("/pdfs/sesiones/nominas/N%C3%83%C2%B3mina%2025-11-26%20%20(1)-1795718802489.pdf")
    datos = {"data": {"data": [{"idsesion": 2252, "fechainicio": "2026-11-25"}]}}
    assert lt.sesiones(datos)[0]["idsesion"] == 2252
    assert lt.texto_html("<p><strong>ASUNTOS SANCIONADOS</strong></p><p>1.- Dict&aacute;menes</p>") \
        == "ASUNTOS SANCIONADOS\n1.- Dictámenes"
