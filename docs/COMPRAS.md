# Auditoría ciudadana de compras públicas

Qué es, de dónde salen los datos, cómo se comparan los precios y qué controla
cada paso. Prototipo con datos reales de Tucumán (diciembre de 2026).

## La idea en una frase

Tomar lo que pagó el Estado por cada cosa (precio por unidad), ponerlo al lado
de una referencia y mostrar cuánto se aparta, con cada número citado de la
página oficial. No decimos "sobreprecio": decimos "X % por encima de la
referencia" y mostramos las dos fuentes. Las conclusiones las saca cada
persona (VISION.md, principio 1).

Sirve hacia adelante (compras nuevas) y hacia atrás: mirar las compras de una
gestión ya terminada es una "autopsia" de costos sin sesgo, siempre que se
cumplan las reglas de la sección "Comparar gestiones" de abajo.

## Compras actuales (lo primero que se ve)

Qué se está contratando ahora, a quién y por cuánto. La fuente es el
**Boletín Oficial**: los decretos de adjudicación traen organismo,
procedimiento, objeto, adjudicatario y monto, y a veces cantidades o precios
por unidad. El portal o el pliego se usan después, solo para las compras
grandes.

Tucumán, búsqueda del 9/12/2026 (avisos oficiales del 1/1 al 9/12/2026, textos
"Adjudicación de la Licitación", "adjudícase" y "adjudicase"):

- 20 decretos de adjudicación: 18 en pesos ($ 1.488 millones) y 2 en dólares.
  Las 7 más grandes suman el 80 %: alquiler para la Secretaría de Trabajo
  ($ 481 M, 4 años), iluminación de la fachada de Casa de Gobierno ($ 201 M),
  custodia de archivos de Economía ($ 169 M), mobiliario escolar ($ 162 M),
  limpieza de Comunicación Pública ($ 100 M), sitio web oficial ($ 66 M) y
  8.000 resmas A4 de Rentas ($ 47,7 M, $ 5.967 por resma).
- Cada monto tiene su cita textual y se comprobó que esté tal cual en el
  aviso. Los datos están en `datos/compras/tucuman/boletin_adjudicaciones.yaml`
  y la app los lee de `docs/app/datos/compras_actuales.json`
  (`python -m compras`).
- **No encontrado**: ninguna de las 23 compras que suman el 80 % del
  presupuesto oficial publicado en el portal 2026 tiene decreto de
  adjudicación en el Boletín. Por ejemplo, las dos licitaciones de leche en
  polvo de Desarrollo Social suman $ 3.272 millones de presupuesto, más del
  doble de todo lo adjudicado que sí está publicado. Lo más probable es que se
  adjudiquen por resolución ministerial, que no siempre se publica. Para esas
  queda el pedido de acceso a la información pública.

El Boletín publica en todas las jurisdicciones, pero no publica todo: depende
de qué norma adjudica (decreto, resolución, disposición) y de cada provincia o
municipio.

## En qué se va la plata: rubros de la vida diaria

Cada compra cae en uno de 13 rubros que entiende cualquiera: comida y agua,
remedios y salud, escuelas, policía, obras, autos y combustible, limpieza,
oficina y computadoras, ropa, campo, alquileres, actos y prensa, equipos (o
"otras"). La app suma la plata adjudicada por rubro y, si tocás uno, muestra
solo esas compras.

Todo lo hace un script sin IA, con reglas públicas en
`config/rubros_compras.yaml` (código: `compras/rubros.py`):

1. Si el portal de compras trae el **rubro oficial** (lo pone el propio
   Estado: "MEDICAMENTOS", "ALQUILER DE VEHICULOS"…), se traduce y listo.
2. Si no (avisos del Boletín Oficial), se buscan **palabras** del objeto. El
   orden importa: primero lo que dice qué se compra y al final lo que dice
   para quién, así "repuestos para móviles policiales" queda en autos.
3. Si nada coincide, "otras compras".

**Cómo se midió.** El 12/12/2026 se leyeron 4.210 compras del portal de
Tucumán (2020-2026), y 3.820 de ellas traen un rubro oficial traducible.
Contra ese rubro, las palabras encuentran rubro en el 76 % de los casos y,
cuando lo ponen, aciertan el 93 %.

