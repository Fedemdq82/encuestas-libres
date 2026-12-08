#!/usr/bin/env python3
"""Imita `claude -p --output-format json` para las pruebas del motor Claude Code."""
import json
import sys

args = sys.argv[1:]
entrada = sys.stdin.read()
if "--json-schema" in args:
    esquema = json.loads(args[args.index("--json-schema") + 1])
    if "categoria" in esquema["properties"]:
        salida = {"categoria": "trabajo_seguridad_social", "subtema": "jubilaciones", "importancia": 4,
                  "motivo_importancia": "Alcanza a los jubilados.", "afectados": ["jubilados"],
                  "ambito_territorial": "todo el país", "candidato_asunto": True}
    else:
        salida = {}
    print(json.dumps({"type": "result", "is_error": False, "result": "", "structured_output": salida,
                      "usage": {"input_tokens": 500, "output_tokens": 50}}))
elif "LIMITE" in entrada:
    print(json.dumps({"type": "result", "is_error": True, "api_error": "usage_limit_reached",
                      "result": "You've hit your session limit"}))
else:
    texto = ("## Resumen\nEl decreto eleva el mínimo no imponible. ⟦Elévase el mínimo no imponible⟧. "
             "Rige desde enero. ⟦rige desde el primero de enero⟧.")
    print(json.dumps({"type": "result", "is_error": False, "result": texto,
                      "usage": {"input_tokens": 900, "output_tokens": 80}}))
