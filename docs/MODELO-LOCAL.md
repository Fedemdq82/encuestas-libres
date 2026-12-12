# Plan a largo plazo: un modelo abierto propio para resúmenes y preguntas

**Estado: en espera.** Hoy no hay presupuesto para tener un modelo corriendo.
Este documento deja el camino armado para retomarlo cuando haya.

## Por qué

El principio del proyecto es que los datos se procesen con programas abiertos
y auditables. Los temas, las listas y las búsquedas ya funcionan así, con
reglas públicas y sin IA. Lo que todavía no se puede hacer con reglas es
redactar el **resumen** y las **preguntas** de cada ficha. Hoy eso lo hace
Claude y una persona lo revisa. La meta es que lo haga un modelo abierto, con
pesos públicos, entrenado con datos públicos del propio proyecto.

## Etapas

| Etapa | Qué pasa | Costo | Estado |
|---|---|---|---|
| 1. Juntar ejemplos | Cada ficha que una persona revisa (`revisada: true`) queda guardada en `datos/entrenamiento/fichas.jsonl`: texto oficial de entrada y ficha corregida de salida. | Ninguno | **Andando** (`python -m piloto.ejemplos`, en cada lectura diaria) |
| 2. Revisar fichas | Claude redacta y una persona revisa. Cuantas más fichas se revisen, antes llega la etapa 3. Hacen falta del orden de mil o dos mil. | Los tokens de Claude que ya se usan | Pendiente: hace falta la llave y tiempo de revisión |
| 3. Primer ajuste | Se ajusta un modelo abierto chico (Llama, Qwen o Mistral, de 3 a 8 mil millones de parámetros) con los ejemplos, con la técnica LoRA. No hace falta comprar una placa de video: se alquila una por unas horas. | Pocos dólares por entrenamiento | En espera |
| 4. Comparar | El modelo propio y Claude redactan las mismas fichas y una persona elige sin saber cuál es cuál. El modelo propio pasa a producción recién cuando empata. | Tiempo de revisión | En espera |
| 5. Correr en casa | Un modelo chico cuantizado corre con Ollama en una PC común, más lento sin placa de video. Puede ser la misma PC del robot, de noche. | Luz de la PC | En espera |

## Qué se mantiene igual en todas las etapas

- Toda afirmación lleva una cita textual que el script verifica contra el texto
  oficial. Si una cita no aparece, la ficha no se publica, la escriba Claude o
  el modelo propio.
- Una persona revisa antes de que una ficha diga "revisada".
- Los ejemplos, el código de entrenamiento y los pesos del modelo se publican.

## Para retomar

1. Ver cuántas fichas revisadas hay: `wc -l datos/entrenamiento/fichas.jsonl`.
2. Si hay menos de mil, la prioridad es revisar fichas (etapa 2).
3. Si hay más, armar el script de ajuste (etapa 3) con los ejemplos tal como
   están: ya vienen en el formato de mensajes que aceptan las herramientas de
   ajuste más usadas.
