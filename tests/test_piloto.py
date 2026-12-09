"""Las fichas del piloto citan el documento oficial tal cual y el JSON de la app está al día."""
import json

import yaml

from piloto import armar


def test_todas_las_citas_existen_en_el_documento_oficial():
    normas, errores = armar.armar()
    assert errores == []
    assert 5 <= len(normas) <= 10


def test_una_cita_inventada_se_rechaza(tmp_path):
    datos = yaml.safe_load(armar.FICHAS.read_text(encoding="utf-8"))
    datos["fichas"][0]["puntos"][0]["cita"] = "Texto que no está en el Boletín Oficial"
    falso = tmp_path / "fichas.yaml"
    falso.write_text(yaml.safe_dump(datos, allow_unicode=True), encoding="utf-8")
    _, errores = armar.armar(falso)
    assert any("no aparece en el documento oficial" in e for e in errores)


def test_el_json_publicado_coincide_con_las_fichas():
    normas, _ = armar.armar()
    publicado = json.loads(armar.SALIDA.read_text(encoding="utf-8"))
    assert publicado["normas"] == normas, "Correr: python -m piloto"
