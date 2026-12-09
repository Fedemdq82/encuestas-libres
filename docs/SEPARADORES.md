# Separadores: cómo se ordena la información

Propuesta para clasificar normas y proyectos, armada a partir de la historia
real de 2021 a 2026 (`historico/`, generado con `python -m ingesta historico`).
Sigue el criterio que ya usa el Congreso: las comisiones a las que se gira
cada proyecto.

## Qué hay en el histórico

| Fuente | Registros desde 2021 | Qué aporta |
|---|---|---|
| InfoLEG | 85.428 normas nacionales | Tipo, clase (DNU, reglamentario, general, sintetizada), organismo |
| SAIJ provincial | 6.977 leyes de las 24 jurisdicciones (328 de Tucumán) | Provincia, tipo, número, vigencia |
| Diputados, proyectos | 29.949 proyectos (11.246 de ley) | Tipo, autor, fecha de presentación |
| Diputados, giros a comisión | 51.500 giros de esos proyectos | Comisión y orden del giro |
| Diputados, leyes sancionadas | 215 leyes sancionadas | Fechas de media sanción y sanción definitiva |
| Diputados, órdenes del día y resultados | 103.063 registros | Fecha de orden del día, media sanción, sanción |
| Diputados, movimientos | 128.084 movimientos | Cada paso del trámite con fecha |
| Legislatura de Tucumán, expedientes | 49.390 expedientes (6.202 ingresados desde 2021) | Estado, tipo, origen, historial de trámites con fechas |

## Cuatro separadores

Cada publicación lleva cuatro etiquetas independientes:

1. **Categoría temática.** Es una de 13 categorías, más 2 no temáticas. Cada categoría se abre en un segundo nivel: la comisión para los proyectos y el organismo para las normas.
2. **Nivel de importancia.** Es la jerarquía del instrumento: ley, decreto o resolución.
3. **Etapa.** Indica en qué punto del trámite está: ingreso, dictamen u orden del día, votación, publicación.
4. **Acción ciudadana.** Indica qué puede hacer la persona con esa publicación: incidir en una decisión pendiente, dejar su opinión sobre algo ya decidido, o solo consultarla.

A esas tres etiquetas se suman la jurisdicción, que se toma del domicilio del DNI para votar, y dos marcas transversales.

### 1. Categoría temática: las comisiones de la Cámara

Cada comisión permanente de Diputados pertenece a una categoría
(`config/comisiones.yaml`). Un proyecto toma la categoría de la comisión a la
que se gira **primero**, porque es la que trata el tema de fondo. Las 76
comisiones que aparecen en los giros de 2021 a 2026 quedan todas asignadas.

Proyectos por categoría (primer giro, 2021 a 2026):

| Categoría | Proyectos | De ley |
|---|---|---|
| Educación, cultura y deporte | 4.748 | 1.123 |
| Justicia y seguridad | 4.261 | 2.903 |
| Instituciones del Estado | 4.158 | 1.309 |
| Salud y desarrollo social | 3.466 | 1.214 |
| Relaciones exteriores y defensa | 2.621 | 257 |
| Economía y finanzas | 1.880 | 1.034 |
| Producción y comercio | 1.680 | 575 |
| Derechos, familia y consumidores | 1.669 | 538 |
| Trabajo y seguridad social | 1.614 | 1.085 |
| Infraestructura, transporte y vivienda | 1.507 | 441 |
| Ciencia, tecnología y comunicaciones | 968 | 239 |
| Energía y minería | 715 | 262 |
| Ambiente | 662 | 266 |

Tres comisiones no se usan para el tema, sino como **marcas transversales**:

- Presupuesto y Hacienda marca **impacto fiscal**. Aparece en 7.235 giros
  posteriores al primero: casi todo proyecto que cuesta dinero pasa por ahí.
- Legislación General marca que el proyecto **modifica códigos**.
- Asuntos Constitucionales marca **materia constitucional**.

Las normas que no pasan por comisiones (decretos, resoluciones, disposiciones)
se asignan a las mismas categorías por el **organismo que las dicta**
(`config/organismos.yaml`). Ese criterio cubre el 80% de las normas
nacionales, y el 92% si se dejan de lado las del Poder Ejecutivo y la
Jefatura de Gabinete, que tratan cualquier tema. El resto lo asigna la IA
leyendo el texto, con la misma lista de categorías.

