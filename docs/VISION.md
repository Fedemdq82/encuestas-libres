# Lupa Ciudadana: misión, visión y principios

Este documento reúne lo que define a Lupa Ciudadana (antes Encuestas Libres). Las decisiones técnicas
(ingesta, clasificación, prototipo) se toman a partir de acá. Si una decisión
choca con un principio, gana el principio o se discute y se cambia este
documento.

## Misión

Acercar al pueblo toda la discusión política, para democratizar las
decisiones. Cada norma y cada proyecto, de cualquier nivel de gobierno
(nacional, provincial, municipal o comunal), se presenta de forma clara,
imparcial y verificable contra la fuente oficial. Cada ciudadano puede
informarse, opinar y ejercer control ciudadano, transformando esa opinión en
peso real sobre lo que se decide.

Para lograrlo, la plataforma traduce los documentos oficiales a un lenguaje
claro e imparcial, siempre verificable contra la fuente. Lo hace desde una
app ágil y amigable, pensada para que la use cualquier persona, aunque tenga
conocimientos informáticos mínimos. Primero muestra lo esencial, sin abrumar,
y deja el detalle a mano para quien quiera profundizar. Antes de votar, unas
pocas preguntas, breves pero exigentes, le permiten a cada persona mostrar
cuánto conoce del tema, y ese dato acompaña su voto.

## Visión

Ser la voz del pueblo libre: un espacio donde la ciudadanía se expresa con
identidad validada y, con la información a la vista, ejerce un control
constante sobre sus representantes.

Imaginamos un país donde la opinión pública informada llega en cada etapa del
proceso legislativo, desde que un proyecto ingresa hasta después de que se
vota, y funciona como contrapeso real de lo que discute la política. En ese
país, cualquier persona puede ver cómo votó cada legislador, compararlo con lo
que prometió en campaña y evaluar su desempeño. La plataforma pone los
documentos lado a lado y registra lo que la gente opina; el juicio sobre cada
representante es siempre de la ciudadanía, nunca de la app.

## Principios

### 1. Imparcialidad verificable

Ningún modelo ni redactor es neutral por sí mismo: la imparcialidad se
construye con reglas que cualquiera puede revisar.

- La IA resume y no opina. Cada afirmación de una ficha lleva una cita
  textual del documento oficial, y el código verifica que la cita exista.
- Se evita el lenguaje valorativo y se presentan los argumentos de todas las
  partes con la misma extensión. Una auditoría automática y una revisión
  humana desde posturas opuestas controlan cada ficha antes de publicarla.
- Los prompts que recibe la IA son públicos y versionados. La IA redacta
  borradores; nunca decide qué se publica.
- Las encuestas, las preguntas de voto y sus opciones siguen exactamente el
  mismo criterio: redacción neutral, opciones equilibradas, orden aleatorio y
  publicación del banco de preguntas al cerrar cada asunto.
- La plataforma no declara por su cuenta que un voto contradice una promesa
  electoral. Muestra lado a lado el voto y el texto citado de la plataforma
  del partido, y son las personas quienes opinan si hay contradicción.

**Circuito de control de fichas.** Cada ficha pasa por tres capas, de la más
barata a la más cara, y la app muestra en qué punto está:

1. **Script:** cada cita aparece tal cual en el documento oficial
   descargado. Si una falla, la ficha no se publica (`python -m piloto`).
2. **LLM auditor:** un segundo modelo, que no escribió la ficha, busca
   afirmaciones sin respaldo, lenguaje valorativo, desequilibrios y omisiones
   (`ingesta/auditar.py`). Se prevé sumar un auditor de otro proveedor.
3. **Revisión humana:** al menos dos personas de posturas distintas aprueban
   la ficha. Mientras no lo hacen, la ficha dice "falta revisión humana".
   Quienes revisan fichas no son los mismos expertos que aportan argumentos
   sobre esa norma, para que nadie pueda decir que la ficha se inclina hacia
   su postura. Cualquier persona puede marcar un error, y cada corrección
   queda pública: qué cambió, cuándo y quién la aprobó.

**Tres tipos de control de los requisitos legales.** El catálogo legal
clasifica cada regla según quién puede verificarla, y la app muestra el tipo
junto a cada resultado para no confundir una verificación con una opinión:

- **Automático (script):** datos que están o no están y números que se
  comparan. Por ejemplo, publicación en el Boletín Oficial, plazo de
  reglamentación vencido, mayoría alcanzada en la votación o presencia del
  informe de impacto fiscal.
