"""Lector de adjudicaciones del Boletín Oficial de la Nación (tercera sección)."""
import json

from compras import boletin_nacion as bn

# Texto real del aviso publicado el 10/12/2026 (rubro ADJUDICACIONES).
ARCA = ("EX-2026-02056434- -ARCA-SGCFDVADJU#SDGOPII OBJETO: SERVICIO DE LIMPIEZA INTEGRAL PARA LOS EDIFICIOS SEDE Y "
        "LAVADO DE AUTOMOTORES PERTENECIENTES A LA ARCA – DIRECCIÓN REGIONAL JUNÍN. ADJUDICATARIO: BETAZZA MATIAS EZEQUIEL. "
        "IMPORTE ADJUDICADO: $ 207.116.559,21. Se encuentra a disposición para consulta de los señores Oferentes el Acto de "
        "Adjudicación N° 0000022/26 (DI RJUN) – DISPOSICION DI-2026-74-E- ARCA-DIRJUN#SDGOPII.")
AVISO = {"id": "335123", "fecha": "20261210", "organismo": "AGENCIA DE RECAUDACIÓN Y CONTROL ADUANERO - \nDIRECCIÓN REGIONAL JUNÍN",
         "norma": "Licitación Pública 0000013/2026", "sumario": None, "rubro": "ADJUDICACIONES - ADJUDICACIONES"}


def test_lee_monto_adjudicatario_y_cita():
    a = bn.leer_aviso(AVISO, ARCA, "https://www.boletinoficial.gob.ar/detalleAviso/tercera/335123/20261210")
    assert a["monto"] == 207116559.21
    assert a["moneda"] == "ARS"
    assert a["adjudicatarios"] == ["BETAZZA MATIAS EZEQUIEL"]
    assert a["cita"] == "IMPORTE ADJUDICADO: $ 207.116.559,21"
    assert a["cita"] in a["texto"]
    assert a["objeto"].startswith("Servicio de limpieza integral")
    assert a["organismo"] == "AGENCIA DE RECAUDACIÓN Y CONTROL ADUANERO - DIRECCIÓN REGIONAL JUNÍN"
    assert a["fecha_boletin"] == "10/12/2026"


def test_sin_formato_conocido_queda_sin_monto():
    a = bn.leer_aviso(AVISO, "Se adjudicó según el acta adjunta a varias firmas por renglón.", "u")
    assert "monto" not in a


def test_varios_adjudicatarios_no_se_adivinan():
    texto = ("OBJETO: Víveres. ADJUDICATARIO: A S.A. IMPORTE ADJUDICADO: $ 1.000,00. "
             "ADJUDICATARIO: B S.R.L. IMPORTE ADJUDICADO: $ 2.000,00.")
    assert "monto" not in bn.leer_aviso(AVISO, texto, "u")


def test_armar_ordena_y_verifica_citas(tmp_path):
    a = bn.leer_aviso(AVISO, ARCA, "u")
    b = bn.leer_aviso(dict(AVISO, id="2"), "Texto sin formato", "u2")
    f = tmp_path / "adj.json"
    f.write_text(json.dumps({a["id"]: a, b["id"]: b}), encoding="utf-8")
    d = bn.armar(f)
    assert d["jurisdiccion"] == "Nación"
    assert len(d["adjudicaciones"]) == 1 and d["adjudicaciones"][0]["en_pareto"]
    assert "texto" not in d["adjudicaciones"][0]
    assert len(d["sin_monto_legible"]) == 1
    a["cita"] = "IMPORTE ADJUDICADO: $ 999"
    f.write_text(json.dumps({a["id"]: a}), encoding="utf-8")
    try:
        bn.armar(f)
        assert False, "debió rechazar una cita que no está en el texto"
    except ValueError:
        pass
