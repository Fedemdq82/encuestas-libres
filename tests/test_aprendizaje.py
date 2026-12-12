"""Motor de autoaprendizaje (aprendizaje/), con un histórico chico armado acá."""
import csv
import gzip
import json

from aprendizaje import __main__ as cli
from aprendizaje import corpus, leyes, temas
from aprendizaje.decodificar import simplificar


def _csv(ruta, filas):
    with gzip.open(ruta, "wt", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0]))
        w.writeheader()
        w.writerows(filas)


def _historico(tmp_path):
    proyectos, giros = [], []
    for i in range(30):  # "torneo" siempre va a la comisión de Deportes
        proyectos.append({"proyecto_id": f"T{i}", "titulo": f"Declarar de interés el torneo de villa{chr(97 + i % 26)}{chr(97 + i // 26)}", "tipo": "RESOLUCION"})
        giros.append({"proyecto_id": f"T{i}", "comision": "DEPORTES", "orden": "1"})
    for i in range(20):  # "ganancias - ley 20628" va a Finanzas
        proyectos.append({"proyecto_id": f"G{i}", "titulo": f"Impuesto a las ganancias - Ley 20628 - Modificación del artículo {i}", "tipo": "LEY"})
        giros.append({"proyecto_id": f"G{i}", "comision": "FINANZAS", "orden": "1"})
    _csv(tmp_path / "hcdn_proyectos.csv.gz", proyectos)
    _csv(tmp_path / "hcdn--giro-a-comisiones.csv.gz", giros)
    return tmp_path


def test_aprende_palabra_nueva_y_nombre_de_ley(tmp_path):
    carpeta = _historico(tmp_path)
    titulos = corpus.cargar(carpeta, agenda=None)
    assert {t["etiqueta"] for t in titulos} == {"deporte_cultura", "bolsillo"}
    reglas = temas.reglas_actuales()
    clas = temas.Clasificador(reglas)
    temas.preparar(titulos, clas)
    propuestas = temas.proponer_palabras(titulos, reglas, corpus.config())
    torneo = next(p for p in propuestas if p["palabra"] == "torneo")
    assert torneo["tema"] == "deporte_cultura" and torneo["precision"] == 1.0 and torneo["ganancia"] == 30
    # "ganancias" ya está en las reglas: no se propone de nuevo.
    assert not any(p["palabra"].startswith("ganancias") for p in propuestas)
    conocidas = leyes.aprender(titulos)
    assert conocidas["20628"]["nombre"] == "impuesto a las ganancias"
    assert conocidas["20628"]["tema"] == "bolsillo"


def test_repasar_y_aplicar_sin_tocar_el_resto(tmp_path):
    (tmp_path / "h").mkdir()
    carpeta = _historico(tmp_path / "h")
    salida = tmp_path / "salida"
    p = cli.repasar(carpeta, salida, hoy="2026-12-13", agenda=None)
    assert (salida / "informe.md").read_text(encoding="utf-8").startswith("# Lo que aprendió el motor")
    assert "20628" in json.loads((salida / "leyes.json").read_text(encoding="utf-8"))
    assert (salida / "historial.csv").read_text(encoding="utf-8").count("2026-12-13") == 1

    reglas = tmp_path / "temas.yaml"
    original = temas.TEMAS_CONFIG.read_text(encoding="utf-8")
    reglas.write_text(original, encoding="utf-8")
    hechas = cli.aplicar(propuestas_ruta=salida / "propuestas.json", reglas_ruta=reglas)
    assert [m["palabra"] for m in hechas] == ["torneo"] and p["palabras_nuevas"][0]["segura"]
    nuevo = reglas.read_text(encoding="utf-8")
    assert ", torneo]" in nuevo
    assert nuevo.replace(", torneo", "") == original  # comentarios y resto intactos
    assert cli.aplicar(propuestas_ruta=salida / "propuestas.json", reglas_ruta=reglas) == []  # no la repite


def test_decodificar_titulos():
    s = simplificar("Solicitar al Poder Ejecutivo informes sobre el PAMI", "resolucion")
    assert s["simple"].startswith("Le piden al Gobierno nacional informes")
    assert "PAMI (obra social de los jubilados)" in s["simple"]
    assert s["que_es"].startswith("Pedido o decisión de una sola cámara")
    s = simplificar("DECLARAR DE INTERES EL FESTIVAL DEL POCHOCLO EN LA CDAD. DE TAFI", "declaracion")
    assert s["simple"].startswith("Reconocimiento (no cambia nada): el festival")
    assert "ciudad de tafi" in s["simple"]
    assert simplificar("Derógase la Ley 27.541")["simple"].startswith("Elimina la Ley 27.541")
