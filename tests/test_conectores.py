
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


def test_boletin_tucuman_avisos_municipales_y_comunales():
    from ingesta.conectores import boletin_tucuman as bt
    t = bt.emisor_local("MUNICIPALIDAD DE LAS TALITAS. Decreto N° 508")
    assert t == {"nivel": "municipal", "municipio": "Las Talitas", "organismo": "Municipalidad de Las Talitas"}
    assert bt.emisor_local("Municipalidad De Las Talitas")["municipio"] == "Las Talitas"
    assert bt.emisor_local("MUNICIPALIDAD DE TAFI VIEJO - LICITACION PUBLICA N° 3")["municipio"] == "Tafí Viejo"
    assert bt.emisor_local("H. CONCEJO DELIBERANTE DE YERBA BUENA, ORDENANZA 2010")["organismo"] == \
        "Concejo Deliberante de Yerba Buena"
    c = bt.emisor_local("COMUNA RURAL DE RANCHILLOS Y SAN MIGUEL. Resolución 4")
    assert c["nivel"] == "comunal" and c["municipio"] == "Comuna Rural Ranchillos y San Miguel"
    # Lo que no emite un gobierno local se descarta.
    assert bt.emisor_local("EDICTO. JUZGADO CIVIL. Autos: Pérez c/ Municipalidad de Las Talitas s/ daños") is None
    assert bt.emisor_local("MUNICIPALIDAD DE GENERAL PUEYRREDON") is None
    # Número de la norma con clave propia del municipio.
    n = bt.norma_local(t, "2026-12-04", "MUNICIPALIDAD DE LAS TALITAS", "DECRETO N° 508 del 01/10/2026. Promúlgase la Ordenanza 292")
    assert n["norma"] == "Decreto 508"
    assert n["clave_norma"] == "tucuman/las-talitas/decreto-508-2026"


def test_boletin_tucuman_lee_las_dos_secciones(monkeypatch, tmp_path):
    """Sección de normas: todo. Avisos generales: solo lo municipal o comunal."""
    from ingesta.conectores import boletin_tucuman as bt

    def aviso(i, titulo, sumario=""):
        return {"detalleBoletinId": i, "titulo": titulo, "sumario": sumario, "url": f"/Aviso/Detalle/{i}/1",
                "fecha": "2026-12-04T08:30:47", "numeroAviso": i, "numeroBoletin": 31337}

    respuestas = {
        2: {"boletinDelDia": {"titulo": "N"}, "tiposAviso": [{"tipoAviso": "LEYES", "avisos": [
            aviso(1, "LEY N° 10040 del 03/12/2026", "Dónase a la Municipalidad de Las Talitas el inmueble")]}]},
        1: {"boletinDelDia": {"titulo": "N"}, "tiposAviso": [{"tipoAviso": "GENERALES", "avisos": [
            aviso(2, "MUNICIPALIDAD DE LAS TALITAS", "DECRETO N° 600 del 01/12/2026. Promúlgase la Ordenanza N° 1500"),
            aviso(3, "EDICTO", "Juzgado Civil N° 2 cita a herederos"),
            aviso(4, "COMUNA RURAL DE EL MOLLAR", "Resolución N° 15"),
        ]}]},
    }

    class Resp:
        def __init__(self, url):
            self.url = url
            self.text, self.content = "<html><body><main>x</main></body></html>", b"x"

        def json(self):
            return respuestas[int(self.url.rsplit("/", 1)[1])]

    monkeypatch.setattr(bt.http, "sesion", lambda: None)
    monkeypatch.setattr(bt.http, "get", lambda s, url: Resp(url))
    con = bt.BoletinTucuman()
    monkeypatch.setattr(con, "ya_guardado", lambda i: False)
    from datetime import date
    items = {d.item.id_externo: d.item for d in con.descargar(date(2026, 12, 4), date(2026, 12, 4))}
    assert set(items) == {"1", "2", "4"}
    assert items["1"].jurisdiccion.clave() == "provincial/tucuman"
    assert items["2"].jurisdiccion.clave() == "municipal/tucuman/las-talitas"
    assert items["2"].norma == "Decreto 600"
    assert items["2"].extra["seccion"] == "avisos_generales"
    assert items["4"].jurisdiccion.clave() == "comunal/tucuman/comuna-rural-el-mollar"


