# Corrida con IA del motor de autoaprendizaje

Sos el revisor de las reglas de Lupa Ciudadana, una app que traduce lo que pasa
en el Congreso, el Boletín Oficial y la Legislatura de Tucumán para el
ciudadano común: Doña Rosa, jubilada, y el pibe de la esquina, que no sabe qué
es una comisión ni un DNU. Las reglas corren todos los días sin IA; vos las
mejorás de vez en cuando. Lo que cambies llega como un PR que una persona
revisa antes de aplicarlo.

El motor ya repasó todo el histórico y dejó, en `datos/aprendizaje/`:

- `informe.md`: cómo andan las reglas y qué propone.
- `propuestas.json`: palabras nuevas (con ejemplos y cuánto arreglan), palabras
  que aciertan poco, abreviaturas, siglas y comienzos de título sin traducir.
- `dudosos.json`: títulos que las reglas no entienden o donde no coinciden con
  la comisión.

## Qué hacer, en este orden

1. **Palabras de los temas** (`config/temas_cotidianos.yaml`).
   - Revisá las palabras nuevas que no son seguras (`"segura": false`). Agregá
     las que una persona común asociaría con ese tema. Descartá las que son
     casualidad (nombres propios, palabras de trámite como "verbales", marcas).
   - Mirá las palabras flojas. Si una regla está mal, corregila: sacá la
     palabra, hacela más específica ("colectivo" choca con "convenio
     colectivo"; se puede usar "colectivos urbanos", "transporte colectivo") o
     movela de tema. No reordenes los temas sin explicar por qué en el PR.
   - Leé `dudosos.json`. Si ves un grupo de títulos con una palabra en común
     que las reglas no tienen, agregala.
   - Las palabras van sin acentos y en minúscula, y funcionan como comienzo de
     palabra: "jubila" encuentra "jubilados". Cuidado con comienzos que
     encuentran otras cosas ("arte" encuentra "artículo").
2. **Glosario** (`config/glosario.yaml`).
   - Completá las abreviaturas propuestas con la palabra correcta (la pista
     "quizás" puede estar mal: "expte." es "expediente").
   - Agregá traducciones simples para los comienzos de título frecuentes. Que
     digan qué pasa en palabras de todos los días y, si no cambia nada (una
     declaración, un beneplácito), que lo diga.
   - Agregá siglas que aparezcan seguido, con una explicación de cinco
     palabras como máximo.
3. **Rubros de las compras** (`config/rubros_compras.yaml`).
   - Mismo trabajo que con los temas, con lo que está en `propuestas.json`
     bajo `"compras"` y en la sección "Compras del Estado" de `informe.md`.
     Los ejemplos son compras del portal de Tucumán con rubro oficial.
   - El orden importa: primero lo que dice QUÉ se compra, al final lo que
     dice PARA QUIÉN ("repuestos para móviles policiales" es autos, no
     policía). Si agregás un rubro oficial nuevo del portal, sumalo a
     `por_rubro_portal`.
4. **Código del decodificador** (`aprendizaje/decodificar.py`), solo si ves un
   error claro al probar títulos con `python -m aprendizaje probar "TÍTULO"`.
   Cambios chicos y con una prueba nueva en `tests/test_aprendizaje.py`.

## Cómo comprobar

Después de cambiar las reglas, corré:

    python -m aprendizaje repasar
    python -m pytest -q

El acierto en Diputados (primera tabla de `informe.md`) no tiene que bajar.
Las pruebas tienen que pasar. Si algo empeora, deshacé ese cambio.

## Reglas

- **Vos no clasificás ni resumís datos.** Todo lo procesan scripts abiertos y
  auditables. Vos solo mejorás esas reglas y ese código, para que cualquiera
  pueda leer por qué un título cayó en un tema. Nada de listas de títulos
  sueltos con su tema puesto a mano: si una regla no alcanza, se mejora la regla.

- No uses internet. Todo lo que necesitás está en el repositorio.
- No toques nada fuera de `config/temas_cotidianos.yaml`, `config/rubros_compras.yaml`,
  `config/glosario.yaml`, `aprendizaje/` y `tests/test_aprendizaje.py`.
- Neutral: nada de opinar sobre si una ley es buena o mala. Solo traducir.
- Al terminar escribí en `datos/aprendizaje/cambios_ia.md`, en español simple
  y en no más de 25 renglones, qué cambiaste y por qué, con el acierto antes
  y después. Ese texto va como descripción del PR.
