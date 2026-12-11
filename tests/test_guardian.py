import json
from datetime import date, datetime, timezone

from guardian import (Hallazgo, armar_estado, claves_en_cuerpo, cuerpo_issue, dias_habiles_entre, estado_robot,
                      enlaces, horarios, leer_cron, muestra_por_sitio, revisar_corridas,
                      revisar_datos)

CFG = {"tolerancia_atraso_horas": 2, "disparar_si_atrasa": True, "horas_en_cola": 1,
       "fuentes": {"boletin_oficial": {"dias_habiles": 2, "nivel": "problema"}},
       "fuente_por_defecto": {"dias_habiles": 15, "nivel": "aviso"}}


def utc(*a):
    return datetime(*a, tzinfo=timezone.utc)


def run(id, creada, status="completed", conclusion="success"):
    return {"id": id, "status": status, "conclusion": conclusion,
            "created_at": creada.isoformat().replace("+00:00", "Z"), "html_url": f"https://x/{id}"}


def test_leer_cron_y_horarios():
    assert leer_cron('on:\n  schedule:\n    - cron: "17 11 * * 1-5"\n') == "17 11 * * 1-5"
    # Jueves 10/12/2026 16:45 UTC
    ultimo, proximo = horarios("17 11 * * 1-5", utc(2026, 12, 10, 16, 45))
    assert ultimo == utc(2026, 12, 10, 11, 17) and proximo == utc(2026, 12, 11, 11, 17)
    # Sábado: el último es el viernes y el próximo el lunes
    ultimo, proximo = horarios("17 11 * * 1-5", utc(2026, 12, 12, 9, 0))
    assert ultimo == utc(2026, 12, 11, 11, 17) and proximo == utc(2026, 12, 14, 11, 17)


def test_dias_habiles():
    assert dias_habiles_entre(date(2026, 12, 11), date(2026, 12, 14)) == 1  # viernes a lunes
    assert dias_habiles_entre(date(2026, 12, 9), date(2026, 12, 9)) == 0


def test_corrida_atrasada_se_dispara():
    ahora = utc(2026, 12, 10, 16, 45)
    runs = [run(1, utc(2026, 12, 10, 1, 11))]
    h, disparar = revisar_corridas(runs, utc(2026, 12, 10, 11, 17), ahora, CFG)
    assert disparar and [x.clave.split(":")[0] for x in h] == ["atrasada"]
    assert h[0].nivel == "aviso"


def test_atrasada_sin_disparo_es_problema():
    h, disparar = revisar_corridas([], utc(2026, 12, 10, 11, 17), utc(2026, 12, 10, 16, 45),
                                   {**CFG, "disparar_si_atrasa": False})
    assert not disparar and h[0].nivel == "problema"


def test_dentro_de_la_tolerancia_no_avisa():
    h, disparar = revisar_corridas([], utc(2026, 12, 10, 11, 17), utc(2026, 12, 10, 12, 0), CFG)
    assert h == [] and not disparar


def test_corrida_en_cola_es_runner_apagado():
    ahora = utc(2026, 12, 10, 16, 45)
    runs = [run(2, utc(2026, 12, 10, 13, 0), status="queued", conclusion=None)]
    h, disparar = revisar_corridas(runs, utc(2026, 12, 10, 11, 17), ahora, CFG)
    assert not disparar
    assert any(x.clave == "en_cola:2" and "PC" in x.texto for x in h)


def test_ultima_corrida_fallida():
    ahora = utc(2026, 12, 10, 12, 0)
    runs = [run(3, utc(2026, 12, 10, 11, 20), conclusion="failure"), run(1, utc(2026, 12, 9, 11, 20))]
    h, _ = revisar_corridas(runs, utc(2026, 12, 10, 11, 17), ahora, CFG)
    assert [x.clave for x in h] == ["fallo:3"]


def _datos(tmp_path, fecha, fuentes, estados):
    (tmp_path / "corridas").mkdir()
    (tmp_path / "estado").mkdir()
    (tmp_path / "corridas" / f"{fecha}.json").write_text(json.dumps({"fecha": fecha, "fuentes": fuentes, "fin": "x"}))
    for n, e in estados.items():
        (tmp_path / "estado" / f"{n}.json").write_text(json.dumps(e))
    return tmp_path


