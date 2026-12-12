import json
from datetime import date

from congreso import armar, diputados, senado
from congreso.provincias import PROVINCIAS, codigo

from conftest import FIXTURES

F = FIXTURES / "congreso"


def leer(nombre):
    return (F / nombre).read_text(encoding="utf-8")


def test_provincias():
    assert codigo("C.A.B.A.") == "CABA"
    assert codigo("CIUDAD AUTÓNOMA DE BUENOS AIRES") == "CABA"
    assert codigo("Buenos Aires") == "BAS"
    assert codigo("TUCUMÁN") == "TUC"
    assert codigo("Tierra del Fuego, Antártida e Islas del Atlántico Sur") == "TDF"
    assert codigo("Santiago del Estero") == "SDE"
    assert len(PROVINCIAS) == 24
    # cada provincia en su propio cuadradito
    assert len({(c, f) for _, c, f in PROVINCIAS.values()}) == 24


def test_senado_listado():
    s = senado.leer_listado(json.loads(leer("senado_listado.json")))
    assert s[0] == {
        "id": "s546", "camara": "Senado", "apellido": "Abad", "nombre": "Maximiliano",
        "provincia": "BAS", "bloque": "UCR - UNIÓN CÍVICA RADICAL", "desde": "2023-12-10",
        "hasta": "2029-12-09", "foto": "https://www.senado.gob.ar/bundles/senadosenadores/images/fsena/546.gif",
        "url": "https://www.senado.gob.ar/senadores/senador/546",
    }
    assert s[1]["provincia"] == "TUC"


def test_senado_actas():
    a = senado.leer_actas(leer("senado_actas.html"))
    assert [x["id"] for x in a] == ["s2623", "s2800"]
    assert a[0]["fecha"] == "2026-02-11"
    assert a[0]["titulo"] == "Modernización Laboral."
    assert a[0]["tipo"] == "En general"
    assert a[0]["resultado"] == "AFIRMATIVO"
    assert a[0]["expedientes"][0]["texto"] == "PE-159/25-PL"
    assert a[0]["url"] == "https://www.senado.gob.ar/votaciones/detalleActa/2623"
    assert armar.es_en_general(a[0]) and not armar.es_en_general(a[1])


def test_senado_detalle():
    v = senado.leer_detalle(leer("senado_detalle.html"))
    assert v[0] == {"id": "s540", "nombre": "MENDOZA, SANDRA MARIELA", "bloque": "CONVICCIÓN FEDERAL",
                    "provincia": "TUC", "voto": "N"}
    assert [x["voto"] for x in v] == ["N", "A", "X"]
    assert v[2]["provincia"] == "CABA"


def test_senado_proyectos_autor_y_paginas():
    p, ultima = senado.leer_proyectos(leer("senado_senador.html"), "Abad")
    assert ultima == 12
    assert p[0]["exp"] == "1859-S-2026" and p[0]["autor"] is False
    assert p[1]["autor"] is True and p[1]["tipo"] == "PL" and p[1]["fecha"] == "2026-07-22"
    assert p[1]["titulo"].startswith("PROYECTO DE LEY")
    assert p[2]["autor"] is False  # FERNÁNDEZ SAGASTI Y ABAD: firma, no es el autor principal


def test_diputados_nomina():
    d = diputados.leer_nomina(leer("diputados_nomina.html"))
    assert d[1]["id"] == "d-gcaguero"
    assert (d[1]["apellido"], d[1]["nombre"], d[1]["provincia"]) == ("Agüero", "Guillermo César", "CHA")
    assert d[1]["desde"] == "2025-12-10" and d[1]["hasta"] == "2029-12-09"
    assert d[1]["url"] == "https://www.hcdn.gob.ar/diputados/gcaguero/"
    assert d[0]["foto"].startswith("https://www.hcdn.gob.ar/_ext/parlamentaria.hcdn.gob.ar/image/")


def test_diputados_votaciones():
    v = diputados.leer_listado_votaciones(json.loads(leer("diputados_listado.json")), "2025-12-10")
    assert [x["id"] for x in v] == ["d6091", "d6075"]  # sin las por signos ni las viejas
    assert v[1]["resultado"] == "NEGATIVO"
    assert armar.es_en_general(v[0]) and not armar.es_en_general(v[1])
    votos = diputados.leer_votacion(leer("diputados_votacion.html"))
    assert [x["voto"] for x in votos] == ["A", "X", "N", "P"]
    assert votos[0]["provincia"] == "CHA" and votos[3]["provincia"] == "CABA"


