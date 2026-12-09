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
| Legislatura de Tucumán, expedientes | ~49.000 expedientes | Estado, tipo, autores, historial de trámites |

## Tres separadores

Cada publicación lleva tres etiquetas independientes:

1. **Categoría temática.** Es una de 13 categorías, más 2 no temáticas.
2. **Nivel de importancia.** Es la jerarquía del instrumento: ley, decreto o resolución.
3. **Etapa.** Indica en qué punto del trámite está: ingreso, dictamen u orden del día, votación, publicación.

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

Pendiente de completar con los dictámenes, movimientos y votaciones de
Diputados y el historial de trámites de Tucumán.

Primer dato: de los 11.246 proyectos de ley presentados en Diputados desde
2021, 73 llegaron a ser ley. Entre la presentación y la sanción definitiva
pasaron en mediana unos 300 días: 183 días para los del Poder Ejecutivo y
unos 360 para los de legisladores. Consultar solo al ingreso deja la
opinión muy lejos del momento de la decisión.

## Qué cambia en el código

- `config/categorias.yaml`: las categorías pasan a seguir las comisiones.
  Antes eran 17; ahora son 13 temáticas más 2 no temáticas. Se unen
  impuestos con economía, y vivienda con infraestructura.
- `config/comisiones.yaml` (nuevo): comisión → categoría, y comisiones
  transversales.
- `config/organismos.yaml` (nuevo): organismo → categoría, como primer criterio
  para las normas sin comisión.
