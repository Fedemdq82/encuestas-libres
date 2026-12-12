"""Rubros de la vida diaria para las compras y su autoaprendizaje."""
from compras import portal_tucuman
from compras.rubros import clasificar, por_portal, resumir, rubros_del_portal

# Trozo real de una página del listado del portal (12/12/2026), recortado.
LISTADO = """<div class='row'>
 <div class='column' id='fondo_gris'>Repartici&oacute;n:<br></div>
 <div class='column logo-reparticion' style="background-image:url(x.jpg)"><b>DEFENSORIA DEL PUEBLO</b></div>
 </div>
 <div class='row'><div class='column' id='fondo_gris'>Tipo de compra:</div><div class='column'><b>LICITACION PUBLICA</b></div></div>
 <!--<div><div>Presupuesto oficial:</div><div><b></b></div></div>-->
 <div class='row'><div class='column' id='fondo_gris'>N&ordm; de expediente:</div><div class='column'><b>1221/955-JS-2021</b></div></div>
 <div class='row'><div class='column' id='fondo_gris'>Rubro(s):</div><div class='column'><b> INFORMATICA Y COMPUTACION</b><br></div></div>
 <div class='row'><div class='column' id='fondo_gris'>Rengl&oacute;n N&ordm; 1:</div><div class='column'><b>COMPUTADORAS MICROPROCESADOR INTEL DUAL CORE</b></div></div>
 <a href="#" onClick="window.open('http://rig.tucuman.gov.ar/obras_publicas/aplicacion/detalle_llamado.php?id_compra=5152')">Imprimir</a>
<div class='row'>
 <div class='column' id='fondo_gris'>Repartici&oacute;n:<br></div>
 <div class='column'><b>MINISTERIO DE SEGURIDAD - DEPARTAMENTO GENERAL DE POLICIA</b></div></div>
 <div class='row'><div class='column' id='fondo_gris'>Rubro(s):</div><div class='column'><b>- ALQUILER DE MAQUINARIA Y EQUIPOS- AGUA POTABLE</b></div></div>
 <div class='row'><div class='column' id='fondo_gris'>Rengl&oacute;n N&ordm; 1:</div><div class='column'><b>Botellones de Agua tratada por 20 Litros</b></div></div>
 <a href="detalle_llamado.php?id_compra=8220">x</a>
"""


def test_parsear_listado():
    cs = portal_tucuman.parsear_listado(LISTADO.encode("windows-1252"), 3)
    assert len(cs) == 2
    assert cs[0] == {"estado": "adjudicada", "organismo": "DEFENSORIA DEL PUEBLO", "tipo": "LICITACION PUBLICA",
                     "expediente": "1221/955-JS-2021", "rubro": "INFORMATICA Y COMPUTACION",
                     "renglon": "COMPUTADORAS MICROPROCESADOR INTEL DUAL CORE", "id_compra": 5152}
    assert cs[1]["id_compra"] == 8220


def test_rubro_oficial_manda_y_si_mezcla_no():
    assert rubros_del_portal("- ALQUILER DE MAQUINARIA Y EQUIPOS- AGUA POTABLE") == ["ALQUILER DE MAQUINARIA Y EQUIPOS", "AGUA POTABLE"]
    assert por_portal("MEDICAMENTOS") == "salud"
    assert por_portal("- ALQUILER DE MAQUINARIA Y EQUIPOS- AGUA POTABLE") is None  # dos rubros distintos
    assert por_portal("BIEN O SERVICIO SIN ESPECIFICAR") is None
    assert clasificar("según pliego adjunto", "MEDICAMENTOS") == ("salud", "portal")


def test_palabras_y_orden():
    assert clasificar("Provisión de leche entera en polvo")[0] == "comida"
    # dice QUÉ se compra (autos) antes que PARA QUIÉN (policía)
    assert clasificar("Repuestos para móviles policiales")[0] == "vehiculos"
    assert clasificar("Cubiertas 215/75 R15 para Toyota")[0] == "vehiculos"
    assert clasificar("Utiles de oficina, listado obrante en archivo")[0] == "oficina"  # "obrante" no es obra
    assert clasificar("Alquiler de inmueble para la Secretaría de Trabajo")[0] == "alquileres"
    assert clasificar("Algo que nadie sabe qué es") == ("otros", "otros")


def test_resumir_suma_pesos_por_rubro():
    adj = [{"objeto": "Leche en polvo", "monto": 300.0, "moneda": "ARS"},
           {"objeto": "Carne vacuna y porcina", "monto": 100.0, "moneda": "ARS"},
           {"objeto": "Resmas A4", "monto": 100.0, "moneda": "ARS"},
           {"objeto": "Tóner", "monto": 999.0, "moneda": "USD"}]
    r = resumir(adj)
    assert [(x["clave"], x["total"], x["compras"], x["participacion"]) for x in r] == [("comida", 400.0, 2, 80.0), ("oficina", 100.0, 1, 20.0)]
    assert adj[3]["rubro"] == "oficina"  # los dólares también llevan rubro, pero no se suman


def test_aprende_palabra_de_las_compras_del_portal():
    from aprendizaje import compras, corpus
    filas = [{"rubro": "MEDICAMENTOS", "renglon": f"Ampollas de {x} por 10 ml"} for x in
             ["amoxicilina", "ibuprofeno", "dipirona", "ceftriaxona", "ranitidina", "metoclopramida",
              "diclofenac", "ketorolac", "omeprazol", "furosemida", "enalapril", "atenolol"]]
    filas += [{"rubro": "ALQUILER DE VEHICULOS", "renglon": f"Camioneta {i}"} for i in range(5)]
    p = compras.repasar(corpus.config(), filas)
    assert p["con_rubro_oficial"] == 17
    nuevas = {m["palabra"]: m for m in p["palabras_nuevas"]}
    assert "ampollas" in nuevas and nuevas["ampollas"]["tema"] == "salud"
    assert nuevas["ampollas"]["segura"]


def test_aplicar_agrega_a_rubros_compras(tmp_path):
    import json

    from aprendizaje.__main__ import aplicar
    temas = tmp_path / "temas.yaml"
    temas.write_text("temas:\n  salud:\n    nombre: Salud\n    icono: x\n    palabras: [salud]\n", encoding="utf-8")
    rubros = tmp_path / "rubros.yaml"
    rubros.write_text("# comentario\nrubros:\n  salud:\n    nombre: Remedios\n    icono: x\n    palabras: [medicament]\n", encoding="utf-8")
    prop = tmp_path / "p.json"
    prop.write_text(json.dumps({"palabras_nuevas": [], "compras": {"palabras_nuevas": [
        {"palabra": "ampollas", "tema": "salud", "segura": True, "ganancia": 9},
        {"palabra": "dudosa", "tema": "salud", "segura": False, "ganancia": 4}]}}), encoding="utf-8")
    hechas = aplicar(True, prop, temas, rubros)
    assert [m["palabra"] for m in hechas] == ["ampollas"]
    assert rubros.read_text(encoding="utf-8") == "# comentario\nrubros:\n  salud:\n    nombre: Remedios\n    icono: x\n    palabras: [medicament, ampollas]\n"
