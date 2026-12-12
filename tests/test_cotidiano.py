"""Temas "de la vida diaria" (piloto/cotidiano.py, config/temas_cotidianos.yaml)."""
from piloto.cotidiano import catalogo, clasificar


def test_temas_de_la_vida_diaria():
    casos = {
        "Régimen de promoción de los clubes de barrio y de pueblo - Ley 27098": "deporte_cultura",
        "IMPUESTO AL VALOR AGREGADO. EXENCION DEL GRAVAMEN A LOS ALIMENTOS": "bolsillo",
        "Movilidad de las jubilaciones y pensiones": "jubilaciones",
        "Protección de niñas, niños y adolescentes en entornos digitales y redes sociales": "tecnologia",
        "Creación del boleto educativo gratuito": "estudio",
        "Régimen de regulación de los alquileres con destino habitacional": "vivienda",
        "Presupuestos mínimos de mitigación de gases de efecto invernadero": "ambiente",
        "Seguridad energética en la región patagónica": "servicios",
        "Modernización laboral. Derogación": "trabajo",
        "Código Penal: modificación sobre delitos contra la propiedad": "seguridad",
    }
    for titulo, esperado in casos.items():
        assert clasificar(titulo) == esperado, titulo


def test_sin_palabras_usa_la_comision_y_si_no_otros():
    assert clasificar("Régimen de algo", "economia_finanzas") == "bolsillo"
    assert clasificar("Régimen de algo") == "otros"
    cat = catalogo()
    assert list(cat)[-1] == "otros" and cat["deporte_cultura"]["icono"] == "⚽"


def test_saludos_y_homenajes_solo_si_no_hay_tema_concreto():
    assert clasificar("Proyecto de declaración que expresa beneplácito por el 138° aniversario de Puerto Tirol") == "homenajes"
    assert clasificar("Expresar beneplácito por la medalla de la Selección Argentina de hockey") == "deporte_cultura"
    assert clasificar("Capacitación obligatoria en trastorno del espectro autista") == "familia"