Para las provincias y municipios vale la misma lista. Las legislaturas
provinciales y los concejos tienen comisiones parecidas, y su mapeo se agrega
al mismo archivo.

Las dos categorías no temáticas separan lo que no se somete a consulta:
**administrativo y rutinario** (designaciones, homologaciones, licitaciones) y
**ceremonial** (declaraciones de interés, homenajes, días conmemorativos).

### Segundo nivel temático: comisión u organismo

Para consultar, el volumen por categoría es chico. Los proyectos con orden
del día van de unos 2 por año (Energía y minería) a unos 43 (Educación,
cultura y deporte). Para seguir un tema en el archivo completo, en cambio,
el volumen sí pesa. Solo en Educación, cultura y deporte entran unos 820
proyectos por año, y Trabajo suma unas 3.400 normas por año, casi todas
homologaciones de convenios.

Por eso cada categoría se abre en un segundo nivel que ya viene en los
datos oficiales. No hace falta inventar una taxonomía:

- **Proyectos: la comisión de primer giro.** Por ejemplo, Educación, cultura y
  deporte se abre en Educación, Cultura y Deportes. Hay entre 2 y 13
  comisiones por categoría (`config/comisiones.yaml`).
- **Normas: el organismo que las dicta.** Por ejemplo, Trabajo se abre en
  Secretaría de Trabajo, Comisión Nacional de Trabajo Agrario y ANSES.

El `subtema` que devuelve el clasificador queda para la búsqueda, no como
nivel fijo.

### 2. Importancia: la jerarquía del instrumento

| Nivel | Instrumento | Normas nacionales por año (promedio) | Por día hábil |
|---|---|---|---|
| 5 | Ley o DNU | 71 | 0,3 |
| 4 | Decreto reglamentario | 21 | 0,1 |
| 3 | Decreto o decisión administrativa | 1.750 | 7 |
| 2 | Resolución o disposición de alcance general | 10.660 | 43 |
| 1 | Acto de efecto particular (publicado "sintetizado") | 1.730 | 7 |

En proyectos, la jerarquía es ley, resolución y declaración. El 18% de los
proyectos son declaraciones, que en su mayoría van al separador ceremonial.

La conclusión práctica es que el volumen a consultar es manejable. Por día
hábil hay menos de una ley o DNU nacional, un puñado de decretos, y unas
decenas de resoluciones que la IA filtra por categoría y alcance. La
importancia final la ajusta la IA, por ejemplo una resolución que cambia
tarifas para todo el país, pero parte de este nivel.

### 3. Etapa: cuándo se consulta

Las etapas salen del propio trámite y se detectan en las fuentes:

| Etapa | Cómo se detecta | Nación (Diputados) | Tucumán (Legislatura) |
|---|---|---|---|
| Ingreso | Publicación del proyecto, nómina de asuntos entrados | Datos abiertos, Senado | Nómina de asuntos entrados, trámite `INGRESO_MESA_ENTRADAS` |
| Dictamen u orden del día | Orden del Día publicado, trámite `DICTAMEN_COMISION` | Resultados de proyectos (`od_publicacion`) | Orden del día de la sesión, historial de trámites |
| Votación | Media sanción o sanción, voto nominal | Leyes sancionadas, votaciones nominales | Trámite `SANCION`, asuntos sancionados |
| Publicación | Norma en el Boletín Oficial | Boletín Oficial | Boletín Oficial de Tucumán |

Lo que muestran los datos de 2021 a 2026:

| | Diputados (Nación) | Legislatura de Tucumán |
|---|---|---|
| Proyectos que llegan a dictamen u orden del día | 3,8% (1.125 de 29.949) | 33% |
| De ingreso a dictamen, mediana | 113 días | 26 días |
| De orden del día a votación, mediana | 26 días hasta la media sanción. El 25% se vota en 6 días o menos | 9 días hasta la sanción. El 25% se vota en 3 días o menos |
| De ingreso a ley, mediana | unos 300 días | 34 días |

Las conclusiones para el diseño son tres.

- **La etapa clave es el dictamen.** Casi nada de lo que ingresa llega a
  debatirse en Nación, así que abrir una consulta fuerte con cada ingreso
  diluye la atención. En cambio, cuando un proyecto tiene orden del día, la
  votación llega en semanas en Nación y en días en Tucumán. Es la ventana en
  la que la opinión pública puede influir.