**Autoaprendizaje.** El motor de los domingos (`python -m aprendizaje
repasar`, docs/APRENDIZAJE.md) usa las compras con rubro oficial como
ejemplos: mide cómo andan las palabras, propone palabras nuevas y aplica las
seguras en un PR para revisar. El listado lo baja `python -m compras listado`
desde el runner en Argentina. La IA es opcional y solo puede proponer
cambios a las reglas, nunca poner el rubro de una compra a mano.

## Cómo se ordena para no abrumar

La desagregación posible es casi infinita (cada renglón de cada compra de cada
organismo de cada nivel). Para que se entienda, la información se ordena igual
en cualquier jurisdicción:

**Primero lo grande (filtro de Pareto).** Se audita en detalle el grupo de
compras más grandes que suma el 80 % del monto adjudicado. El resto queda
listado con su fuente, sin análisis.

**Tres niveles:**

1. **Organismo.** Tres números por organismo:
   - *Adjudicado frente a presupuesto oficial* (en %). El presupuesto se arma
     antes de licitar; con inflación alta lo adjudicado puede superarlo sin que
     eso diga nada de la compra, por eso se muestra compra por compra.
   - *Desvío típico del precio por unidad*: mediana de los desvíos de los ítems
     con comparabilidad alta, por inflación y en dólares.
   - *Cobertura de datos*: cuántas compras e ítems hay. Un número sin cobertura
     no se lee.
2. **Rubro.** Bienes, obras y servicios, cada uno con su método (sección 3 y
   "Obras y servicios" más abajo).
3. **Renglón.** Cada ítem con la cita del documento oficial, solo cuando la
   persona lo abre.

## 1. De dónde salen las compras con precio unitario

