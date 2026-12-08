# Ingesta de fuentes oficiales (paso 2)

La ingesta trae todos los días hábiles lo nuevo de las fuentes oficiales, guarda
cada documento con su hash, lo clasifica con IA y, para lo más importante, arma
un borrador de ficha en lenguaje simple con cita textual al documento oficial.
Nada se publica solo: todo termina en revisión humana.

Corre en GitHub Actions, sin servidor propio, a las 8:00 de Argentina de lunes
a viernes. Cada corrida queda registrada en la pestaña Actions del repositorio y
los datos se guardan en [`datos/`](../datos/README.md).

## Flujo

```
fuentes oficiales ──► descargar ──► clasificar ──► redactar ficha ──► auditar ──► revisión humana
                     (hash SHA-256)  (Haiku 5.5)    (Opus 5.5, con     (Sonnet 5.5     (paso 3)
                                                     citas)             + métricas)
```

Estados de cada publicación: `descargado` → `clasificando` → `clasificado` →
`redactando` → `ficha_borrador` → `auditando` → `en_revision_humana`. Además:
`duplicado` (la misma norma llegó por otra fuente) y `revision_manual` (no se
pudo obtener el texto o es demasiado largo).

`python -m ingesta estado` muestra cuántas hay en cada uno.

## Fuentes

| Fuente | Qué trae | Cómo se accede | Frecuencia |
|---|---|---|---|
| Boletín Oficial, 1ª sección | Leyes, DNU, decretos, resoluciones, disposiciones. También detecta las consultas públicas (elaboración participativa de normas) que se convocan por resolución | Scraping del HTML del sitio, con paginación | Diaria |
| Datos abiertos de Diputados (`proyectos-parlamentarios`) | Proyectos de ley, resolución y declaración de ambas cámaras de origen | CSV del portal CKAN, URL resuelta con la API en cada corrida | Diaria |
| Senado, Mesa de Entradas | Proyectos ingresados al Senado, con extracto y autor | Formulario de búsqueda por fecha del sitio | Diaria |
| InfoLEG (datos.jus.gob.ar) | Normas nacionales con texto actualizado y modificatorias | ZIP del dataset abierto | Semanal (lunes) |
| SAIJ normativa provincial (datos.jus.gob.ar) | Leyes y decretos de las 24 jurisdicciones | CSV del dataset abierto | Semanal (lunes) |
| Boletines provinciales, municipales y comunales | Normas locales | Molde sin código en `config/fuentes.yaml` | Diaria |

La prueba de humo (`.github/workflows/pruebas.yml`, trabajo `humo`) consulta
los sitios reales en cada PR sin guardar nada. `python -m ingesta diagnostico`
muestra qué responde cada sitio.

Resultado verificado el 8 de diciembre de 2026 desde los servidores de GitHub:

| Fuente | Resultado |
|---|---|
| Boletín Oficial | Funciona: listado, paginación y texto de cada aviso |
| InfoLEG y SAIJ | Funcionan; los datasets llegaban hasta el 30 de noviembre (una semana de demora) |
| Senado | Funciona: búsqueda por fecha de Mesa de Entradas, con el token del formulario |
| Datos abiertos de Diputados | **Bloqueado fuera de Argentina**: el portal responde "Este sitio solo admite conexiones desde la República Argentina" |

### Diputados y otras fuentes que solo aceptan conexiones desde Argentina

Los servidores de GitHub están fuera del país, así que esas fuentes se
informan como "omitidas" (sin hacer fallar la corrida). Para cubrirlas, la
ingesta tiene que correr desde una máquina en Argentina. La forma más simple
es un runner propio de GitHub Actions:

1. En una computadora o servidor en Argentina que quede prendido a las 8:00:
   Settings → Actions → Runners → New self-hosted runner, y seguir los pasos.
2. Crear la variable del repositorio `RUNNER_INGESTA` con el valor
   `self-hosted` (Settings → Secrets and variables → Actions → Variables).

La corrida diaria pasa a ejecutarse ahí, con el mismo código.

En Windows hacen falta Git for Windows (trae el bash que usan los pasos) y que
PowerShell permita correr los scripts locales que instala `setup-python`. Desde
una PowerShell abierta como administrador:

```powershell
Set-ExecutionPolicy -Scope LocalMachine RemoteSigned
```

Después reiniciar el servicio del runner.

Si una fuente diaria lleva más de 5 días sin traer nada, o da error, la Action
falla y GitHub manda un correo. Lo descargado igual se guarda.

## Jurisdicción, categoría e importancia

Cada publicación lleva:

- **Jurisdicción**: `nacional`, `provincial/<provincia>` o
  `municipal/<provincia>/<municipio>`. La app usa este dato para habilitar el voto
  solo a quien tenga domicilio en esa jurisdicción según su DNI. Leer las fichas
  puede cualquiera.
- **Categoría temática**, de una lista pública y no ideológica
  ([`config/categorias.yaml`](../config/categorias.yaml)). Designaciones y
  licitaciones van a `administrativo_rutinario`; declaraciones de interés y
  homenajes, a `ceremonial`. Ninguna de esas dos llega a ser asunto.
- **Importancia de 1 a 5**, por alcance y efecto, con una regla publicada en
  [`prompts/clasificar.md`](../prompts/clasificar.md).

Por día se redactan como máximo `fichas_por_dia` fichas (3 por defecto), las de
mayor importancia. Así se controla el costo.