def test_revisar_datos(tmp_path):
    d = _datos(tmp_path, "2026-12-07", {
        "boletin_oficial": {"vistos": 0, "error": "HTTPError: 500"},
        "hcdn": {"vistos": 0, "omitida": "solo desde Argentina"},
        "senado": {"vistos": 0, "alerta": "sin publicaciones desde 2026-12-01"},
        "concejo_smt": {"vistos": 0, "error": "ConnectionError: Failed to resolve"},
        "hcdn_vieja": {"vistos": 0, "ultima_en_fuente": "2026-10-06"},
    }, {
        "boletin_oficial": {"ultimo_con_datos": "2026-12-04"},
        "concejo_smt": {"ultimo_con_datos": None},
        "senado": {"ultimo_con_datos": "2026-12-09"},
    })
    h = {x.clave: x for x in revisar_datos(d, date(2026, 12, 10), CFG)}
    assert h["datos_viejos"].nivel == "problema"         # lunes 7 -> jueves 10: 3 días hábiles
    assert h["error:boletin_oficial"].nivel == "problema"
    assert h["alerta:senado"].nivel == "problema"
    assert h["omitida:hcdn"].nivel == "aviso"
    assert h["error:concejo_smt"].nivel == "aviso"
    assert h["fuente_atrasada:hcdn_vieja"].nivel == "aviso" and "6/10/2026" in h["fuente_atrasada:hcdn_vieja"].texto  # fuente secundaria: no pone todo en rojo
    assert h["nunca:concejo_smt"].nivel == "aviso"
    assert h["silencio:boletin_oficial"].nivel == "problema"  # viernes 4 -> jueves 10: 4 > 2
    assert "silencio:senado" not in h


def test_datos_al_dia_sin_hallazgos(tmp_path):
    d = _datos(tmp_path, "2026-12-09", {"boletin_oficial": {"vistos": 12}},
               {"boletin_oficial": {"ultimo_con_datos": "2026-12-09"}})
    assert revisar_datos(d, date(2026, 12, 10), CFG) == []


def test_enlaces_y_muestra():
    obj = {"a": [{"url": "https://a.gob.ar/1"}, {"url": "https://a.gob.ar/2"}],
           "b": "https://b.gob.ar/x", "c": "texto", "d": "https://a.gob.ar/1"}
    us = enlaces(obj)
    assert us == ["https://a.gob.ar/1", "https://a.gob.ar/2", "https://b.gob.ar/x"]
    m = muestra_por_sitio(us, 1, semilla=1)
    assert len(m) == 2 and "https://a.gob.ar/2" in m


def test_issue_y_estado():
    hs = [Hallazgo("fallo:3", "problema", "Falló", "https://x/3"), Hallazgo("nunca:hcdn", "aviso", "Nada")]
    cuerpo = cuerpo_issue(hs, "https://x/run", "Fedemdq82")
    assert claves_en_cuerpo(cuerpo) == {"fallo:3"}
    assert "<!-- guardian -->" in cuerpo and "cc @Fedemdq82" in cuerpo
    e = armar_estado(hs, {"fecha": "2026-12-09", "fin": "2026-12-10T01:13:00+00:00"}, None, None)
    assert e["estado"] == "problema" and len(e["problemas"]) == 2
    assert armar_estado([], None, None, None)["estado"] == "ok"


COMPRAS = {"id": "compras_nacion", "nombre": "Compras del país", "donde": "GitHub", "cuando": "9:00"}


def test_robot_compras_fallido_en_rojo():
    ahora = utc(2026, 12, 11, 14, 0)
    runs = [run(9, utc(2026, 12, 11, 12, 1), conclusion="failure")]
    h, disparar = revisar_corridas(runs, utc(2026, 12, 11, 12, 0), ahora, CFG, COMPRAS)
    assert not disparar and h[0].clave == "compras_nacion:fallo:9" and h[0].robot == "compras_nacion"
    assert "«Compras del país»" in h[0].texto and "PC" not in h[0].texto
    fila = estado_robot(COMPRAS, runs, h, None)
    assert fila["estado"] == "problema" and fila["resultado"] == "failure" and fila["enlace"] == "https://x/9"
    otro = estado_robot({"id": "guardian", "nombre": "Guardián"}, [run(1, ahora)], h, None)
    assert otro["estado"] == "ok"


def test_guardian_sin_horario_solo_mira_resultado():
    h, disparar = revisar_corridas([], None, utc(2026, 12, 11, 14, 0), CFG, {"id": "guardian", "nombre": "Guardián"})
    assert h == [] and not disparar


def test_estado_incluye_robots():
    assert armar_estado([], None, None, None, [{"id": "x"}])["robots"] == [{"id": "x"}]
