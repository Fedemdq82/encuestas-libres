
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
