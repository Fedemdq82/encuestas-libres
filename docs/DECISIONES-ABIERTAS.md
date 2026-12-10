# Lupa Ciudadana: decisiones abiertas

Temas que salieron de la charla del 9 de diciembre de 2026 y que todavía no
están decididos. La idea es discutirlos entre Federico y el compañero y
cerrarlos de a uno.

Cada tema tiene el problema, las opciones con sus pros y contras, lo que
recomendamos y una casilla de decisión. Cuando se decide un tema, se completa
la casilla en un PR y, si cambia algo de fondo, se actualiza
[VISION.md](VISION.md) o [ROADMAP.md](ROADMAP.md).

Regla de siempre: si una decisión choca con un principio de VISION.md, gana
el principio o se discute y se cambia VISION.md. Por eso cada tema dice cómo
encaja con lo que ya está escrito.

## Qué ya está en la app como provisorio

El 10 de diciembre Federico pidió llevar las recomendaciones a la app del
piloto mientras se confirman con el compañero. Lo provisorio se marca en la
app con el aviso "Versión de prueba" y se puede cambiar o sacar sin perder
nada. La columna "En la app" del resumen dice qué entró.

## Resumen

| # | Tema | Recomendación corta | Decisión | En la app |
|---|---|---|---|---|
| 1 | Base de proyectos presentados para marcar agenda | Cargar todos los proyectos, que el usuario elija temas y que el script descarte lo de trámite | Pendiente | Provisorio: proyectos de ley de Diputados, el Senado y la Legislatura de Tucumán, sin resumen de IA todavía |
| 2 | Cuántos apoyos tiene cada persona para la agenda | Puntos limitados por mes o 3 prioridades por tema | Pendiente | Provisorio: 3 prioridades por tema (opción C) |
| 3 | Costo y financiamiento de lo que se pide | Separar "lo quiero" de "lo quiero y propongo pagarlo así" | Pendiente | Provisorio: los dos tipos de apoyo y el ranking por el segundo. Falta el costo por habitante |
| 4 | Bien común sin tocar el voto | Costo de oportunidad antes de votar, resultados por grupo y premiar consensos | Pendiente | No: necesita datos de costo y grupos |
| 5 | Franjas de edad | Guardar solo la franja, usarla solo para mostrar, voto desde los 16 | Pendiente | Solo "a quién afecta". La franja espera la validación con DNI (E5) |
| 6 | Iniciativa popular | La app como antesala para marcar agenda, sin juntar firmas por ahora | Pendiente | Provisorio: pantalla explicativa con enlace a la Cámara Nacional Electoral |
| 7 | Exposición personal | Nada a título personal: redactar y guardar hasta tener la asociación civil | Pendiente | No aplica a la app: es una regla de trabajo |
| 8 | Que se haga la voluntad de la mayoría | Combinar costo político visible, compromiso público de representantes y canales legales, sin que la app se declare vinculante | Pendiente | No: es una regla de diseño; el costo político visible ya está previsto |

---

## 1. Base de proyectos presentados para marcar agenda

**Problema.** Hoy la app mira sobre todo lo que ya está en debate. Pero la
gente también tendría que poder poner en agenda proyectos que están
presentados y nadie trata. Para eso hace falta la base completa de proyectos
presentados en Nación, en la provincia y en los concejos. El volumen es
grande: el histórico del repo tiene unos 30.000 proyectos en Diputados desde
2021, o sea unos 5.000 por año (unos 1.900 de ley), y unos 1.000 expedientes
por año en la Legislatura de Tucumán (ver [SEPARADORES.md](SEPARADORES.md)).
Mostrarlos todos sería tedioso para el usuario.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Solo lo que está en debate (dictamen u orden del día) | Poco volumen, ya está pensado en SEPARADORES.md | No sirve para marcar agenda: lo que no se trata nunca aparece |
| B. Todos los proyectos, sin filtro | Nada queda afuera | Miles por año; el usuario se pierde y se cansa |
| C. Todos los proyectos, filtrados: el script descarta lo de trámite, el LLM clasifica y resume, y el usuario elige los temas que le interesan | Nada importante queda afuera y cada persona ve pocos por semana | Más trabajo de ingesta y de clasificación; hay que controlar que el filtro no esconda cosas |

