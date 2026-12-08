"""Motor alternativo: Claude Code en modo headless con la suscripción de Claude.

Cuando la corrida tiene `CLAUDE_CODE_OAUTH_TOKEN` (generado con
`claude setup-token`) y no tiene `ANTHROPIC_API_KEY`, cada pedido se resuelve
con `claude -p` en vez de la Batches API. Así el procesamiento usa el cupo de
la suscripción (Pro, Max, Ultra) y no se paga por token.

Diferencias con el motor de API:
- Es sincrónico: un pedido por vez, sin lotes.
- Consume los límites de uso de la suscripción (ventana de 5 horas y semanal),
  compartidos con el uso personal de la cuenta. Si se alcanza el límite, la
  etapa se corta y lo pendiente se reintenta en la corrida siguiente.
- Claude Code no expone la función de citas de la API. La ficha pide la cita
  literal después de cada frase, entre ⟦ y ⟧, y el código verifica que cada
  cita aparezca en el documento oficial (ver fichas._bloques_desde_marcas).

Los pedidos llegan con el mismo formato que la Messages API y se traducen a
banderas del CLI, para que el resto del código no cambie.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from types import SimpleNamespace

INSTRUCCION_CITAS = (
    "\n\nCómo citar: no tenés una herramienta de citas. Después de cada oración que "
    "afirme algo del documento, agregá entre ⟦ y ⟧ el fragmento literal del documento "
    "que la respalda, copiado carácter por carácter, por ejemplo: "
    "El decreto eleva el mínimo. ⟦Elévase el mínimo no imponible⟧. "
    "El sistema verifica cada cita contra el documento y descarta las que no coinciden."
)
TIEMPO_MAXIMO = 900  # segundos por pedido


class LimiteDeUso(Exception):
    """La suscripción alcanzó su límite de uso; reintentar más tarde."""


def binario() -> str:
    ruta = os.environ.get("CLAUDE_BIN") or shutil.which("claude")
    if not ruta:
        raise RuntimeError("No se encontró el comando 'claude'. Instalá Claude Code en la "
                           "máquina del runner o indicá su ruta en la variable CLAUDE_BIN.")
    return ruta


def disponible() -> bool:
    return bool(os.environ.get("CLAUDE_CODE_OAUTH_TOKEN")) and not os.environ.get("ANTHROPIC_API_KEY")


def _texto_usuario(params: dict, citas_en_linea: bool) -> str:
    contenido = params["messages"][0]["content"]
    if isinstance(contenido, str):
        return contenido
    partes = []
    for b in contenido:
        if b["type"] == "document":
            titulo = b.get("title", "Documento oficial")
            contexto = f"\n{b['context']}" if b.get("context") else ""
            partes.append(f"<documento titulo=\"{titulo}\">{contexto}\n{b['source']['data']}\n</documento>")
        elif b["type"] == "text":
            partes.append(b["text"])
    texto = "\n\n".join(partes)
    return texto + (INSTRUCCION_CITAS if citas_en_linea else "")


def _usa_citas(params: dict) -> bool:
    contenido = params["messages"][0]["content"]
    return isinstance(contenido, list) and any(
        b.get("type") == "document" and (b.get("citations") or {}).get("enabled") for b in contenido)


def ejecutar(params: dict) -> tuple[SimpleNamespace, bool]:
    """Corre un pedido con `claude -p`. Devuelve (mensaje con forma de la API,
    citas_en_linea)."""
    citas = _usa_citas(params)
    formato = (params.get("output_config") or {}).get("format")
    esfuerzo = (params.get("output_config") or {}).get("effort")
    with tempfile.TemporaryDirectory() as tmp:
        sistema = Path(tmp) / "sistema.md"
        sistema.write_text(params.get("system") or "", encoding="utf-8")
        cmd = [binario(), "-p", "--output-format", "json", "--model", params["model"],
               "--system-prompt-file", str(sistema), "--tools", "", "--max-turns", "3",
               "--no-session-persistence", "--setting-sources", "user"]
        if esfuerzo:
            cmd += ["--effort", esfuerzo]
        if formato:
            cmd += ["--json-schema", json.dumps(formato["schema"])]
        proc = subprocess.run(cmd, input=_texto_usuario(params, citas), capture_output=True,
                              text=True, encoding="utf-8", timeout=TIEMPO_MAXIMO, cwd=tmp)
    try:
        salida = json.loads(proc.stdout)
    except json.JSONDecodeError:
        error = (proc.stderr or proc.stdout or "").strip()[:500]
        if "limit" in error.lower():
            raise LimiteDeUso(error)
        raise RuntimeError(f"claude -p terminó con código {proc.returncode}: {error}")
    if salida.get("is_error"):
        mensaje = str(salida.get("result") or salida.get("api_error") or "")
        if "limit" in mensaje.lower() or salida.get("api_error") == "usage_limit_reached":
            raise LimiteDeUso(mensaje)
        raise RuntimeError(f"claude -p devolvió un error: {mensaje[:500]}")
    if formato and salida.get("structured_output") is not None:
        texto = json.dumps(salida["structured_output"], ensure_ascii=False)
    else:
        texto = salida.get("result") or ""
    uso = salida.get("usage") or {}
    msg = SimpleNamespace(
        model=params["model"],
        stop_reason="end_turn",
        content=[SimpleNamespace(type="text", text=texto, citations=None)],
        usage=SimpleNamespace(input_tokens=uso.get("input_tokens", 0),
                              output_tokens=uso.get("output_tokens", 0)),
    )
    return msg, citas