def test_diputados_proyectos():
    p, sig = diputados.leer_proyectos(leer("diputados_proyectos.html"),
                                      "https://www.hcdn.gob.ar/diputados/haguirre/listado-proyectos.html")
    assert sig == "https://www.hcdn.gob.ar/_q/c1dd7329c2ae85be.html"
    assert p[0]["exp"] == "6246-D-2026" and p[0]["fecha"] == "2026-11-16"
    assert p[0]["url"] == "https://www.hcdn.gob.ar/proyectos/proyecto.jsp?exp=6246-D-2026"


def test_armar(tmp_path):
    datos = tmp_path / "datos"
    salida = tmp_path / "app"

    def guardar(rel, obj):
        p = datos / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj, ensure_ascii=False), encoding="utf-8")

    guardar("senado/legisladores.json", senado.leer_listado(json.loads(leer("senado_listado.json"))))
    guardar("senado/votaciones.json", senado.leer_actas(leer("senado_actas.html"))[:1])
    guardar("senado/votos/s2623.json", senado.leer_detalle(leer("senado_detalle.html")))
    guardar("senado/proyectos/s546.json", senado.leer_proyectos(leer("senado_senador.html"), "Abad")[0])
    guardar("diputados/legisladores.json", diputados.leer_nomina(leer("diputados_nomina.html")))
    guardar("diputados/votaciones.json",
            diputados.leer_listado_votaciones(json.loads(leer("diputados_listado.json")), "2025-12-10")[:1])
    guardar("diputados/votos/d6091.json", diputados.leer_votacion(leer("diputados_votacion.html")))
    # un archivo viejo que ya no corresponde se borra
    (salida / "l").mkdir(parents=True)
    (salida / "l" / "s1.json").write_text("{}")

    r = armar.armar(datos, "2025-12-10", salida, hoy=date(2026, 12, 11), items_hcdn=None)
    assert r["Senado"] == {"legisladores": 2, "votaciones": 1, "proyectos": 3}
    assert not (salida / "l" / "s1.json").exists()

    ind = json.loads((salida / "indice.json").read_text(encoding="utf-8"))
    abad = next(l for l in ind["legisladores"] if l["id"] == "s546")
    assert (abad["p"], abad["pa"], abad["pl"], abad["pla"], abad["vt"], abad["vp"]) == (3, 1, 1, 1, 1, 1)
    assert ind["ventana"] == "2025-12-11"
    aguero = next(l for l in ind["legisladores"] if l["id"] == "d-gcaguero")
    assert (aguero["vt"], aguero["vp"], aguero["pa"]) == (1, 1, 0)
    ali = next(l for l in ind["legisladores"] if l["id"] == "d-eali")
    assert ali["vt"] == 1  # "ALI, ERNESTO "PIPI"" se cruza con la nómina

    v = json.loads((salida / "v" / "d6091.json").read_text(encoding="utf-8"))
    assert v["votos"][0][0] == "d-gcaguero"
    assert v["votos"][3][0] is None  # no está en la nómina de prueba
    assert ind["votaciones"][0]["n"] == {"A": 1, "X": 1, "N": 1, "P": 1} or \
        any(x["n"] == {"A": 1, "X": 1, "N": 1, "P": 1} for x in ind["votaciones"])

    l = json.loads((salida / "l" / "s546.json").read_text(encoding="utf-8"))
    assert l["votos"] == {"s2623": "A"}
    assert [p["exp"] for p in l["proyectos"]] == ["1859-S-2026", "1256-S-2026", "1090-S-2026"]
    # Cada proyecto lleva su tema de la vida diaria, y el índice el catálogo y la cuenta por tema.
    assert all(p["cotidiano"] in ind["temas"] for p in l["proyectos"])
    assert sum(abad["pt"].values()) == abad["pa"]
    assert abad["plk"] is None and abad["ppl"] is None  # el Senado no publica giros
    assert aguero["plk"] == 0 and aguero["ppl"] == 0
    assert list(ind["temas"])[-1] == "otros"