**Recomendación: C.**

- El script descarta lo de trámite y lo ceremonial (declaraciones de
  interés, beneplácitos, homenajes, días conmemorativos). Ya está previsto en
  el separador "ceremonial" de SEPARADORES.md. Lo descartado queda en el
  archivo y se puede buscar; solo no se le pide opinión.
- El LLM clasifica por tema y arma un resumen corto con citas, con las
  mismas reglas que las fichas (principio 1 de VISION.md).
- El usuario elige al registrarse 3 a 5 temas que le interesan (salud,
  educación, jubilaciones, seguridad, etc.) y ve primero lo de esos temas.
- Los proyectos sin debate tienen una ficha más liviana: qué propone, quién
  lo firmó, cuándo entró y en qué comisión está parado. La ficha completa,
  con revisión humana, se hace cuando el proyecto junta apoyos (tema 2) o
  entra en debate.
- Empezar por Diputados y la Legislatura de Tucumán, que ya están en la
  ingesta. El Senado y el Concejo de San Miguel de Tucumán, después.

**En la app (provisorio).** Pantalla "Agenda ciudadana" con los proyectos de
ley presentados desde el 1 de junio de 2026 en Diputados, el Senado y la
Legislatura de Tucumán que siguen sin votarse (1.025 al sumar el Senado). Salen del histórico
oficial (`historico/`) con `python -m piloto.agenda`. El tema sale de la
comisión, como en SEPARADORES.md. Los ceremoniales y de rutina se descartan
con una lista pública de palabras (`config/agenda.yaml`). La persona elige de
1 a 5 temas y puede filtrar por Tucumán o Nación y buscar. Todavía no hay
resumen hecho por IA: se muestra el título oficial y los datos del
expediente.

**Cómo encaja.** El principio 3 de VISION.md ya dice que se puede votar sobre
"temas de agenda sin proyecto todavía y propuestas ciudadanas". Esto lo
amplía a proyectos presentados que nadie trata. No contradice nada.

**Decisión:** pendiente.

---

## 2. Cuántos apoyos tiene cada persona para la agenda

**Problema.** Para ordenar la agenda hay que saber qué quiere la gente que se
trate primero. Si cada uno puede apoyar todo sin límite, todo sale apoyado y
el ranking no dice nada.

Aclaración importante: esto es para **ordenar la agenda**, no para votar un
asunto. El voto sobre cada asunto sigue siendo uno por persona, con su token
(principio 4 de VISION.md). Lo que se define acá es otra cosa: con cuántos
"apoyos" cuenta cada persona para decir "esto quiero que se trate".

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Un apoyo por proyecto, sin límite | Lo más simple de entender | Todos apoyan todo; el ranking no distingue lo urgente de lo lindo |
| B. Puntos limitados, por ejemplo 10 por mes, que se reparten como cada uno quiera | Obliga a elegir; muestra cuánto le importa algo a cada persona | Hay que explicarlo bien; alguien puede poner los 10 en un solo proyecto |
| C. Elegir 3 prioridades por tema | Muy simple; obliga a elegir dentro de cada tema | No compara entre temas (salud contra seguridad) |

**Recomendación: B o C.** Las dos obligan a elegir, que es lo que hace útil al
ranking. Para el piloto, C es más fácil de explicar a cualquier persona. B
se puede sumar después como "ranking general".

Condiciones para cualquiera de las dos:

- Todos tienen la misma cantidad de puntos o prioridades. Ningún cargo,
  antigüedad ni aporte da más (principio 6 de VISION.md).
- Los apoyos se pueden mover mientras el proyecto no se trató.
- Los apoyos a la agenda son anónimos, como el voto.

**En la app (provisorio).** Opción C: 3 prioridades por tema, iguales para
todos. Si alguien ya tiene 3, la app le pide sacar una antes de sumar otra.
La planilla del piloto (`Codigo.gs`) controla el mismo límite.

**Cómo encaja.** No toca "una persona, un voto": el voto sobre cada asunto
sigue igual. Los apoyos de agenda son una herramienta aparte y con las
mismas reglas para todos.

