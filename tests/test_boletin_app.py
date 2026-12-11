"""Lista de normas sin ficha para "Ya decidido" (piloto/boletin.py)."""
import json

from piloto import boletin


def _item(tmp, fuente, i, fecha, titulo, rubro, sumario="", nivel="nacional", seccion=None):
    it = {"fuente": fuente, "id": f"{fuente}--{i}", "tipo": "norma_vigente", "fecha": fecha, "titulo": titulo,
          "url": f"https://x/{i}", "organismo": None, "sumario_oficial": sumario,
          "jurisdiccion": {"nivel": nivel, "provincia": None, "municipio": None},
          "extra": {"rubro": rubro, "seccion": seccion}}
    d = tmp / fuente / fecha[:7]
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{i}.json").write_text(json.dumps(it), encoding="utf-8")


def test_lista_sin_ficha_ni_avisos(tmp_path):
    _item(tmp_path, "boletin_oficial", 1, "2026-12-11", "Decreto 1445/2026 - VOCERÍA", "DECRETOS",
          "DECTO-2026-1445-APN-PTE - Designación.")
    _item(tmp_path, "boletin_oficial", 2, "2026-12-11", "Aviso Oficial - SSN", "AVISOS OFICIALES")
    _item(tmp_path, "boletin_oficial", 3, "2026-12-10", "Disposición 2/2026 - SRT", "DISPOSICIONES", "DI-2026-2-APN-GACM#SRT")
    _item(tmp_path, "boletin_oficial", 4, "2026-10-01", "Decreto viejo", "DECRETOS")
    _item(tmp_path, "boletin_oficial", 5, "2026-12-09", "Ley 27833 - BCRA", "LEYES")
    _item(tmp_path, "boletin_oficial", 6, "2026-12-09", "Resolución 1/2026 - X", "RESOLUCIONES",
          "RESOL-2026-1-APN-X - Desígnase a Juan, DNI 1.")
    _item(tmp_path, "boletin_tucuman", 7, "2026-12-11", "LEY N° 10034 del 09/12/2026", "LEY", nivel="provincial")
    _item(tmp_path, "boletin_tucuman", 8, "2026-12-11", "SOCIEDADES X S.A.", "SOCIEDADES", nivel="comunal",
          seccion="avisos_generales")
    normas = tmp_path / "normas.json"
    normas.write_text(json.dumps({"normas": [{"fuente": {"item": "boletin_oficial--5"}}]}), encoding="utf-8")
    d = boletin.armar(tmp_path, normas)
    dic = d["meses"]["2026-12"]["normas"]
    ids = [n["id"] for n in dic]
    assert ids == ["boletin_tucuman--7", "boletin_oficial--1", "boletin_oficial--3", "boletin_oficial--6"]  # ley, decreto, resto
    por = {n["id"]: n for n in dic}
    assert por["boletin_oficial--1"]["resumen"] == "Designación."
    assert "resumen" not in por["boletin_oficial--3"]  # solo el código
    assert "resumen" not in por["boletin_oficial--6"]  # tiene un DNI
    # Lo viejo no se pierde: queda en su mes, y el índice lista los meses.
    assert [n["id"] for n in d["meses"]["2026-10"]["normas"]] == ["boletin_oficial--4"]
    assert [m["mes"] for m in d["indice"]["meses"]] == ["2026-12", "2026-10"]
    assert d["indice"]["meses"][0]["cantidad"] == {"provincial": 1, "nacional": 3}


def test_el_json_publicado_esta_al_dia():
    d = boletin.armar()
    leer = lambda f: json.loads(f.read_text(encoding="utf-8"))  # noqa: E731
    assert leer(boletin.SALIDA / "indice.json") == d["indice"], "Correr: python -m piloto.boletin"
    publicados = {f.stem for f in boletin.SALIDA.glob("*.json")} - {"indice"}
    assert publicados == set(d["meses"]), "Correr: python -m piloto.boletin"
    for mes, contenido in d["meses"].items():
        assert leer(boletin.SALIDA / f"{mes}.json") == contenido, "Correr: python -m piloto.boletin"