def test_senado_paginas_con_parametro_repetido():
    # Desde la página 2 el Senado repite el parámetro en los enlaces.
    html = leer("senado_senador.html").replace("?ProyectosSenador=12", "?ProyectosSenador=2&amp;ProyectosSenador=12")
    assert senado.leer_proyectos(html, "Abad")[1] == 12


def test_diputados_codificacion():
    class R:
        headers = {"content-type": "text/html"}
        encoding = "ISO-8859-1"
    assert diputados._utf8(R()).encoding == "utf-8"


def test_diputados_datos_abiertos_y_union():
    filas = [
        {"publicacion_fecha": "2026-03-01T00:00:00", "exp_diputados": "1200-D-2026", "tipo": "LEY",
         "titulo": "REGIMEN DE PROMOCION", "autor": "AGUIRRE, HILDA"},
        {"publicacion_fecha": "2026-03-02T00:00:00", "exp_diputados": "0050-D-2026", "tipo": "RESOLUCION",
         "titulo": "PEDIDO DE INFORMES", "autor": "AGUIRRE, HILDA"},
        {"publicacion_fecha": "2025-01-01T00:00:00", "exp_diputados": "1-D-2025", "tipo": "LEY",
         "titulo": "VIEJO", "autor": "AGUIRRE, HILDA"},
        {"publicacion_fecha": "2026-03-01T00:00:00", "exp_diputados": "17-PE-2026", "tipo": "MENSAJE",
         "titulo": "DEL EJECUTIVO", "autor": "MILEI, JAVIER"},
    ]
    ab = diputados.leer_datos_abiertos(filas, "2025-12-10")
    assert [p["exp"] for p in ab] == ["1200-D-2026", "50-D-2026"]
    listado, _ = diputados.leer_proyectos(leer("diputados_proyectos.html"), "https://www.hcdn.gob.ar/diputados/haguirre/")
    u = diputados.unir_proyectos(listado, ab)
    assert [(p["exp"], p["autor"]) for p in u] == [
        ("6246-D-2026", None), ("50-D-2026", True), ("1200-D-2026", True), ("5938-D-2025", None)]
    assert armar.es_ley({"tipo": "Mensaje y proyecto de ley"}) and not armar.es_ley({"tipo": "Resolucion"})


def test_ventana_ultimos_12_meses():
    assert armar.ventana("2025-12-10", date(2026, 6, 1)) == "2025-12-10"
    assert armar.ventana("2025-12-10", date(2027, 8, 1)) == "2026-08-01"


def test_diputados_presupuesto():
    giros = diputados.leer_giros([
        {"proyecto_id": "HCDN1", "comision": "PRESUPUESTO Y HACIENDA"},
        {"proyecto_id": "HCDN1", "comision": "SALUD"},
        {"proyecto_id": "HCDN2", "comision": "CULTURA"},
    ])
    filas = [
        {"proyecto_id": "HCDN1", "publicacion_fecha": "2026-03-01", "exp_diputados": "10-D-2026", "tipo": "LEY",
         "titulo": "CREA UN SUBSIDIO", "autor": "AGUIRRE, HILDA"},
        {"proyecto_id": "HCDN2", "publicacion_fecha": "2026-03-01", "exp_diputados": "11-D-2026", "tipo": "LEY",
         "titulo": "DIA DE ALGO", "autor": "AGUIRRE, HILDA"},
    ]
    ab = diputados.leer_datos_abiertos(filas, "2025-12-10", giros)
    assert [p["presupuesto"] for p in ab] == [True, False]
    assert diputados.leer_datos_abiertos(filas, "2025-12-10")[0]["presupuesto"] is None
    # Sin giro todavía: no se sabe si cuesta plata (no cuenta como "no cuesta").
    sin_giro = dict(filas[0], proyecto_id="HCDN9", exp_diputados="13-D-2026")
    assert diputados.leer_datos_abiertos([sin_giro], "2025-12-10", giros)[0]["presupuesto"] is None
    it = {"fecha": "2026-11-01", "titulo": "X", "url": "u",
          "extra": {"expediente": "12-D-2026", "autor": "AGUIRRE, HILDA", "tipo_proyecto": "LEY",
                    "comisiones": ["Presupuesto y Hacienda"]}}
    assert diputados.leer_items_buscador([it], "2025-12-10")[0]["presupuesto"] is True
    u = diputados.unir_proyectos([], ab)
    assert {p["exp"]: p["presupuesto"] for p in u} == {"10-D-2026": True, "11-D-2026": False}