def test_hcdn_informa_hasta_que_fecha_llega(monkeypatch):
    from datetime import date
    monkeypatch.setattr(ckan, "recursos", lambda *a: [{"format": "CSV", "url": "u"}])
    monkeypatch.setattr(ckan, "elegir_recurso", lambda r, formatos: r[0])
    monkeypatch.setattr(ckan, "descargar_a_disco", lambda s, u: FIXTURES / "hcdn.csv")
    c = hcdn.Hcdn()
    fechas = [x.item.fecha for x in c._desde_ckan(None, date(2030, 1, 1), date(2030, 1, 31))]
    assert fechas == []  # nada en la ventana
    todas = [it.fecha for it in (hcdn.fila_a_item(f) for f in ckan.filas_csv(FIXTURES / "hcdn.csv")) if it]
    assert c.ultima_fecha_fuente == max(todas)


class _Resp:
    def __init__(self, datos):
        self._d = datos

    def json(self):
        return self._d


def test_hcdn_buscador_nuevo(monkeypatch):
    """Respuestas reales de la API del buscador (relevadas el 11/12/2026, recortadas)."""
    import json as _json
    from datetime import date
    fx = _json.loads((FIXTURES / "hcdn_buscador.json").read_text(encoding="utf-8"))
    pedidos = []

    def get(s, url, params=None, **kw):
        pedidos.append(params)
        return _Resp(fx[f"pagina{params['pagina']}"])
    monkeypatch.setattr(hcdn.http, "get", get)
    c = hcdn.Hcdn()
    items = [x.item for x in c.descargar(date(2026, 11, 20), date(2026, 12, 10))]
    assert len(items) == 3 and len(pedidos) == 3
    assert pedidos[0]["fecha_desde"] == "2026-11-20" and pedidos[0]["fecha_hasta"] == "2026-12-10"
    ley = [i for i in items if i.extra["expediente"] == "6526-D-2026"][0]
    assert ley.id_externo == "296290" and ley.fecha == "2026-12-02"
    assert ley.url == "https://www.hcdn.gob.ar/proyectos/buscador/?proyecto=pap-296290"
    assert ley.norma == "Proyecto de ley 6526-D-2026"
    assert ley.extra["autor_bloque"] == "PROVINCIAS UNIDAS" and ley.extra["autor_distrito"] == "SANTA FE"
    assert "PRESUPUESTO Y HACIENDA" in ley.extra["comisiones"]
    pe = [i for i in items if i.extra["expediente"] == "368-PE-2026"][0]
    assert pe.organismo == "Honorable Senado de la Nación"
    assert c.ultima_fecha_fuente == "2026-12-03"


def test_hcdn_si_falla_el_buscador_usa_el_portal(monkeypatch):
    from datetime import date

    def get(*a, **k):
        raise ValueError("cambió el formato")
    monkeypatch.setattr(hcdn.http, "get", get)
    monkeypatch.setattr(ckan, "recursos", lambda *a: [{"format": "CSV", "url": "u"}])
    monkeypatch.setattr(ckan, "elegir_recurso", lambda r, formatos: r[0])
    monkeypatch.setattr(ckan, "descargar_a_disco", lambda s, u: FIXTURES / "hcdn.csv")
    items = list(hcdn.Hcdn().descargar(date(2000, 1, 1), date(2030, 1, 1)))
    assert items and all(x.item.extra.get("recurso_ckan") == "u" for x in items)


def test_hcdn_rango_largo_por_tramos_y_tope_de_paginas(monkeypatch):
    """El buscador corta en 50 páginas (la 51 da 422): se consulta por tramos."""
    import json as _json
    from datetime import date
    import requests
    fx = _json.loads((FIXTURES / "hcdn_buscador.json").read_text(encoding="utf-8"))
    pedidos = []

    def get(s, url, params=None, **kw):
        pedidos.append(params)
        if params["pagina"] == 2 and params["fecha_desde"] == "2026-10-06":
            r = requests.Response()
            r.status_code = 422
            raise requests.HTTPError("422", response=r)
        return _Resp(fx[f"pagina{params['pagina']}"])
    monkeypatch.setattr(hcdn.http, "get", get)
    assert hcdn.tramos(date(2026, 10, 6), date(2026, 12, 11), 30) == [
        (date(2026, 10, 6), date(2026, 11, 4)), (date(2026, 11, 5), date(2026, 12, 4)),
        (date(2026, 12, 5), date(2026, 12, 11))]
    list(hcdn.Hcdn().descargar(date(2026, 10, 6), date(2026, 12, 11)))
    rangos = {(p["fecha_desde"], p["fecha_hasta"]) for p in pedidos}
    assert rangos == {("2026-10-06", "2026-11-04"), ("2026-11-05", "2026-12-04"),
                      ("2026-12-05", "2026-12-11")}


def test_cargar_historico_no_atrasa_el_cursor():
    from datetime import date
    from ingesta.__main__ import cursor_nuevo
    previo = {"hasta": "2026-12-11", "ultimo_con_datos": "2026-12-11"}
    e = cursor_nuevo(previo, date(2026, 1, 31), date(2026, 1, 31), True)
    assert e["hasta"] == "2026-12-11" and e["ultimo_con_datos"] == "2026-12-11"
    e = cursor_nuevo({}, date(2026, 12, 12), date(2026, 12, 12), False)
    assert e["hasta"] == "2026-12-12" and e["ultimo_con_datos"] is None