**Decisión:** pendiente.

---

## 3. Costo y financiamiento de lo que se pide

**Problema.** La gente tiende a pedir derechos y mejoras, y todo eso tiene un
costo. Si la app solo junta pedidos, el ranking va a ser una lista de deseos
sin respaldo. El recurso que sostiene cada pedido también tiene que estar a
la vista.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Solo mostrar el costo en la ficha | Ya está previsto en VISION.md | El ranking sigue sin distinguir lo que tiene respaldo |
| B. Dos tipos de apoyo: "lo quiero" y "lo quiero y propongo pagarlo así" | Muestra quién pensó de dónde sale la plata; el ranking de agenda gana seriedad | Un paso más para el usuario; hay que darle opciones simples para elegir la fuente |
| C. Exigir siempre la fuente de financiamiento para apoyar | Máxima seriedad | Deja afuera a quien no sabe de presupuesto; choca con "votar informado, sin excluir" |

**Recomendación: B.**

- Cada proyecto muestra su costo por año y por habitante, y si indica de
  dónde sale la plata (ya previsto en el principio 8 de VISION.md).
- Al apoyar, la persona elige "lo quiero" o "lo quiero y propongo pagarlo
  así". En el segundo caso elige de una lista corta: impuesto o tasa nueva,
  deuda, recortar o reasignar otra partida (cuál), o compensar con otra
  norma. Es la misma lista de VISION.md y de la pantalla "cómo pagarlo" del
  boceto.
- **Solo el segundo tipo cuenta para el ranking de agenda.** El primero se
  muestra igual, al lado, para que se vea cuánta gente quiere algo aunque no
  diga cómo pagarlo.
- En los proyectos sin costo (por ejemplo, cambios de procedimiento), los dos
  tipos de apoyo cuentan igual.

**En la app (provisorio).** Al marcar una prioridad se elige "Lo quiero" o
"Lo quiero y propongo cómo pagarlo", con la lista de cuatro fuentes. La lista
de prioridades se ordena por el segundo y muestra el primero al lado. Del
costo, por ahora solo se dice si el proyecto pasa por la comisión de
Presupuesto; el costo por año y por habitante necesita leer cada texto y
queda para la ficha completa. Mientras no se sepa si un proyecto cuesta, el
ranking cuenta solo los apoyos con propuesta de pago, para todos por igual.

**Cómo encaja.** El principio 8 de VISION.md ya pide mostrar el costo y la
fuente, y la opción "Apoyo, pero exijo que aclare de dónde sale la plata".
Esto lo lleva a la agenda. Hay que cuidar el principio 6: nadie queda afuera
por no saber de presupuesto. Por eso "lo quiero" se cuenta y se muestra
siempre; solo no ordena el ranking.

**Decisión:** pendiente.

---

## 4. Bien común sin tocar el voto

**Problema.** Cada grupo va a votar lo que más le importa: los jubilados, por
la jubilación; las familias jóvenes, por la escuela. Está bien, cada uno vota
como quiere. Pero la app también tendría que ayudar a ver el bien común: que
la plata es una sola y que lo que se le da a uno se le saca a otro. La
pregunta es cómo hacerlo sin ponderar votos ni corregir a nadie.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Ponderar el voto por grupo (por ejemplo, que pese más quien es afectado) | Corrige sesgos de grupo | Rompe "una persona, un voto"; la app decide quién importa más. **Descartada** |
| B. No hacer nada: cada voto cuenta y listo | Simple y neutral | El resultado puede ser una suma de pedidos de cada grupo, sin mirar el conjunto |
| C. Dar información y mostrar los resultados por grupo, sin tocar el voto | Respeta el voto y ayuda a pensar en el conjunto | Más pantallas; hay que cuidar que no se lea como presión |

**Recomendación: C**, con tres herramientas:

1. **Costo de oportunidad antes de votar.** Junto al costo, la ficha muestra
   a qué equivale con datos oficiales. Por ejemplo: "es lo mismo que el
   presupuesto anual de X escuelas" o "es el 3 % de lo que se gasta en
   seguridad". Sin opinar, con la fuente a la vista.
