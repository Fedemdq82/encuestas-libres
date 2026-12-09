"""Envío y recolección de lotes de la Message Batches API de Anthropic.

Si la corrida usa la suscripción de Claude en lugar de una clave de API, los
pedidos se resuelven uno por uno con Claude Code (ver motor_cli.py).

Todo el procesamiento con IA va por lotes: cuesta la mitad y no hace falta
respuesta inmediata. Un lote suele terminar en minutos y como máximo en 24 h.
Los lotes que no terminaron quedan anotados en datos/lotes/pendientes.json y
se recogen en la corrida siguiente.
"""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Callable

import anthropic

from . import almacen, motor_cli
from .modelo import sha256

PENDIENTES = almacen.RAIZ / "lotes" / "pendientes.json"

# Precios por millón de tokens (entrada, salida), tarifa estándar en US$.
# El lote cobra la mitad. Fuente: precios publicados por Anthropic, dic. 2026.
PRECIOS = {
    "claude-haiku-5-5": (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5": (4.00, 20.00),
}

# Cada tarea registra (al_terminar, al_fallar). al_fallar devuelve el item a
# su estado anterior para que se reintente en la corrida siguiente.
Manejador = tuple[Callable[[str, dict, "anthropic.types.Message"], None], Callable[[str], None]]


# Lo completa __main__: tarea -> (al_terminar, al_fallar). El motor de Claude
# Code lo usa para procesar cada respuesta apenas llega.
MANEJADORES: dict[str, Manejador] = {}


def _pendientes() -> list[dict]:
    return almacen.leer(PENDIENTES) if PENDIENTES.exists() else []


def cliente() -> anthropic.Anthropic:
    return anthropic.Anthropic()


def enviar(tarea: str, solicitudes: list[tuple[str, dict, dict]]) -> str | None:
    """solicitudes: (item_id, params de messages.create, metadatos a conservar)."""
    if not solicitudes:
        return None
    if motor_cli.disponible():
        _enviar_cli(tarea, solicitudes)
        return None
    mapa, reqs = {}, []
    for item_id, params, meta in solicitudes:
        cid = f"{tarea[:8]}-{sha256(item_id)[:40]}"
        mapa[cid] = {"item_id": item_id, "meta": meta, "modelo": params["model"]}
        reqs.append({"custom_id": cid, "params": params})
    lote = cliente().messages.batches.create(requests=reqs)
    lista = _pendientes()
    lista.append({"id": lote.id, "tarea": tarea, "enviado": almacen.ahora(), "solicitudes": mapa})
    almacen.escribir(PENDIENTES, lista)
    print(f"  lote {lote.id} enviado ({tarea}, {len(reqs)} solicitudes)")
    return lote.id


def _enviar_cli(tarea: str, solicitudes: list[tuple[str, dict, dict]]) -> None:
    """Resuelve cada pedido en el momento con `claude -p` (suscripción de Claude)."""
    al_terminar, al_fallar = MANEJADORES[tarea]
    uso = []
    print(f"  {len(solicitudes)} pedidos con Claude Code ({tarea})")
    for i, (item_id, params, meta) in enumerate(solicitudes):
        try:
            msg, citas = motor_cli.ejecutar(params)
        except motor_cli.LimiteDeUso as e:
            print(f"  [{tarea}] límite de uso de la suscripción alcanzado: {e}")
            for pendiente, _, _ in solicitudes[i:]:
                al_fallar(pendiente)  # se reintentan en la próxima corrida
            break
        except Exception as e:  # noqa: BLE001 - un pedido fallido no frena a los demás
            print(f"  [{tarea}] {item_id}: {e}")
            al_fallar(item_id)
            continue
        uso.append({"modelo": params["model"], "entrada": msg.usage.input_tokens,
                    "salida": msg.usage.output_tokens, "usd": 0.0})
        try:
            al_terminar(item_id, {**meta, "citas_en_linea": citas, "motor": "claude_code"}, msg)
        except Exception as e:  # noqa: BLE001
            print(f"  [{tarea}] {item_id}: no se pudo procesar la respuesta: {e}")
            al_fallar(item_id)
    _registrar_costos({"id": f"claude-code-{almacen.ahora()}", "tarea": tarea}, uso)


def recoger(manejadores: dict[str, Manejador], esperar_minutos: float = 0) -> int:
    """Procesa los lotes terminados. Espera hasta `esperar_minutos` a los que
    siguen en curso. Devuelve cuántos lotes quedan pendientes."""
    limite = time.monotonic() + esperar_minutos * 60
    c = cliente()
    while True:
        restantes = []
        for lote in _pendientes():
            estado = c.messages.batches.retrieve(lote["id"])
            if estado.processing_status != "ended":
                restantes.append(lote)
                continue
            _procesar(c, lote, manejadores.get(lote["tarea"]))
        almacen.escribir(PENDIENTES, restantes)
        if not restantes or time.monotonic() >= limite:
            return len(restantes)
        time.sleep(60)


def _procesar(c, lote: dict, manejador: Manejador | None) -> None:
    al_terminar, al_fallar = manejador or (None, lambda _id: None)
    uso = []
    for res in c.messages.batches.results(lote["id"]):
        sol = lote["solicitudes"].get(res.custom_id)
        if sol is None:
            continue
        r = res.result
        if r.type != "succeeded":
            detalle = getattr(getattr(r, "error", None), "error", None)
            print(f"  [{lote['tarea']}] {sol['item_id']}: {r.type} {detalle or ''}")
            al_fallar(sol["item_id"])
            continue
        msg = r.message
        uso.append(_costo(sol["modelo"], msg.usage))
        if msg.stop_reason == "refusal":
            print(f"  [{lote['tarea']}] {sol['item_id']}: el modelo rechazó la solicitud")
            al_fallar(sol["item_id"])
            continue
        if msg.stop_reason == "max_tokens":
            print(f"  [{lote['tarea']}] {sol['item_id']}: respuesta cortada por max_tokens, se descarta")
            al_fallar(sol["item_id"])
            continue
        if al_terminar:
            al_terminar(sol["item_id"], sol["meta"], msg)
    _registrar_costos(lote, uso)


def _costo(modelo: str, usage) -> dict:
    entrada, salida = PRECIOS.get(modelo, (0, 0))
    tin, tout = usage.input_tokens or 0, usage.output_tokens or 0
    return {"modelo": modelo, "entrada": tin, "salida": tout,
            "usd": round((tin * entrada + tout * salida) / 1e6 / 2, 6)}  # /2: descuento por lote


def _registrar_costos(lote: dict, uso: list[dict]) -> None:
    """Un renglón por lote en datos/costos/AAAA-MM.json, para publicar el gasto."""
    if not uso:
        return
    mes = datetime.now(timezone.utc).strftime("%Y-%m")
    ruta = almacen.RAIZ / "costos" / f"{mes}.json"
    registros = almacen.leer(ruta) if ruta.exists() else []
    registros.append({
        "lote": lote["id"], "tarea": lote["tarea"], "fecha": almacen.ahora(),
        "solicitudes": len(uso),
        "tokens_entrada": sum(u["entrada"] for u in uso),
        "tokens_salida": sum(u["salida"] for u in uso),
        "usd_estimado": round(sum(u["usd"] for u in uso), 4),  # 0 con la suscripción
    })
    almacen.escribir(ruta, registros)
