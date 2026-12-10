# Bases: identidad, registro de votos y datos personales

Este documento fija tres decisiones que son caras de cambiar una vez que hay
votos reales: cómo se valida a una persona sin atar su voto a su identidad,
cómo se guarda y publica cada voto, y cómo se cumple la Ley 25.326. Para cada
una hay opciones, pros y contras, y una recomendación. Se apoya en
[VISION.md](VISION.md) (principio 4: identidad por DNI y voto según domicilio).

Etapas acordadas:

- **A. Fichas sin votos.** Solo lectura. No se guardan datos personales.
- **B. Piloto cerrado.** Votan personas invitadas, sin DNI. Sirve para probar
  el registro de votos y los tokens anónimos con gente real.
- **C. Voto abierto con identidad.** Validación contra RENAPER y votos por
  jurisdicción.

**Estado (diciembre 2026):** las etapas B y C quedan en pausa por el costo legal y administrativo. El proyecto sigue en la etapa A, sin cuentas ni datos personales. Este documento queda como referencia para cuando se retomen.

La idea es que B ya use el mismo registro y los mismos tokens que C, y que
entre B y C solo cambie la forma de validar a la persona.

---

## Punto de partida legal

La Ley 25.326 trata las **opiniones políticas** como dato sensible (art. 2).
Nadie puede ser obligado a darlas, y está prohibido formar archivos que las
revelen directa o indirectamente, salvo excepciones que no aplican acá
(art. 7). Sí se pueden tratar con fines estadísticos cuando los titulares no
pueden ser identificados.

Consecuencia de diseño: **el voto no puede quedar guardado junto a la
identidad**, ni siquiera de forma interna. No es solo una buena práctica,
es lo que hace legal al proyecto. Todo lo que sigue sale de esa regla.

---

## 1. Identidad validada y tokens anónimos

### 1.a ¿Cómo se valida a la persona?

| Opción | Pros | Contras |
|---|---|---|
| **RENAPER SID**, validación de rostro contra el DNI | Fuente oficial; devuelve domicilio para definir jurisdicción | Requiere convenio con RENAPER, que evalúa el "interés legítimo"; la prueba de vida no viene incluida y hay que sumarla aparte; tiene costo por consulta |
| Foto del DNI + selfie con un proveedor privado | Rápido de integrar | Mandás biometría a un tercero; más fácil de falsificar; no confirma contra el padrón |
| Mi Argentina / login estatal | La persona ya está validada | No está claro que lo ofrezcan a organizaciones privadas; hay que confirmarlo |
| Código de invitación | Trivial | No prueba identidad; solo sirve para la etapa B |

**Recomendación.** Etapa B con códigos de invitación. Etapa C con RENAPER SID
(validación de rostro) más un servicio de prueba de vida. Tramitar el convenio
cuando exista la asociación civil, porque una organización constituida tiene
mejores chances de que RENAPER le reconozca el interés legítimo.
La foto y la respuesta biométrica se usan en el momento y **no se guardan**.

### 1.b ¿Cómo se separa el voto de la identidad?

| Opción | Pros | Contras |
|---|---|---|
| Cuenta con DNI y voto en la misma base | Lo más simple | Arma justo el archivo que prohíbe el art. 7; un empleado o una filtración expone cómo votó cada uno |
| Seudónimo: `HMAC(DNI, secreto)` como identificador del voto | Simple, evita doble voto | Quien tenga el secreto puede reidentificar; no es anonimato real |
| **Firma ciega (RFC 9474)** | El servidor firma un token sin verlo; después no puede vincular el token con la persona; estándar con bibliotecas existentes | Un poco más de trabajo en el cliente; hay que cuidar la correlación por horario e IP |
| Pruebas de conocimiento cero (tipo Semaphore) | Anonimato fuerte y verificable | Complejo, lento en celulares de gama baja, difícil de auditar para un equipo chico |

**Recomendación: firma ciega RSA (RFC 9474).** Flujo:

1. La persona inicia sesión (validada en C, invitada en B).
2. Para cada consulta (asunto + etapa), la app genera un token aleatorio, lo
   "ciega" y pide la firma.
3. El servidor verifica que la persona corresponde a esa jurisdicción y que no
   pidió ya un token para esa consulta. Registra solo "persona X ya recibió
   token para la consulta Y" y firma. Nunca ve el token.
4. La app "desciega" la firma y, por un canal separado y sin sesión, envía
   `token + firma + opción`.
5. El registro acepta el voto si la firma es válida y el token no fue usado.

Detalles que conviene fijar desde ya:

- **Una clave por consulta.** La clave pública de la consulta define quién
  puede votar (jurisdicción, etapa). Así el token no necesita llevar datos.
- **Se puede cambiar el voto** con el mismo token hasta el cierre; cuenta el
  último. Esto también resta valor a cualquier presión para "mostrar" el voto.
- **Contra la correlación:** el envío del voto no lleva cookies ni sesión, el
  servidor no guarda IP en ese canal, y la app espera un tiempo aleatorio
  antes de enviarlo. El horario publicado se redondea a la hora.
- **Domicilio:** de la respuesta de RENAPER se guarda solo provincia y
  municipio, que es lo que hace falta para elegir la clave de la consulta.

---

## 2. Registro público, sellado y solo-agregable