2. **Resultados por grupo a la vista.** Al cierre de cada consulta se muestra
   el resultado total y separado por franja de edad (tema 5), por nivel de
   instrucción y por jurisdicción. Así se ve si algo lo quiere un solo grupo
   o lo quieren todos.
3. **Premiar los consensos entre grupos distintos**, como hace Pol.is (ver
   [COMPARATIVA.md](COMPARATIVA.md)). En el ranking de agenda suben primero
   las propuestas que apoyan grupos que en general piensan distinto. No
   cambia el valor del voto: cambia el orden en que se muestran.

**Cómo encaja y qué hay que cuidar.**

- El voto sigue valiendo uno (principios 4 y 6 de VISION.md).
- El principio 5 dice que los resultados parciales no se muestran mientras
  la consulta está abierta. Pol.is, en cambio, muestra los consensos en vivo.
  Para no contradecir VISION.md, la recomendación es usar la lógica de
  consensos **solo en el ranking de agenda** (tema 2), que no es una
  votación, y en las consultas mostrar los grupos recién al cierre. Esto
  también hay que decidirlo.

**Decisión:** pendiente.

---

## 5. Franjas de edad

**Problema.** La edad influye en lo que cada uno vota, y está bien que así
sea. La pregunta es si se usa, cómo y desde qué edad se puede votar.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. No usar la edad | Menos datos personales | No se ve si un resultado es de un solo grupo generacional |
| B. Usar la edad para ponderar el voto | Corrige que algunos grupos usen más la app | Rompe "una persona, un voto". **Descartada** |
| C. Guardar solo la franja de edad y usarla solo para mostrar | Se ve la brecha generacional sin tocar el voto; dato mínimo | Hay que cuidar que la franja no permita identificar a nadie |

**Recomendación: C.**

- La fecha de nacimiento se lee del DNI al validar y se guarda **solo la
  franja** (por ejemplo, 16 a 24, 25 a 39, 40 a 64, 65 o más). La fecha no se
  guarda.
- La franja se usa **solo para mostrar** resultados. Nunca pondera.
- Vista opcional **"ajustada a la población"**: recalcula el resultado como
  si cada franja votara en la misma proporción que tiene en el padrón. Va
  rotulada siempre como estimación, al lado del resultado real.
- **Voto desde los 16 años**, igual que en las elecciones nacionales (Ley
  26.774). Los menores de 16 pueden leer todo, pero no votan.
- Cada ficha dice **"a quién afecta"**: menores, jubilados, trabajadores,
  empresas, etc. Así los temas de los que no votan (por ejemplo, los chicos)
  quedan a la vista aunque no voten.

**En la app.** Solo "a quién afecta": cada proyecto muestra los grupos que
se detectan por palabras del título (lista pública en `config/agenda.yaml`),
rotulado como lectura automática sin revisar. La franja de edad no se puede
usar todavía porque el piloto no valida DNI.

**Cómo encaja y qué hay que cuidar.**

- "Alcance, no hace" de VISION.md dice que la app no presenta sus resultados
  como encuesta representativa de la población. La vista ajustada tiene que
  decir claramente que es una estimación, no una encuesta representativa.
- El principio 4 dice que el voto no se puede vincular con la identidad. Si
  la franja va con el voto, en lugares chicos un grupo puede tener muy pocas
  personas. Regla: no mostrar un grupo que tenga menos de un mínimo de votos
  (por ejemplo, 50).
- La franja es un dato personal más: hay que sumarlo al diseño de identidad
  y datos personales del PR 17 y a la inscripción ante la AAIP.

**Decisión:** pendiente.

---

## 6. Iniciativa popular

**Problema.** La Constitución ya prevé que la gente presente proyectos de ley
(art. 39 de la Constitución Nacional, Ley 24.747). Pero juntar firmas del
1,5 % del padrón nacional en al menos 6 provincias es muy difícil en un país
tan grande, y por eso casi no se usa. Una app como esta podría ser la
herramienta legal más valiosa para la ciudadanía sin ser transgresora. Hay
temas que la ley excluye: reforma constitucional, tratados internacionales,
impuestos, presupuesto y materia penal.

