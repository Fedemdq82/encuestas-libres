# Comparativa de plataformas similares

Objetivo: decidir qué se puede reusar para encuestas-libres (opinión y voto
ciudadano sobre normas de Nación y Tucumán, independiente del Estado, identidad
validada, voto anónimo con firma ciega, registro público sellado, verificación
de requisitos legales y perfil de desempeño de legisladores). Se apoya en
[BASES.md](BASES.md). Relevado en diciembre de 2026.

## Resumen

| Plataforma | Qué hace | Licencia | Stack | Mantenimiento | Identidad | Para nosotros |
|---|---|---|---|---|---|---|
| **DemocracyOS** | Debate y votación de propuestas | GPL-3.0 | Node.js + MongoDB | Sin mantenimiento (lo dice su README); último push dic-2025 | Cuenta de correo | Solo ideas de UX |
| **Leyes Abiertas (HCDN)** | Diputados publican proyectos; la gente comenta artículo por artículo y apoya | Basado en DemocracyOS; repo propio no publicado como tal | Node.js (fork DemocracyOS) | Programa 2018-2021; Democracia en Red sigue con forks (consultas-ciudadanas, pba-ministerio-abierto) | Cuenta simple | Patrón "comentario por artículo + lenguaje llano" |
| **Decidim** | Suite completa: procesos, propuestas, debates, textos colaborativos, encuestas, elecciones, rendición de cuentas | AGPL-3.0 | Ruby on Rails 8.1 | Muy activo (0.31 nov-2025, 0.32 2026) | Módulo de verificaciones enchufable (padrón, SMS, documento, handlers propios) | La mejor referencia de arquitectura; no resuelve el anonimato |
| **Consul Democracy** | Propuestas, debates, presupuestos participativos, votaciones, módulo de legislación colaborativa | AGPL-3.0 | Ruby on Rails 8.0 | Activo (2.6.1, oct-2026) | Verificación contra padrón municipal | Similar a Decidim, más orientado a municipios |
| **vTaiwan / Join (Pol.is)** | Deliberación: la gente escribe afirmaciones y vota acuerdo/desacuerdo; agrupa opiniones y muestra consensos | Pol.is: AGPL-3.0. Join: plataforma del gobierno, cerrada | Pol.is: Node/TypeScript + React + Clojure (matemática) | Pol.is activo; Join en uso por el gobierno taiwanés | Anónimo (sin validación) | **Reusar Pol.is** para la etapa de opinión |
| **Directorio Legislativo** | Perfiles de legisladores nacionales: biografía, trayectoria, actividad, comisiones | Datos "abiertos y comparables"; sin API ni licencia explícita | Web propia | Edición 2026-2027 presentada | No aplica | Fuente de datos para el perfil de legisladores (pedir permiso); no cubre Tucumán |
| **Chequeado** | Verificación de discursos; Chequeabot detecta frases chequeables | Repos en GitHub (Python), sin licencia clara en el listado | Python | Chequeabot sin pushes hace más de un año | No aplica | Metodología y enlaces a chequeos; posible alianza |

## Detalle por plataforma

### DemocracyOS
Pionera argentina (Partido de la Red). Votación sí/no/abstención sobre
propuestas con debate. Su propio README la declara sin mantenimiento. Stack
viejo (Node + MongoDB, dependencias desactualizadas). No vale la pena forkear;
sirve como antecedente y para tomar ideas de interfaz.

### Leyes Abiertas (HCDN)
Portal de la Cámara de Diputados construido por Democracia en Red sobre el
código de DemocracyOS. Lanzado el 19/03/2019: 62 proyectos, 13 bloques,
1.326 aportes. Cada proyecto se explica en lenguaje llano (idealmente con
video) y se comenta por artículo; desde 2020 se puede apoyar y suscribirse a
temas. Es lo más parecido a nuestras "fichas", pero lo administra el Estado y
los diputados eligen qué se publica, justo lo contrario de nuestra
independencia. Reusar: el patrón de **comentario anclado a cada artículo**.

### Decidim
Proyecto de Barcelona, el más maduro y activo. Tiene casi todo lo
"alrededor": procesos, textos colaborativos (comentar un texto por partes),
encuestas, elecciones con padrón (0.32 agregó chequeo previo de padrón),
API GraphQL, y un sistema de **verificaciones enchufables** donde se puede
escribir un handler propio (por ejemplo, RENAPER).

Límites para nosotros:
- Las acciones quedan atadas a la cuenta del usuario. Eso choca con la regla
  de [BASES.md](BASES.md) (art. 7 de la Ley 25.326: el voto no puede quedar
  junto a la identidad). Habría que reescribir el núcleo del voto.
- No trae firma ciega ni registro sellado.
- AGPL: si se forkea, todo el código derivado debe publicarse con AGPL.
- Ruby, mientras que este repo ya está en Python (ingesta).

### Consul Democracy
Nacido en el Ayuntamiento de Madrid, hoy mantenido por la Consul Democracy
Foundation. Bien vivo (2.6.x en 2026, Rails 8, Ruby 3.4). Tiene un módulo de
legislación colaborativa (debate de borradores con comentarios). Verifica
contra el padrón municipal. Los mismos límites que Decidim respecto del
anonimato del voto, y está más pensado para un municipio que gestiona su
propia plataforma.