- **Asistido (LLM + script):** el LLM encuentra y cita el artículo y el
  script comprueba la cita. Por ejemplo, si autoriza un gasto nuevo, si nombra
  la fuente de financiamiento o qué ley modifica. Un "no lo dice" lo
  confirma una persona, porque el LLM puede no encontrar algo que sí está.
- **Humano (criterio experto):** lo que admite interpretación. Por ejemplo,
  si la fuente de financiamiento alcanza, si hay un choque constitucional o si
  la urgencia de un decreto está justificada. Lo firman expertos
  identificados de posturas distintas.

### 2. Fuentes oficiales y verificables

- Todo sale de fuentes públicas oficiales: boletines oficiales, cámaras
  legislativas, concejos deliberantes y portales de datos abiertos, más
  expertos identificados de posturas distintas para los argumentos.
- Se guarda el documento original con su huella (hash), para que cualquiera
  pueda comprobar que no fue alterado.
- No se fuerzan bloqueos de los sitios ni se suplanta la identidad del
  navegador. Si un sitio solo acepta conexiones desde Argentina, la descarga
  corre desde una máquina en Argentina.

### 3. Toda la discusión política, ordenada por categoría e importancia

- Se cubren todos los niveles: nacional, provincial, municipal y comunal.
- Se puede votar cualquier decisión que se formule como pregunta concreta:
  normas vigentes, proyectos en trámite, consultas públicas oficiales, temas
  de agenda sin proyecto todavía y propuestas ciudadanas con apoyos validados.
- Cada publicación se clasifica por categoría temática y por importancia, para
  que lo relevante no quede perdido entre miles de normas de rutina. Las
  categorías ("separadores") se definen mirando primero la historia real de
  los últimos años (ver `historico/`).

### 4. Una persona, un voto, en lo que le corresponde

- La identidad se valida con DNI y biometría con prueba de vida. No se
  guardan la selfie ni la foto del DNI después de validar.
- El domicilio del DNI define en qué asuntos se puede votar: quien vive en
  Buenos Aires vota sobre lo nacional y lo bonaerense, pero no sobre la
  legislación de Mendoza. Cualquiera puede leer todo; la restricción es solo
  para votar.
- Cada persona recibe un token por asunto, y el voto no se puede vincular con
  su identidad. El voto es anónimo pero tokenizado: la identidad validada
  solo sirve para emitir el token, y el comprobante que recibe la persona es
  ese token, sin nombre ni DNI. Con él puede buscar su voto en el registro
  público y comprobar que se contó; nadie más, ni la plataforma, puede saber
  qué votó. El registro de votos es público, recontable y se sella a diario.
- "Quién votó qué" se refiere solo a los representantes, cuyo voto es
  público. El voto ciudadano es siempre secreto.

### 5. Votar informado, sin excluir

- Antes de votar, cada persona completa una encuesta breve que mide si
  entiende lo que vota, si sabe lo que sabe y si conoce los argumentos de
  ambos lados (sesgo).
- El cuestionario es el mismo para todos, sin excepciones, tampoco para los
  expertos acreditados. Las preguntas tienen dificultad escalonada: las
  primeras las puede responder cualquier ciudadano que leyó la ficha, y las
  últimas exigen la minuciosidad necesaria para distinguir a quien domina el
  tema y sus pormenores.
- El cuestionario es adaptativo. Quien responde bien las primeras avanza
  hacia las más minuciosas; quien falla las más fáciles no sigue a las
  profundas, su cuestionario se acorta y su índice queda en la banda que le
  corresponde. Así nadie se frustra con preguntas fuera de su alcance, y el
  índice alto queda reservado para quien demostró dominar el tema.
- En ningún caso un mal resultado impide votar: el voto se emite igual, vale
  uno y lleva su índice.
- El resultado es un índice de instrucción de 0 a 100 que acompaña a cada
  voto, calculado con una fórmula pública y versionada.
- El voto sigue valiendo uno. Los resultados se muestran segmentados por
  nivel de instrucción, no ponderados, para que se vea la diferencia entre la
  opinión general y la opinión informada sin dejar a nadie afuera.
- Los resultados parciales no se muestran mientras la consulta está abierta,
  para que nadie vote influido por lo que vota la mayoría. Se publican al
  cierre, junto con el resultado de la votación oficial, lado a lado.

### 6. Para todos por igual: simple, accesible y sin abrumar

La app tiene que poder usarla cualquier persona, sin sentirse abrumada. Da
lo mismo que sepa poco o mucho de tecnología o de política, que viva en la
calle o tenga una fortuna: todos tienen el mismo derecho y el mismo peso de
voto.