**Novedad.** VISION.md menciona la prueba piloto de 2026. Después de eso, el 8
de octubre de 2026, la Cámara Nacional Electoral aprobó con la Acordada
Extraordinaria 173 una plataforma oficial propia para juntar firmas
electrónicas, complementaria al papel. La administra la CNE y la puede usar
cualquier persona u organización que promueva una iniciativa, pidiendo
habilitación previa y sin costo. Fuentes:
[Perfil](https://www.perfil.com/noticias/reperfilar/la-camara-nacional-electoral-administrara-la-plataforma-para-reunir-firmas-de-iniciativas-populares.phtml)
y
[Parlamentario (prueba piloto de mayo)](https://www.parlamentario.com/2026/05/21/la-cne-habilito-una-plataforma-digital-para-sumar-adhesiones-a-proyectos-de-iniciativa-popular/).
Falta confirmar con el texto de la acordada cómo se valida la identidad y
desde cuándo funciona.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Que la app junte firmas válidas | Todo en un lugar | Las firmas válidas son las de la CNE; la app no puede reemplazarla |
| B. La app como antesala: marca agenda, redacta y después deriva a la plataforma de la CNE | Usa el canal oficial; la app aporta lo que falta (agenda, redacción, difusión) | Depende de que la plataforma de la CNE funcione y sea fácil |
| C. No meterse con la iniciativa popular | Cero riesgo legal | Se pierde la herramienta con más peso real |

**Recomendación: B.**

- La app ordena la agenda (temas 1 a 3) y muestra qué propuestas tienen
  apoyo amplio y repartido en varias provincias.
- Avisa si una propuesta cae en un tema excluido por la ley, para no generar
  falsas expectativas.
- Las propuestas viables pasan por el panel de expertos (principio 10 de
  VISION.md), que las redacta en lenguaje de ley.
- Para firmar, la app deriva a la plataforma oficial de la CNE. La app no
  junta firmas.
- Pendiente averiguar si Tucumán y San Miguel de Tucumán tienen su propia
  iniciativa popular y con qué requisitos.

**En la app (provisorio).** Pantalla "Iniciativa popular" con los
requisitos, los temas excluidos y el enlace al sitio de la Cámara Nacional
Electoral. Dice claramente que la app no junta firmas. Falta el enlace
directo a la plataforma de firmas, cuando la CNE lo publique.

**Cómo encaja.** Es la Etapa 3 de VISION.md ("usar los canales formales que
ya existen"), un poco más concreta. Conviene actualizar en VISION.md la línea
de la prueba piloto con la Acordada 173 cuando se cierre este tema.

**Decisión:** pendiente.

---

## 7. Exposición personal

**Problema.** Algunas tareas implican presentar cosas ante el Estado, por
ejemplo los pedidos de acceso a la información pública (presupuestos,
compras, datos que no están publicados). Si Federico los manda a su nombre,
el proyecto empieza a tener antecedentes personales antes de tener una
organización que lo respalde.

**Opciones.**

| Opción | A favor | En contra |
|---|---|---|
| A. Mandar los pedidos ya, a título personal | Se consiguen datos antes | Expone a Federico y asocia el proyecto a una persona |
| B. Redactarlos y guardarlos hasta que exista la asociación civil | Nadie se expone; los pedidos quedan listos para mandar el día uno | Los datos tardan más (la asociación demora de 2 a 6 meses) |
| C. Pedir a una organización aliada que los mande | Se consiguen datos antes sin exponerse | Depende de otro; el proyecto pierde control |

**Recomendación: B.**

- No enviar pedidos de acceso a la información a título personal.
- Redactarlos y guardarlos en el repo, listos para mandar cuando la
  asociación civil esté inscripta (etapa E4 del ROADMAP).
- Crear un mail del proyecto para todo contacto (ya está en el ROADMAP, en
  las tareas de Federico) y no usar mails personales.
- Si un dato hace falta antes, evaluar la opción C caso por caso.

**Cómo encaja.** El principio 9 de VISION.md y la etapa E4 del ROADMAP ya
ponen a la asociación civil como quien asume costos y trámites. Esto suma los
pedidos de acceso a la información a esa lista.

**Decisión:** pendiente.

---

## 8. Que se haga la voluntad de la mayoría

**Problema.** El compañero planteó que no alcanza con opinar: la idea es
decidir, que se haga lo que quiere la mayoría. Hoy la app informa y junta
opiniones, pero los que deciden siguen siendo los representantes. La pregunta
es cómo hacer que la opinión de la mayoría pese de verdad, sin salirse de la
ley ni perder la imparcialidad que le da credibilidad a la app.

Dos límites que hay que tener presentes:

- **La app no es la mayoría del pueblo.** Mientras no haya validación con DNI
  y una participación grande, lo que muestra es la opinión de quienes la usan.
  VISION.md ("Alcance, no hace") dice que no se presenta como encuesta
  representativa y que no tiene valor vinculante.
- **La mayoría tiene límites constitucionales.** Los derechos de las minorías
  y las garantías de la Constitución no se votan. Una regla que dijera "lo que
  diga la mayoría se hace siempre" chocaría con eso.

**Opciones.** No se excluyen entre sí: se pueden combinar.

| Opción | A favor | En contra |
|---|---|---|
| A. Declarar que el resultado de la app es obligatorio para los representantes | Es lo que pide el planteo, dicho de la forma más directa | No tiene base legal; la app perdería credibilidad y quedaría como un actor político. Choca con VISION.md. **Descartada** |
| B. Costo político visible: mostrar lado a lado cómo votó cada representante y qué quería la gente de su distrito | No necesita permiso de nadie; ya está previsto en VISION.md (etapa "después de la votación"); el votante decide qué hacer con eso en la próxima elección | Solo funciona si mucha gente usa la app y si la prensa lo levanta. La app no puede calificar al representante: solo muestra los datos |
| C. Compromiso público de los representantes: invitar a legisladores y concejales a firmar que van a considerar y responder los resultados de su distrito | Pasa de "opinar" a "pedir cuentas"; quien firma y quien no queda a la vista | Es voluntario; hay que invitar a todos los bloques por igual para no parecer partidario; un compromiso sin control no sirve |
| D. Escalar por canales legales: iniciativa popular con la plataforma oficial de la CNE, pedido de consulta popular (art. 40, Ley 25.432), audiencias públicas, banca del vecino | Son los únicos caminos con efecto legal real; la ley obliga al Congreso a tratar una iniciativa con firmas suficientes | Requisitos altos (1,5 % del padrón en 6 distritos); la consulta popular solo la convocan el Congreso o el Ejecutivo; temas excluidos |

**Recomendación: combinar B, C y D por etapas, y descartar A.**

- **Ahora (etapa 1):** B en su forma básica. Cuando un proyecto se vota, la
  app muestra el voto de cada representante al lado del resultado de su
  distrito, con la fecha y el tamaño de la muestra. Sin adjetivos ni
  rankings de "traidores" o "cumplidores".
- **Etapa 2:** C. Una página pública de compromiso, abierta a todos los
  bloques con el mismo texto. Por cada representante: si firmó, si respondió
  los resultados de su distrito y cómo votó. Un compromiso concreto y
  verificable, por ejemplo "respondo por escrito antes de votar cuando un
  asunto de mi distrito supera X opiniones validadas".
- **Etapa 3:** D. Cuando un tema junta apoyo amplio en muchas provincias,
  la app ayuda a redactarlo con el panel de expertos y manda a firmar a la
  plataforma de la CNE. Para lo provincial y municipal, usar la iniciativa
  popular y la banca del vecino donde existan.
- **Siempre:** la app no dice "se tiene que hacer esto". Dice "esto es lo que
  opinan X personas validadas de tu distrito, y esto es lo que votó tu
  representante". El juicio es de la gente.

**Cómo encaja.** B ya está en VISION.md (principio 7, etapa "después de la
votación", y "quién votó qué"). D es la Etapa 3 de VISION.md. C es nuevo y
encaja en la Etapa 2 ("hacer llegar la opinión"). A choca con "No reemplaza
elecciones ni tiene valor vinculante" y con el principio de que la app no
decide por la gente; por eso queda descartada. Si el equipo quiere cambiar
eso, hay que discutirlo como un cambio de VISION.md.

**Decisión:** pendiente.
