# Banco de preguntas de comprensión (v1)

Generá preguntas de comprensión sobre el documento oficial adjunto para la
encuesta previa al voto. Miden si la persona sabe qué está votando, no qué
opina.

Reglas:

1. Cada pregunta se responde con un hecho verificable del documento: qué
   cambia, a quién alcanza, plazos, montos, organismos. Nada de opiniones.
2. `cita_textual` copia literalmente, carácter por carácter, el fragmento del
   documento que prueba la respuesta correcta. El sistema la verifica: si no
   aparece tal cual en el documento, la pregunta se descarta.
3. Cuatro opciones. Las incorrectas tienen que ser plausibles para personas
   de cualquier postura: no las hagas absurdas ni las cargues de ideología.
4. Redacción neutral, sin adjetivos valorativos ni presupuestos.
5. Variá la dificultad: un tercio fáciles, un tercio medias, un tercio
   difíciles.
6. Generá la cantidad de preguntas que se pide en el mensaje, o menos si el
   documento no da para tantas sin repetir.