- **La consulta tiene que abrirse el mismo día del dictamen.** En Tucumán, la
  mitad de los proyectos se vota dentro de los 9 días del dictamen y una
  cuarta parte dentro de los 3. Por eso la ingesta es diaria y el orden del día
  dispara la consulta.
- **Al ingreso alcanza con informar.** La ficha se arma, y la gente puede
  seguir el tema y dar una opinión temprana. La consulta destacada queda para
  el dictamen, y la consulta sobre el voto para después de la votación.

En Diputados, 11.569 movimientos son aprobaciones por el artículo 114 del
reglamento, que se dan sin debate en el recinto y corresponden casi siempre
a declaraciones y resoluciones. Van al separador ceremonial o de baja
importancia.

Para la etapa posterior a la votación (quién votó qué), el dataset abierto de
votaciones nominales de Diputados llega solo hasta el período 137 (2019). Las
votaciones recientes se publican en el sitio de votaciones de la Cámara y
en las actas del Senado. Leerlas necesita un conector propio, que queda como
próximo paso junto con las plataformas electorales de cada partido.

### 4. Acción ciudadana: dónde la opinión todavía puede incidir

Lo que vale es la opinión que puede influir en una decisión antes de que se
tome. Por eso cada publicación se marca según lo que la persona puede hacer
con ella:

| Acción | Cuándo | Qué hace la plataforma |
|---|---|---|
| **Consulta activa** | Proyecto con dictamen u orden del día (en Nación unos 200 por año) | Abre la consulta destacada el mismo día y muestra cuánto falta para la votación estimada |
| **Consulta activa** | DNU publicado, que espera el tratamiento de la Comisión Bicameral y de las cámaras (Ley 26.122). Son unos 35 por año en Nación | Abre la consulta hasta que el Congreso lo trate |
| **Consulta activa** | Consulta pública de un organismo (elaboración participativa de normas) | Abre la consulta y enlaza al canal oficial para que la persona presente su comentario |
| **Consulta activa** | Ley sancionada sin promulgar. El Ejecutivo tiene 10 días hábiles para promulgar o vetar. En Tucumán hay 388 vetos totales o parciales en el histórico de expedientes | Abre la consulta durante esa ventana |
| **Opinión registrada** | Proyecto recién ingresado, o norma ya vigente de importancia 3 o más | Explica qué cambia y a quién alcanza, y registra la opinión. Esa opinión se muestra al lado de cualquier proyecto posterior que modifique o derogue la norma |
| **Solo consulta** | Administrativo y ceremonial (homologaciones, designaciones, declaraciones de interés) | Queda en el archivo, sin pedir opinión |

Así, de las miles de normas y proyectos por año, la consulta activa queda en
unas pocas centenas en Nación, y la opinión se concentra donde puede pesar.

## Lo que ve la persona

Los separadores son para ordenar por dentro, no para mostrar. La plataforma
tiene que poder usarla cualquiera, sin importar estudios, edad o recursos, y
el voto de cada persona vale lo mismo. Entonces:

- La pantalla principal muestra pocas cosas: lo que se decide pronto en la
  zona de la persona (consulta activa), ordenado por fecha de votación. Rara
  vez son más de unas pocas por semana.
- Cada ficha está en lenguaje simple: qué cambia, a quién alcanza y cuándo se
  decide, con la fuente oficial a un toque para quien quiera leer más.
- Votar es una sola acción. Las categorías, comisiones, organismos e
  importancia quedan como filtros opcionales del archivo, para quien quiera
  profundizar.
- Nada exige saber cómo funciona el Congreso: la plataforma traduce la etapa
  ("se vota en 9 días") en vez de nombrar el trámite ("orden del día").

## Qué cambia en el código

- `config/categorias.yaml`: las categorías pasan a seguir las comisiones.
  Antes eran 17; ahora son 13 temáticas más 2 no temáticas. Se unen
  impuestos con economía, y vivienda con infraestructura.
- `config/comisiones.yaml` (nuevo): comisión → categoría, y comisiones
  transversales.
- `config/organismos.yaml` (nuevo): organismo → categoría, como primer criterio
  para las normas sin comisión.