| Opción | Pros | Contras |
|---|---|---|
| Base de datos común | Simple | Nadie de afuera puede comprobar que no se borró o cambió un voto |
| **Cadena de hashes / árbol de Merkle con sellos públicos** | Cualquiera verifica el registro completo; barato; el modelo de los registros de transparencia de certificados (RFC 9162) | Hay que publicar los sellos en lugares que no controlemos |
| Blockchain pública | Sellado fuerte sin depender de nadie | Costo por voto, lentitud, y lo escrito no se borra nunca, ni por orden judicial; exagerado para el volumen |

**Recomendación: registro en árbol de Merkle, publicado y sellado.**

Cada voto es una línea JSON (formato `v1`, el número de versión va en cada
línea para poder cambiar el formato sin romper lo anterior):

```json
{"v":1,"consulta":"hcdn-1234-D-2026/antes-del-debate","token":"<hash del token>","opcion":"a_favor","hora":"2026-12-09T14:00Z","anterior":"<hash de la línea previa>"}
```

- **Solo se agrega.** Un cambio de voto es una línea nueva; nunca se edita ni
  se borra una línea.
- **Sellos.** Cada hora se calcula la raíz del árbol, se firma y se publica en
  el repositorio Git y con OpenTimestamps (que la ancla en Bitcoin sin costo
  por voto). Si alguien altera el pasado, la raíz deja de coincidir.
- **Comprobante.** Al votar, la app guarda el hash de la línea y puede
  verificar en cualquier momento que su voto sigue incluido.
- **Recuento abierto.** Se publica el archivo completo y un script que
  recalcula los resultados y las raíces. Cualquiera puede contar.
- En el registro **no hay** DNI, email, IP ni nada que identifique.

Límite conocido: el comprobante permite que alguien muestre a otro cómo votó.
Para una consulta no vinculante se acepta, y el voto modificable lo atenúa.

---

## 3. Datos personales (Ley 25.326)

### Qué se guarda y qué no

| Dato | Se guarda | Para qué |
|---|---|---|
| DNI | Solo `HMAC(DNI, secreto)` | Que una persona tenga una sola cuenta |
| Provincia y municipio | Sí | Elegir en qué consultas puede votar |
| Email o teléfono | Sí | Iniciar sesión |
| "Recibió token para la consulta Y" | Sí | Evitar doble emisión |
| Foto, huella, resultado biométrico | **No** | Se usa en el momento y se descarta |
| Voto | **No en esta base** | Va al registro público, sin vínculo con la persona |

### Obligaciones

| Tema | Recomendación |
|---|---|
| **Inscripción ante la AAIP** | Inscribir la base de usuarios en el Registro Nacional de Bases de Datos (trámite por TAD) antes de abrir la etapa B. Si en B no se pide más que un email, se inscribe igual: es simple y evita dudas. |
| **Responsable de la base** | Hasta que exista la asociación civil, figura una persona física. Conviene constituir la asociación antes de C y pasar la inscripción a su nombre; también la necesita el convenio con RENAPER. |
| **Consentimiento (art. 5 y 6)** | Pantalla de alta que diga, en lenguaje simple, qué se guarda, para qué, quién es el responsable y cómo ejercer los derechos. Casilla sin marcar por defecto. |
| **Derechos de acceso, rectificación y supresión** | Se puede borrar la cuenta en cualquier momento. Hay que avisar desde el alta que los votos ya emitidos quedan en el registro público porque no hay forma técnica de saber cuáles son de esa persona. Eso es justamente la garantía de anonimato. |
| **Seguridad** | Seguir las medidas recomendadas por la AAIP para bases privadas: cifrado, acceso mínimo, registro de accesos, el secreto del HMAC separado de la base. |
| **Servidores fuera de Argentina** | La transferencia internacional (art. 12) exige país con protección adecuada o cláusulas contractuales. Elegir el hosting con esto en cuenta antes de la etapa B. |
| **Conservación** | El vínculo "persona recibió token" se borra al cerrar cada consulta, salvo el mínimo necesario para auditoría. |

Hay un proyecto de reforma de la Ley 25.326 en trámite que la acerca al
reglamento europeo (RGPD). El diseño de arriba ya cumple ese estándar
(minimización, anonimato real, sin biometría guardada), así que una reforma
no debería obligar a rehacerlo.

---

## Qué queda decidido al aprobar este documento

1. El voto nunca se guarda junto a la identidad: tokens con firma ciega.
2. Una clave por consulta define quién puede votar.
3. Registro público solo-agregable, en árbol de Merkle, con sellos horarios en
   Git y OpenTimestamps, formato JSON versionado.
4. No se guarda biometría.
5. La base de usuarios se inscribe ante la AAIP antes de la etapa B.

Pendientes que no bloquean: confirmar costo y requisitos del convenio con
RENAPER, elegir proveedor de prueba de vida, y averiguar si Mi Argentina
ofrece inicio de sesión a terceros.

## Fuentes

- Ley 25.326, arts. 2, 5, 6, 7, 11 y 12.
- AAIP, trámites de inscripción de bases: <https://www.argentina.gob.ar/aaip/datospersonales/tramites>
- RENAPER, Sistema de Identidad Digital, modalidades: <https://www.argentina.gob.ar/sid/modalidades-y-productos>
- RFC 9474, RSA Blind Signatures. RFC 9162, Certificate Transparency 2.0.