| Nivel | Fuente | ¿Trae precio por renglón? | Estado |
|---|---|---|---|
| Provincia de Tucumán | [Portal de Compras Públicas](https://compras.tucuman.gov.ar), página "Ver datos de adjudicación" de cada compra | **Sí**: descripción, cantidad, monto y proveedor por renglón | **En uso.** 313 compras adjudicadas listadas; 284 con montos. Casi todas de 2009 a 2015; 8 de 2022 y 2 de 2023. Las compras de 2026 aparecen sin datos de adjudicación |
| Provincia de Tucumán | Pliegos del mismo portal (`/aplicacion/a_pdf/LicitacionID.pdf`) | Cantidad y descripción; a veces presupuesto oficial total. Sin precio por renglón en los que vimos | Sirve para completar datos que faltan (por ejemplo, cuántas resmas trae una caja) |
| Nación | COMPR.AR, datos abiertos en datos.gob.ar ("Sistema de Contrataciones Electrónicas") | No: según los proyectos que lo usan, trae el monto total de cada orden de compra, no los renglones. Hay que verificarlo directamente (desde la nube no pudimos abrir datos.gob.ar) | Pendiente |
| Nación | COMPR.AR, página pública de cada proceso (acta de apertura, cuadro comparativo, dictamen) | Sí, renglón por renglón | Pendiente: no es una API; hay que leerla proceso por proceso |
| Nación | CONTRAT.AR (obra pública) | Ofertas y contratos; los cómputos y precios unitarios están en los PDF del pliego y la oferta | Pendiente. Acá el LLM sirve para leer planillas de cómputo |
| Nación | Boletín Oficial, tercera sección | Casi nunca: en una edición de 2019 encontramos un solo aviso con precio por renglón | No conviene como fuente principal |
| Municipios | Avisos del Boletín de Tucumán (la ingesta ya los lee) | Llamados a licitación; precios casi nunca | Sirve para saber qué se licitó y buscar el expediente |
| Otras provincias | Mendoza publica en formato OCDS (estándar internacional de contrataciones abiertas): 158.802 renglones adjudicados 2023-2026 | Sí | Candidata para la etapa siguiente |

## 2. Referencias de precio

| Referencia | Qué es | Pública | Uso |
|---|---|---|---|
| Otras compras públicas del mismo ítem | La misma cosa comprada por otro organismo o por el mismo en otra fecha | Sí | **Referencia principal**, sobre todo si es de la misma época |
| Precios testigo de la SIGEN (Res. SIGEN 36/2017) | Valor de mercado que la SIGEN informa al organismo antes de adjudicar (compras nacionales de 4.000 módulos o más). Si la oferta supera el precio testigo en más del 10 %, hay que pedir mejora o fundamentar | **No**: el informe va al expediente y sus fuentes son reservadas | Se puede pedir por acceso a la información pública. El umbral del 10 % es una buena vara para explicar la escala |
| Precios testigo de Río Negro | La Subsecretaría de Compras publica cada mes listas de precios testigo por rubro (alimentos, limpieza, librería), sacadas de sus órdenes de compra | Sí, en PDF | Referencia externa para compras de 2024-2026 |
| IPC del INDEC | Índice de precios al consumidor, mensual, por región | Sí, CSV | Ajuste por inflación de bienes y servicios comunes |
| Índice del Costo de la Construcción (INDEC) y Cámara Argentina de la Construcción | Costo de construir: materiales, mano de obra, gastos generales; el INDEC lo publica también por ítem de obra | Sí, CSV | Ajuste para obra pública; los ítems de obra permiten comparar más fino |
| Dólar oficial del BCRA (Com. A 3500) | Tipo de cambio de referencia diario | Sí, API | Segunda vista del ajuste |
| Precios mayoristas (IPIM, INDEC) | Precios al por mayor | Sí | Para insumos industriales y materiales |

## Obras y servicios

- **Obras.** No se compara "la obra" sino cada ítem del cómputo (m³ de
  hormigón, m² de pavimento, ml de cañería) frente a obras parecidas, ajustado
  por el Índice del Costo de la Construcción del INDEC por ítem de obra. Además,
  indicadores del propio expediente: adjudicado frente a presupuesto oficial,
  adicionales y ampliaciones, redeterminaciones de precio y plazo real frente a
  plazo contratado. Los cómputos vienen en PDF o planillas: el LLM extrae y
  cita, el script verifica.
- **Servicios** (limpieza, seguridad, mantenimiento). El precio depende de
  horas, personal y alcance. La referencia es el costo reconstruido con el
  convenio colectivo del rubro más cargas sociales, comparado por hora o por
  m². Es control humano.

## 3. Cómo se calcula

1. **Precio por unidad** = monto del renglón ÷ cantidad. Si se compró por
   cajas y la fuente dice cuántas unidades trae la caja ("CAJAS X 1000"), se
   divide también por eso. Si no lo dice, el ítem **no se compara** y se
   muestra con el motivo.
2. **Mismo ítem.** Dos renglones se comparan solo si describen lo mismo. Las
   equivalencias quedan escritas en
   [`config/compras_equivalencias.yaml`](../config/compras_equivalencias.yaml)
   con un grado de comparabilidad (alta, media, baja), quién las propuso y si
   ya las revisó una persona.
3. **Tres vistas, siempre juntas** (nunca se elige una):
   - **Misma época:** mediana de otras compras públicas del mismo ítem con
     menos de 90 días de diferencia. No necesita ajuste; es la más justa.
     Si no hay, dice "no encontrada".
   - **Por inflación:** precio anterior × (IPC del mes nuevo ÷ IPC del mes
     anterior), con la región del IPC del organismo (Tucumán = Noroeste). El
     mes es el de la **fecha de adjudicación**.
   - **En dólares oficiales:** cada precio dividido por el dólar A 3500 del
     día de adjudicación (o del último día hábil anterior). En 2022-2023 había
     restricciones cambiarias: el dólar oficial subió menos que los precios,
     así que esta vista da desvíos más altos que la de inflación. Por eso no
     reemplaza a la otra.
4. **Desvío** = precio actual ÷ referencia − 1, en %. Si una vista da por
   encima y otra por debajo, se avisa que "las vistas no coinciden".
5. **Verificación.** Antes de escribir el resultado, el script comprueba que la
   descripción, el proveedor, la cantidad y el monto citados aparezcan tal
   cual en la página oficial guardada. Si uno no aparece, no se publica nada.

## 4. Qué tipo de control es cada paso

Con el mismo criterio de VISION.md (automático, asistido, humano):

| Paso | Control | Por qué |
|---|---|---|
| Descargar la página de la compra y guardar su huella | Automático | Es un archivo que está o no está |
| Leer renglón, cantidad, monto y proveedor del portal de Tucumán | Automático | El portal los publica en una tabla ordenada |
| Leer esos datos de un PDF (pliego, acta, cuadro comparativo, planilla de cómputo) | Asistido | El LLM extrae y cita; el script comprueba que la cita esté en el PDF |
| Calcular precio por unidad y desvíos | Automático | Son cuentas |
| Decidir que dos renglones son el mismo ítem | Asistido + humano | El LLM propone y dice por qué; una persona confirma. Un "no es el mismo" o un "falta un dato" también lo confirma una persona |
| Explicar un desvío (otra calidad, urgencia, flete, financiación) | Humano | Requiere mirar el expediente; lo firman personas identificadas |

## 5. Cuánta IA usa

Poco. El portal de Tucumán se lee sin IA. El LLM entra en dos lugares: leer
PDFs desordenados y proponer equivalencias de ítems. Las equivalencias se
proponen una vez por ítem nuevo, no en cada corrida: con un catálogo de unos
cientos de ítems de librería, limpieza o repuestos, son cientos de llamadas
cortas por única vez y después solo las de ítems nuevos.

## 6. Comparar gestiones ("autopsia" de costos)

Mirar hacia atrás sirve como indicador imparcial si se cuidan cuatro cosas:

1. **Atribución por fecha de adjudicación.** Cada compra cuenta para la gestión
   que estaba en funciones el día que se adjudicó.
2. **Índice oficial y apropiado.** IPC para bienes y servicios comunes; Costo
   de la Construcción para obra. Siempre con la vista en dólares al lado.
3. **Solo ítems equivalentes y con un mínimo de casos.** Un promedio por gestión
   necesita varios ítems con comparabilidad alta; con pocos casos se muestran
   los casos, no un promedio.
4. **Mostrar la cobertura.** El portal de Tucumán tiene muchas compras de
   2009-2015 y casi ninguna después. Un hueco de datos no es buena ni mala
   gestión: se muestra como hueco.

Se presenta como "desvío del precio unitario frente a la referencia", sin
rankings ni calificaciones.

## 7. Lo que muestra el prototipo

La Dirección de Recursos Hídricos (Secretaría de Medio Ambiente de Tucumán)
compró librería dos veces:
[Licitación Pública 01/2022](https://compras.tucuman.gov.ar/aplicacion/detalle_adjudicados.php?id_compra=5747)
(adjudicada el 5/10/2022, 46 renglones) y
[Licitación Pública 02/2023](https://compras.tucuman.gov.ar/aplicacion/detalle_adjudicados.php?id_compra=6720)
(adjudicada el 8/11/2023, 30 renglones). Se compararon 20 ítems; 3 no se
pueden comparar porque la fuente no dice cuántas unidades trae cada caja.

- La mayoría de los ítems con comparabilidad alta queda entre −30 % y +27 %
  ajustando por inflación.
- Los desvíos más grandes (tijera, goma, folio, perforadora) son ítems cuya
  descripción no dice tamaño ni material. Antes de leer algo en esos números,
  una persona tiene que mirar el pliego o la orden de compra.
- Presupuesto oficial frente a adjudicado (listado del portal, verificado a
  mano): 2022, $ 1.132.837 frente a $ 1.293.743 (+14,2 %); 2023, $ 1.154.665
  frente a $ 1.527.188 (+32,3 %). El presupuesto se copió del listado de
  compras adjudicadas con la huella de la página de ese día
  (`datos/compras/tucuman/listado.yaml`); el original del listado se guardará
  cuando corra la descarga desde Argentina.

Para regenerar: `python -m compras` (lee lo descargado y escribe
`docs/app/datos/compras.json`). Para bajar más compras, desde una máquina en
Argentina: `python -m compras descargar [id ...]`.

## 8. Próximos pasos

- Bajar las 313 compras del portal y armar el catálogo de ítems (librería,
  neumáticos, filtros, baterías, ropa de trabajo: hay varias compras repetidas
  del mismo organismo).
- Pedir al portal (o por acceso a la información) los datos de adjudicación de
  2016-2026, que hoy no aparecen.
- Sumar COMPR.AR nacional y Mendoza (OCDS) para tener referencias de la misma
  época.
- Obra pública: CONTRAT.AR + Índice del Costo de la Construcción por ítem de
  obra.