- **Una persona, un voto.** El índice de instrucción informa y segmenta los
  resultados, pero nunca pondera: el voto de quien recién se informa vale lo
  mismo que el de un especialista. Ningún aporte económico, cargo ni
  antigüedad en la plataforma da ventajas al votar.
- **Gratuita.** Informarse, opinar y votar no cuesta nada, ni ahora ni en el
  futuro.
- **Simple.** Pocos pasos, lenguaje cotidiano y lectura fácil: frases cortas,
  sin tecnicismos y con un glosario a mano cuando un término legal es
  inevitable.
- **Por capas.** Primero lo esencial en pocas líneas (qué cambia, a quién
  afecta, qué se vota); el detalle, los argumentos y el texto oficial completo
  quedan a un toque para quien quiera profundizar.
- **Preguntas concisas y profundas.** La encuesta es breve, pero lo bastante
  exigente para evaluar si la persona conoce el tema y sus pormenores, no
  solo el titular.
- **Inclusión digital.** Funciona en celulares básicos y con poca
  conectividad: páginas livianas, poco consumo de datos y lectura sin
  conexión de las fichas ya descargadas.
- **Accesible.** Se respetan pautas de accesibilidad web (contraste, tamaño
  de letra, lectores de pantalla), para que nadie quede afuera por una
  discapacidad. Para personas ciegas: compatibilidad con TalkBack y
  VoiceOver, botón "Escuchar" en fichas y preguntas, respuesta por voz y
  una prueba de vida guiada por voz, con alternativa asistida (presencial o
  por videollamada).

### 7. La opinión tiene que llegar a tiempo

El momento en que se consulta importa tanto como la pregunta. Cada asunto se
consulta en tres etapas:

1. **Ingreso.** El proyecto toma estado parlamentario o la norma se publica.
2. **Antes del debate.** El proyecto tiene dictamen de comisión o entra en el
   orden del día de una sesión. Es la etapa en la que la opinión pública
   todavía puede influir, y la más importante.
3. **Después de la votación.** Se publica cómo votó cada representante y se
   abre la consulta sobre ese voto, con la plataforma electoral al lado.

El histórico de Diputados muestra por qué: desde 2021 solo una fracción muy
chica de los proyectos de ley llega a sancionarse, y entre la presentación y
la sanción pasan en mediana unos 300 días. Consultar solo al ingreso no
alcanza.

### 8. El costo a la vista

Un proyecto que suma gasto parece gratis si nadie dice cuánto cuesta, y el
costo suele subestimarse. Por eso:

- Cada ficha de un proyecto con impacto fiscal muestra, dentro de lo
  esencial, cuánto cuesta por año y cuánto representa por habitante, con
  el cálculo y la fuente oficial a la vista. Si no hay estimación oficial,
  la ficha lo dice en vez de inventar un número.
- La ficha muestra de dónde sale la plata, entre las fuentes posibles:
  impuesto o tasa nueva, deuda, recorte o reasignación de otra partida, o
  derogación o compensación con otra norma. Si el proyecto no indica
  ninguna, la ficha lo señala y cita la norma que lo exige en esa
  jurisdicción: art. 38 de la Ley 24.156 en Nación y art. 52 de la Ley 6970
  en Tucumán. Donde no haya una norma así, se muestra el dato sin citar
  ley. La plataforma no califica el proyecto.
- La partida que cita un proyecto se verifica contra el presupuesto oficial
  vigente: si existe, cuánto tiene asignado y cuánto lleva ejecutado, con la
  fecha del dato. Si no aparece, se dice "No encontramos esta partida en el
  presupuesto oficial".
- El cuestionario incluye una pregunta sobre el costo entre las fáciles, y
  el costo se recuerda en la pantalla de voto. En los proyectos con gasto se
  agrega la opción "Apoyo, pero exijo que aclare de dónde sale la plata".

### 9. Sostenibilidad, independencia y transparencia de costos

- Procesar la información a diario con IA tiene un costo. Mientras el
  proyecto es un piloto, se usa la suscripción de Claude del fundador. Cuando
  exista una asociación civil, el costo lo asume la organización con una clave
  propia, y se publica cuánto cuesta.
- No se acepta financiamiento de partidos, candidatos ni gobiernos en
  ejercicio, y ningún financiador supera un tope del presupuesto anual.
- El código es abierto y los datos descargados quedan en el repositorio.

### 10. Opinión experta calificada, abierta a todas las posturas

La plataforma articula una red de expertos y organizaciones no
gubernamentales homologadas que aportan opinión calificada y reconocida.

