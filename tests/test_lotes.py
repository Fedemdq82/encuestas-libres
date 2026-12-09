import json
from types import SimpleNamespace

from ingesta import almacen, clasificar, lotes
from ingesta.modelo import Item


class ClienteFalso:
    """Simula la Batches API: guarda los pedidos y responde con una clasificación fija."""

    def __init__(self):
        self.pedidos = {}
        self.messages = SimpleNamespace(batches=self)

    def create(self, requests):
        self.pedidos = {r["custom_id"]: r for r in requests}
        return SimpleNamespace(id="lote_1")

    def retrieve(self, _id):
        return SimpleNamespace(processing_status="ended")

    def results(self, _id):
        salida = {"categoria": "economia_finanzas", "subtema": "ganancias", "importancia": 5,
                  "motivo_importancia": "Alcanza a todos los asalariados.", "afectados": ["asalariados"],
                  "ambito_territorial": "todo el país", "candidato_asunto": True}
        for cid in self.pedidos:
            msg = SimpleNamespace(model="claude-haiku-5-5", stop_reason="end_turn",
                                  usage=SimpleNamespace(input_tokens=1000, output_tokens=200),
                                  content=[SimpleNamespace(type="text", text=json.dumps(salida))])
            yield SimpleNamespace(custom_id=cid, result=SimpleNamespace(type="succeeded", message=msg))


def test_ciclo_completo_de_clasificacion(monkeypatch):
    falso = ClienteFalso()
    monkeypatch.setattr(lotes, "cliente", lambda: falso)
    item = Item(fuente="lote_test", id_externo="1", tipo="norma_vigente", titulo="Decreto 2/2026",
                fecha="2026-12-07", url="https://ejemplo.gob.ar")
    almacen.guardar_item(item)
    assert clasificar.enviar() == "lote_1"
    assert almacen.buscar(item.id)["estado"] == "clasificando"
    assert clasificar.enviar() is None  # no se reenvía lo que está en curso
    pendientes = lotes.recoger({"clasificar": (clasificar.manejar, clasificar.revertir)})
    assert pendientes == 0
    r = almacen.buscar(item.id)
    assert r["estado"] == "clasificado"
    assert r["clasificacion"]["importancia"] == 5 and r["clasificacion"]["prompt"]
    costos = list((almacen.RAIZ / "costos").glob("*.json"))
    assert costos and almacen.leer(costos[0])[0]["tokens_entrada"] >= 1000