## Reglas de imparcialidad que aplica el código

- Las instrucciones a la IA están en [`prompts/`](../prompts/) y cada salida guarda
  el hash de la versión que la produjo.
- La ficha se redacta con la función de citas de la API: cada frase vuelve con
  el fragmento literal del documento. El borrador `.md` muestra esas citas como
  notas al pie.
- Las preguntas de comprensión traen su cita textual y el código verifica que
  aparezca tal cual en el documento. Las que no, se descartan.
- Un segundo modelo audita cada borrador buscando afirmaciones sin respaldo,
  lenguaje valorativo, desequilibrios y omisiones.
- Métricas sin IA en cada ficha: porcentaje de frases con cita, palabras
  valorativas de una lista pública y cantidad de preguntas verificadas. Con
  menos de 90 % de frases citadas, cualquier palabra valorativa o menos de 6
  preguntas verificadas, la ficha sale con alerta.
- La sección "Puntos para la revisión experta" son preguntas abiertas para los
  revisores de posturas opuestas. Los argumentos a favor y en contra los aportan
  expertos identificados en la revisión humana, no la IA.

Pendiente para pasos siguientes: auditor de un segundo proveedor, prueba de
espejo y la evaluación de los usuarios después de votar.

## Costos

Con la suscripción de Claude no hay costo por token (ver Puesta en marcha).
Con clave de API, todo va por la Message Batches API, que cobra la mitad. Estimación con 150
publicaciones por día y 3 fichas por día hábil:

| Tarea | Modelo | US$ por mes |
|---|---|---|
| Clasificar ~4.500 publicaciones | Claude Haiku 5.5 | ~1 |
| Redactar ~66 fichas y bancos de preguntas | Claude Opus 5.5 | ~16 |
| Auditar ~66 fichas | Claude Sonnet 5.5 | ~3 |
| **Total** | | **~20** |

El gasto real queda registrado por lote en `datos/costos/AAAA-MM.json`, para
publicarlo. GitHub Actions es gratis en repositorios públicos.

## Puesta en marcha

La IA puede correr de dos formas. Se usa la que tenga su secreto cargado.

### Con la suscripción de Claude (Pro o Max), sin pagar por token

Usa Claude Code en modo headless con un token de larga duración de la
suscripción. Anthropic documenta este uso para automatizaciones en GitHub
Actions, incluidas las programadas: los pedidos consumen el cupo de la
suscripción en lugar de facturarse por API.

1. En la computadora del runner, instalar Claude Code con el instalador oficial
   (instrucciones en code.claude.com/docs/en/setup)
   y verificar que `claude --version` funcione.
2. En esa misma computadora correr `claude setup-token`, aprobar en el
   navegador y copiar el token que imprime (dura un año).
3. En GitHub: Settings → Secrets and variables → Actions → New repository
   secret, nombre `CLAUDE_CODE_OAUTH_TOKEN`, pegar el token.
4. Si el servicio del runner no encuentra `claude`, crear la variable
   `CLAUDE_BIN` con la ruta completa del ejecutable.

Tener en cuenta:

- Los límites de uso (ventana de 5 horas y semanal) son los de tu cuenta y se
  comparten con tu uso personal de Claude. Si se alcanzan, la etapa se corta y
  lo pendiente se reintenta al día siguiente.
- No hay descuento por lote: cada pedido es un llamado a `claude -p`. Con 150
  publicaciones por día y 3 fichas, son unos 160 llamados diarios, casi todos
  con el modelo chico.
- Claude Code no tiene la función de citas de la API. La ficha pide la cita
  literal después de cada frase y el código verifica cada una contra el
  documento; las que no coinciden quedan listadas en la ficha y bajan el
  porcentaje de frases con cita.
- El token es personal. Cuando el proyecto tenga una asociación civil y la
  plataforma sea un servicio público, conviene pasar a una clave de API de la
  organización.

### Con una clave de API

1. Crear una clave en la consola de Anthropic (platform.claude.com).
2. Cargarla como secreto `ANTHROPIC_API_KEY`. Si existe, tiene prioridad sobre
   el token de la suscripción.

En los dos casos, correr la primera vez a mano: Actions → Ingesta diaria → Run
workflow.

## Sumar una provincia, un municipio o una comuna

- Si el boletín publica un listado de enlaces: agregar una entrada en
  [`config/fuentes.yaml`](../config/fuentes.yaml) con la URL, el selector CSS de
  los enlaces y la jurisdicción, y probar con
  `python -m ingesta descargar --prueba --fuente <nombre>`.
- Si el sitio es más complejo: escribir un conector en `ingesta/conectores/`
  siguiendo `boletin_oficial.py` y registrarlo en `conectores/__init__.py`.

## Limitaciones conocidas

- Los datos y los originales se guardan en el repositorio (comprimidos). Con el
  Boletín Oficial solo, eso son unos cientos de MB por año. Cuando pase de 1 GB
  conviene mover los originales a almacenamiento de objetos y los items a
  PostgreSQL, como prevé el diseño.
- El listado del Senado y la paginación del Boletín Oficial dependen del HTML
  de esos sitios. Si cambian, la Action avisa con un error o una alerta.
- Los proyectos de Diputados vienen con título pero sin texto. El texto se busca
  en la página del proyecto al momento de redactar la ficha; si no aparece, el
  item pasa a `revision_manual`.
- InfoLEG y SAIJ se actualizan con semanas de demora: sirven para completar, no
  para la novedad del día.