PORTADA_BIBLIOTECA = """<html><body><main><h1>Biblioteca de Boletines</h1><ul>
<li><a class="link-formal" href="/Boletines/SearchBoletin?Clase=1&amp;BoletinFilter.Fecha=&amp;BoletinFilter.Numero=31339">&#9656;  Boletín del 10/12/2026 - N° 31,339</a></li>
<li><a class="link-formal" href="/Boletines/SearchBoletin?Clase=1&amp;BoletinFilter.Fecha=&amp;BoletinFilter.Numero=31338">&#9656;  Boletín del 09/12/2026 - N° 31,338</a></li>
</ul></main></body></html>"""


def _edicion_html(numero, dia, avisos):
    filas = "".join(f'<h5>{r}</h5><ul>' + "".join(
        f'<li><a class="link-formal" href="/Aviso/Detalle/{i}/2?Q=abc">&#9656;   {t} -  -  -</a></li>' for i, t in lista) + "</ul>"
        for r, lista in avisos)
    return (f'<html><body><main><h1>Biblioteca de Boletines</h1><p>Resultados</p>'
            f'<p>Boletín número {numero:,} del {dia}</p>'.replace(",", ".", 1) +
            f'<a href="/Boletines/SearchBoletin?Clase=2&amp;BoletinFilter.Fecha=&amp;BoletinFilter.Numero={numero}">Ver avisos oficiales</a>'
            f'<a href="/downloads/boletines/Signed/1">Ver boletín en PDF</a>{filas}</main></body></html>')


def test_boletin_tucuman_historico_por_ediciones(monkeypatch):
    from datetime import date
    from ingesta.conectores import boletin_tucuman as bt
    ediciones = {
        31339: _edicion_html(31339, "jueves, 10 de diciembre de 2026", [("LEYES", [(646542, "LEY N° 10035 del 09/12/2026")])]),
        31338: _edicion_html(31338, "miércoles, 9 de diciembre de 2026", [
            ("DECRETOS", [(646528, "DECRETO N° 2933/3 (SH) del 18/11/2026")]),
            ("RESOLUCIONES", [(646512, "RESOLUCIONES N° 764 (FE) del 03/12/2026"), (646521, "RESOLUCIONES N° 535 (DPJ) del 09/12/2026")])]),
        31337: _edicion_html(31337, "viernes, 4 de diciembre de 2026", [("LEYES", [(646500, "LEY N° 10030")])]),
    }
    pedidos = []

    class R:
        def __init__(self, t):
            self.text, self.content = t, t.encode()

    def get(s, url, params=None, **kw):
        pedidos.append((url, (params or {}).get("BoletinFilter.Numero")))
        if "SearchBoletin" in url:
            n = (params or {}).get("BoletinFilter.Numero")
            return R(PORTADA_BIBLIOTECA if n is None else ediciones.get(n, "<html><body>No hay</body></html>"))
        return R("<html><body><main>Texto del aviso " + url + "</main></body></html>")
    monkeypatch.setattr(bt.http, "get", get)
    monkeypatch.setattr(bt.BoletinTucuman, "ya_guardado", lambda self, i: False)
    ed = bt.parsear_edicion(ediciones[31338])
    assert ed["numero"] == 31338 and ed["fecha"] == "2026-12-09"
    assert [(a["rubro"], a["id"]) for a in ed["avisos"]] == [("DECRETOS", "646528"), ("RESOLUCIONES", "646512"),
                                                            ("RESOLUCIONES", "646521")]
    assert ed["avisos"][0]["titulo"] == "DECRETO N° 2933/3 (SH) del 18/11/2026"
    assert bt.parsear_edicion(PORTADA_BIBLIOTECA)["ultima"] == (31339, date(2026, 12, 10))
    c = bt.BoletinTucuman()
    c.historico = True
    items = [d.item for d in c.descargar(date(2026, 12, 5), date(2026, 12, 9))]
    assert [i.id_externo for i in items] == ["646528", "646512", "646521"]  # solo el 9/12: el 10 y el 4 quedan fuera
    assert items[0].fecha == "2026-12-09" and items[0].norma == "Decreto 2933/3" and items[0].extra["rubro"] == "DECRETOS"
    assert items[0].url == "https://boletin.tucuman.gob.ar/Aviso/Detalle/646528/2"
    assert "Texto del aviso" in items[0].texto
    assert bt.dias_habiles(date(2026, 12, 4), date(2026, 12, 10)) == 4
