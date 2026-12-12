# Ejemplos para un modelo abierto

`fichas.jsonl` junta las fichas **revisadas por una persona** (`revisada: true` en
`piloto/fichas.yaml`): el texto oficial de entrada y la ficha corregida de
salida, es decir, el resumen, los puntos y las preguntas con sus citas.

Para qué sirve: hoy Claude redacta y una persona corrige. Con mil o dos mil
ejemplos se puede ajustar un modelo abierto chico (Llama, Qwen, Mistral) que
corra en una PC, por ejemplo con Ollama. Los datos y el entrenamiento quedan
públicos y auditables.

Se actualiza solo en cada lectura diaria (`python -m piloto.ejemplos`). Una
línea por ficha, en el formato de mensajes (`system`, `user`, `assistant`) que
aceptan las herramientas de ajuste más usadas.