### vTaiwan / Join y Pol.is
vTaiwan es un proceso cívico (g0v) que combina varias herramientas; la pieza
clave es **Pol.is**. Join es la plataforma oficial del gobierno de Taiwán y
también usa Pol.is. Pol.is no pide comentarios largos: la gente escribe
afirmaciones cortas y vota acuerdo/desacuerdo/paso sobre las de otros; el
algoritmo agrupa opiniones y muestra qué afirmaciones unen a grupos que en lo
demás discrepan. Es AGPL, se puede autoalojar e incrustar.

Encaja muy bien como **capa de opinión** de cada ficha (lo que la gente piensa,
más allá del sí/no). No valida identidad: el voto formal sigue siendo nuestro.

### Directorio Legislativo
Organización que publica perfiles de todos los legisladores nacionales
(edición 2026-2027): biografía, trayectoria, actividad parlamentaria,
comisiones, contacto. Dice ofrecer datos "abiertos y comparables", pero no
publica API ni licencia, y no cubre Tucumán. Para el perfil de desempeño:
usar como fuente secundaria pidiendo permiso, y priorizar los datos oficiales
de HCDN y Senado (votaciones nominales, asistencia, proyectos) que ya
ingerimos o podemos ingerir. Para Tucumán habrá que construir el dato desde
la Legislatura.

### Chequeado
Referente en verificación del discurso. Chequeabot (Python) detecta frases
chequeables en medios y transcripciones; no tiene actividad reciente en
GitHub. Más que código, aporta **metodología** (escala de veredictos) y
contenido: las fichas podrían enlazar a chequeos existentes sobre la norma.
Una alianza tiene más valor que un fork.

## Qué falta en todas

Ninguna trae:
1. Fichas generadas desde el Boletín Oficial con cita textual (eso ya lo
   hace nuestra ingesta).
2. Voto anónimo con firma ciega (RFC 9474) separado de la identidad.
3. Registro público sellado y verificable.
4. Validación con RENAPER.
5. Verificación de requisitos legales del trámite de una norma.
6. Perfil de desempeño de legisladores provinciales (Tucumán).

Esos seis puntos son justamente el núcleo del proyecto.

## Recomendación

**Arrancar propio, en Python, y reusar piezas puntuales. No forkear una
plataforma completa.**

Motivos:
- Forkear Decidim o Consul obliga a reescribir su núcleo de votación (choca
  con la Ley 25.326 tal como la leemos en BASES.md), a pasar a Ruby, y a
  cargar con una suite enorme que mayormente no usaríamos.
- Lo que nos diferencia (los seis puntos de arriba) no existe en ninguna.
- El repo ya tiene la ingesta en Python; el núcleo nuevo (fichas, tokens,
  registro) es chico y conviene que sea auditable por un equipo chico.

Qué reusar:
| Pieza | De dónde | Cómo |
|---|---|---|
| Capa de opinión y consensos | **Pol.is** (AGPL) | Autoalojar e incrustar en cada ficha, como servicio aparte |
| Comentario por artículo + lenguaje llano | Leyes Abiertas / Decidim (textos colaborativos) | Copiar el patrón de UX, no el código |
| Arquitectura de verificaciones enchufables | Decidim | Mismo diseño: invitación (etapa B) y RENAPER (etapa C) como "handlers" intercambiables |
| Firma ciega | Bibliotecas RFC 9474 existentes | Ya previsto en BASES.md |
| Perfil de legisladores nacionales | Datos oficiales HCDN/Senado + Directorio Legislativo (con permiso) | Ingesta propia |
| Veredictos y chequeos | Chequeado | Alianza y enlaces |

Plan B: si más adelante hace falta toda la suite de participación (procesos,
reuniones, presupuestos), montar **Decidim** al lado, sin votos, y enlazarlo
por su API.

Pendiente de definir: la licencia de este repo (hoy no tiene). Si se incrusta
o modifica Pol.is, conviene que el proyecto sea AGPL-3.0 también; es coherente
con la idea de transparencia.

## Fuentes

- DemocracyOS: <https://github.com/DemocracyOS/democracyos>, <https://awesome.ecosyste.ms/projects/github.com%2Fdemocracyos%2Fdemocracyos>
- Leyes Abiertas: <https://medium.com/multitudes/leyes-abiertas-38249baa7e75>, <https://www.github.com/orgs/DemocraciaEnRed/repositories>
- Decidim: <https://github.com/decidim/decidim>, <https://decidim.org/blog/2025-11-20-new-version-0-31-0/>, <https://decidim.org/blog/2026-07-03-new-release-0-32/>
- Consul Democracy: <https://www.digitalpublicgoods.net/r/consul-democracy>, <https://www.github.com/consuldemocracy/consuldemocracy/releases>
- Pol.is / vTaiwan / Join: <https://en.wikipedia.org/wiki/Pol.is>, <https://compdemocracy.org/Case-studies/2014-vTaiwan/>, <https://info.vtaiwan.tw/>
- Directorio Legislativo: <https://directoriolegislativo.org/?p=26796>
- Chequeado: <https://chequeado.com/chequeabot>, <https://repos.ecosyste.ms/hosts/GitHub/owners/chequeado>