- **Quiénes.** Cualquier profesional que quiera registrarse como consultor en
  los temas de su especialidad: abogados, ingenieros, investigadores,
  licenciados y graduados de todas las ramas. También ONG, colegios
  profesionales y universidades.
- **Qué acreditan.**
  - Título universitario, verificable en el Registro Público de Graduados
    Universitarios del SIU (Resolución 3723/2017 del Ministerio de
    Educación), o matrícula vigente en el colegio profesional.
  - Certificado de antecedentes penales del Registro Nacional de
    Reincidencia.
  - Declaración pública de conflictos de interés: afiliación partidaria,
    cargos públicos actuales o pasados y fuentes de financiamiento
    relacionadas con el tema.
- **Qué hacen.** Nuclean consultas sobre los temas de su especialidad,
  redactan argumentos para las fichas y elevan propuestas de corrección a
  normas y proyectos.
- **Cómo se preserva la imparcialidad.**
  - El registro está abierto a todas las posturas, con los mismos requisitos
    para todos.
  - Las declaraciones de conflictos de interés son públicas.
  - La opinión experta se muestra al lado de la ciudadana, nunca la pondera:
    el voto de un experto vale uno, igual que el de cualquier persona.
  - El voto de un experto acreditado en el tema lleva la etiqueta "experto
    acreditado", para que los resultados puedan mostrarse también separados
    por esa marca. La etiqueta no lo exime del cuestionario: responde las
    mismas preguntas que cualquier persona y su voto lleva, además, su
    propio índice de instrucción.
  - Cada propuesta de corrección se publica con su autor, su acreditación y
    sus fuentes, y la ciudadanía puede opinar sobre ella como sobre cualquier
    otro asunto.
- **Propuestas ciudadanas y paneles con plazos.**
  - Cualquier persona puede proponer un cambio sobre un artículo concreto,
    solo en los asuntos que puede votar por su domicilio. Las propuestas se
    abren cuando el proyecto ingresa, porque en Tucumán una cuarta parte se
    vota dentro de los 3 días del dictamen.
  - Las que reúnen un mínimo de apoyos pasan a un panel plural sorteado
    entre expertos acreditados del tema. El panel dictamina si la propuesta
    es viable, no si es buena, y la redacta en lenguaje normativo. Si no hay
    acuerdo, se publican los dos dictámenes.
  - El panel tiene un plazo (72 horas en el piloto). Su cumplimiento se mide
    con datos objetivos y es público, con el descargo del panel. Quien no
    responde a tiempo queda marcado en su perfil y sale del sorteo por 6
    meses.
  - Las propuestas viables se votan como una opción más y se envían a la
    comisión antes de que firme su dictamen.
- **Datos de acreditación.** Se tratan según la Ley 25.326: consentimiento
  informado, finalidad declarada y minimización. Los antecedentes penales
  merecen un cuidado especial, porque el art. 7 de esa ley reserva su
  tratamiento a las autoridades públicas competentes. Por eso la plataforma
  no guarda el certificado: lo verifica, registra solo que fue presentado y
  su fecha, y lo descarta. El criterio final se confirma con asesoramiento
  legal antes de abrir el registro.

## Alcance

**Sí hace:**

- Una app simple y accesible, con fichas cortas en lenguaje simple y el
  detalle disponible para quien lo pida.
- Ingesta diaria de fuentes oficiales y fichas en lenguaje simple con citas.
- Red de expertos y ONG acreditadas que nuclean consultas y elevan
  propuestas de corrección, publicadas con autor.
- Encuesta previa e índice de instrucción por asunto.
- Voto único, privado y auditable, según la jurisdicción del domicilio.
- Consulta en las tres etapas de cada proyecto.
- Resultados segmentados por nivel de instrucción y comparados con el voto
  nominal de cada representante.

**No hace:**

- No reemplaza elecciones ni tiene valor vinculante.
- No presenta sus resultados como una encuesta representativa de toda la
  población.
- No pregunta afiliación ni voto partidario.
- No decide por la gente si un representante contradijo su plataforma:
  muestra los textos y cuenta opiniones.

## Hoja de ruta por etapas

El proyecto avanza en etapas. Al principio informa; con el tiempo busca ser
parte de cómo se toman las decisiones. Cada etapa se apoya en la credibilidad
que haya ganado la anterior.

### Etapa 1: informar

Fichas claras de cada asunto, encuesta previa, opinión y voto. El objetivo es
ganar masa crítica de usuarios validados y, sobre todo, credibilidad: que
personas de posturas distintas confíen en la imparcialidad de la plataforma.

