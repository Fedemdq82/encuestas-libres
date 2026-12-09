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
- Dato de contexto, sin comparar todavía: según el listado del portal, el
  presupuesto oficial de la compra de 2023 era $ 1.154.665 y la suma de lo
  adjudicado da $ 1.527.188.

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
