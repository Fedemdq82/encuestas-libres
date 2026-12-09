"""Auditoría de compras: lector del portal de Tucumán y comparación en tres vistas."""
import gzip
import hashlib
import json

import pytest

from compras import comparar, portal_tucuman

ORIGINALES = portal_tucuman.CARPETA / "originales"


def _html(id_):
    return gzip.decompress((ORIGINALES / f"{id_}.html.gz").read_bytes())


def test_huellas_de_los_originales():
    # Las mismas que se calcularon al descargar las páginas del portal.
    assert hashlib.sha256(_html(5747)).hexdigest() == "fa380bce4bf5aa83ba00bf19100f1d37bc812efabb233f6cee4e3892bef82ece"
    assert hashlib.sha256(_html(6720)).hexdigest() == "f0c50744ad5f89511ae112e225843e1c47baf98d52020fda5b404dcf5cc1c937"


def test_lee_cabecera_y_renglones():
    c = portal_tucuman.parsear_detalle(_html(6720), 6720)
    assert c["organismo"] == "SECRETARIA MEDIO AMBIENTE - DIR. REC. HIDRICOS"
    assert c["procedimiento"] == "LICITACION PUBLICA Nº 02/2023"
    assert c["expediente"] == "1020/332-T-2023"
    assert c["fecha_adjudicacion"] == "2023-11-08"
    assert len(c["renglones"]) == 30
    r4 = c["renglones"][3]
    assert r4["descripcion"] == "UNIDADES, CARPETA TAPA TRNSPARENTE A4 (120 unidad(es))"
    assert r4["adjudicatarios"] == [{"proveedor": "STAMP S.R.L.", "cantidad": 120.0, "monto": 46000.0,
                                     "texto_cantidad": "120", "texto_monto": "$ 46.000,00"}]
    assert r4["adjudicado"]


def test_renglon_desierto_no_cuenta_como_adjudicado():
    html = ("<p>ORG</p><p>LICITACION X</p><table><tr><td>Renglon Nº 1</td><td><b>ALGO (2 unidad(es))</b></td></tr>"
            "<tr><td>Adjudicado a:</td><td><b>DECLARADA DESIERTA</b></td></tr></table>")
    c = portal_tucuman.parsear_detalle(html, 1)
    assert c["renglones"][0]["adjudicado"] is False


@pytest.mark.parametrize("texto,valor", [("$ 1.631.250,00", 1631250.0), ("$ 345,60", 345.6), ("10", 10.0), ("", None)])
def test_monto_formato_argentino(texto, valor):
    assert portal_tucuman.monto(texto) == valor


def test_dolar_usa_el_dia_habil_anterior():
    tabla = {"2022-10-05": 148.88, "2022-10-06": 149.2}
    assert comparar.dolar_del_dia(tabla, "2022-10-08") == ("2022-10-06", 149.2)
    with pytest.raises(KeyError):
        comparar.dolar_del_dia(tabla, "2022-01-01")


def test_una_cita_que_no_esta_frena_todo():
    with pytest.raises(comparar.CitaNoEncontrada):
        comparar.verificar("TIJERA DE ORO", "texto oficial sin eso", "prueba")


def test_tres_vistas_tinta_para_sello():
    datos = comparar.armar()
    tinta = next(i for i in datos["items"] if i["id"] == "tinta-sello")
    a, b = tinta["puntos"]
    assert (a["compra"], a["precio_unitario"]) == (5747, 326.0)   # $ 6.520,00 / 20
    assert (b["compra"], b["precio_unitario"]) == (6720, 896.0)   # $ 10.752,00 / 12
    v = tinta["vistas"]
    assert v["misma_epoca"]["desvio"] is None                     # no hay compra cercana
    assert v["ipc"]["factor"] == round(2895.7169 / 1060.4604, 4)  # IPC Noroeste oct-22 -> nov-23
    assert v["ipc"]["desvio"] == 0.7
    assert v["dolar"]["cotizacion_anterior"] == {"fecha": "2022-10-05", "valor": 148.88}
    assert v["dolar"]["desvio"] == 16.9


def test_sin_contenido_no_se_compara():
    datos = comparar.armar()
    resma = next(i for i in datos["items"] if i["id"] == "resma-legal-80")
    assert resma["comparable"] is False
    assert "cuántas unidades" in resma["motivo"]


def test_el_json_de_la_app_esta_al_dia():
    publicado = json.loads(comparar.SALIDA.read_text(encoding="utf-8"))
    assert publicado == json.loads(json.dumps(comparar.armar(), ensure_ascii=False))


def test_organismo_tres_indicadores_y_pareto():
    datos = comparar.armar()
    (org,) = datos["organismos"]
    x = org["indicadores"]
    # (1.293.742,60 + 1.527.188) / (1.132.837 + 1.154.665) - 1
    assert x["adjudicado_vs_presupuesto"]["desvio"] == 23.3
    assert x["desvio_mediano_precio"]["items"] == 12
    assert x["cobertura"] == {"compras_con_montos": 2, "items_comparados": 20, "items_sin_comparar": 3}
    assert org["rubros"] == {"bienes": [5747, 6720]}
    assert all(c["en_pareto"] for c in datos["compras"])


def test_pareto_deja_afuera_lo_chico():
    cs = [{"total_adjudicado": v} for v in (700, 200, 60, 40)]
    comparar.pareto(cs)
    assert [c["en_pareto"] for c in cs] == [True, True, False, False]


def test_actuales_pareto_y_dolares():
    from compras import actuales
    d = actuales.armar()
    montos = [a["monto"] for a in d["adjudicaciones"]]
    assert montos == sorted(montos, reverse=True)
    assert all(a["moneda"] == "ARS" for a in d["adjudicaciones"])
    assert all(a["moneda"] == "USD" for a in d["en_dolares"])
    assert d["adjudicaciones"][0]["en_pareto"]
    # el monto de cada adjudicación tiene que estar en su cita
    for a in d["adjudicaciones"]:
        entero = f"{int(a['monto']):,}".replace(",", ".")
        assert entero in a["cita"], a["id"]


def test_actuales_json_al_dia():
    import json
    from compras import actuales
    assert json.loads(actuales.SALIDA.read_text(encoding="utf-8")) == json.loads(json.dumps(actuales.armar(), ensure_ascii=False))