### Etapa 2: hacer llegar la opinión

- Enviar los resultados de cada asunto, separados por jurisdicción y por
  nivel de instrucción, a los legisladores y a las comisiones que lo tratan,
  antes de que firmen el dictamen.
- Publicar los datos abiertos para que la prensa, las universidades y las
  organizaciones civiles los usen y los citen.

### Etapa 3: usar los canales formales que ya existen

La plataforma puede ayudar a la ciudadanía a usar los mecanismos de
participación previstos por la ley, sin reemplazarlos:

- **Iniciativa popular** (art. 39 de la Constitución Nacional, Ley 24.747).
  Un proyecto de ley que reúne firmas del 1,5 % del padrón nacional,
  distribuidas en al menos seis distritos, obliga al Congreso a tratarlo. No
  puede versar sobre reforma constitucional, tratados internacionales,
  tributos, presupuesto ni materia penal. En 2026 la Cámara Nacional Electoral
  habilitó una prueba piloto de firma electrónica, complementaria al papel.
- **Consulta popular** (art. 40, Ley 25.432). La convocan el Congreso
  (vinculante, con voto obligatorio) o el Congreso o el Poder Ejecutivo (no
  vinculante, con voto optativo). La plataforma no puede convocarla, pero sí
  mostrar qué temas tienen apoyo suficiente para pedirla.
- **Audiencias públicas y elaboración participativa de normas** (Decreto
  1172/2003, anexos I y V). Permiten opinar sobre reglamentos del Poder
  Ejecutivo nacional antes de dictarlos. La plataforma puede avisar cuándo se
  abren y facilitar el envío de comentarios.
- **Banca del vecino** y mecanismos similares en los Concejos Deliberantes,
  donde el reglamento de cada concejo los prevé.

### Etapa 4: integración institucional

Convenios con una Legislatura o un Concejo Deliberante para que la opinión
de la plataforma se incorpore formalmente al trámite, por ejemplo como
informe obligatorio de consulta antes del dictamen. El primer candidato es
Tucumán, la jurisdicción piloto.

## Riesgos y resguardos

Un proyecto que da a la ciudadanía herramientas para controlar a sus
representantes va a incomodar a parte de la política tradicional. Puede haber
intentos de desacreditarlo, de capturarlo o de bloquearlo. La mejor defensa
es que no haya de dónde agarrarse:

- **Apartidismo estricto.** Ni el proyecto ni su equipo apoyan partidos ni
  candidatos. Las reglas de imparcialidad aplican a todos por igual.
- **Código y metodología abiertos.** Cualquiera puede revisar cómo se arman
  las fichas, las preguntas y el índice, y recontar los votos.
- **Financiamiento independiente.** Sin dinero de partidos, candidatos ni
  gobiernos en ejercicio, con un tope por financiador y cuentas públicas.
- **Solo datos oficiales.** Todo lo que se muestra sale de documentos
  oficiales citados. Así se discuten los datos, no la plataforma.
- **Complemento, no reemplazo.** La plataforma se presenta como una
  herramienta que fortalece la democracia representativa, no como algo que
  la sustituye. Los representantes siguen decidiendo; la ciudadanía opina
  mejor informada y a tiempo.
- **Aliados de distintos sectores.** Universidades, organizaciones de
  transparencia y legisladores de distintos bloques que avalen la
  metodología. Un apoyo plural protege de la acusación de parcialidad.
- **Solidez legal.** Cumplimiento estricto de la Ley 25.326 de protección de
  datos personales: consentimiento informado, base inscripta, minimización de
  datos y votos que no se pueden vincular con la identidad.
- **Resiliencia técnica.** Copias del código y de los datos en más de un
  lugar, protección ante ataques de denegación de servicio y ante cuentas
  falsas, y un registro de votos sellado que no se puede reescribir.

## Piloto

La primera jurisdicción local es San Miguel de Tucumán: Boletín Oficial de la
Provincia, Legislatura de Tucumán y Concejo Deliberante de la capital, además
de las fuentes nacionales.

## Más detalle

- Diseño completo (identidad, índice, voto, costos y riesgos):
  [Concepto y arquitectura (documento hecho con el nombre anterior, Encuestas Libres)](https://claude.ai/artifact/9J9zMqgEx2htN6HFo4c42t).
- Ingesta de fuentes oficiales: [INGESTA.md](INGESTA.md).
- Boceto clickeable de las pantallas (mobile, datos de ejemplo):
  [Boceto de pantallas (versión con el nombre anterior)](https://claude.ai/artifact/NzxAVWx7STR9MYW7DzCqqP).
