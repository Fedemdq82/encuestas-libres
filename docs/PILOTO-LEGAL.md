# Piloto cerrado: papeles de datos personales

Borradores para la etapa B (piloto cerrado, solo con invitación). El
responsable de los datos es el fundador como persona física, hasta que
exista la asociación. Los campos `[entre corchetes]` hay que completarlos.
Las bases técnicas están en [BASES.md](BASES.md).

En el piloto se guarda lo mínimo: **email, código de invitación usado y
provincia declarada**. No se pide DNI ni biometría. Los votos van al registro
público anónimo y no quedan en la base de usuarios.

---

## 1. Inscripción ante la AAIP, paso a paso

Hacelo antes de mandar la primera invitación. Se hace por
[Trámites a Distancia (TAD)](https://tramitesadistancia.gob.ar) con clave
fiscal nivel 2 o superior.

1. **Inscribirte como responsable.** Si nunca lo hiciste, en TAD buscá el
   trámite de inscripción de responsable de bases de datos ante la Agencia de
   Acceso a la Información Pública. Al terminar te asignan un "Registro N°",
   que aparece en la solapa Notificaciones.
2. **Inscribir la base.** Trámite "Inscripción de Bases de Datos Privadas".
   El nombre y las finalidades **no se pueden cambiar después**, así que
   usá estos:

| Campo | Qué poner |
|---|---|
| Nombre | `USUARIOS PILOTO ENCUESTAS LIBRES` |
| Finalidades | 1) Gestionar el acceso de participantes invitados a una plataforma de consulta ciudadana sobre normas y proyectos legislativos. 2) Evitar cuentas duplicadas. 3) Enviar avisos sobre el funcionamiento del piloto. |
| Naturaleza | Sin datos sensibles. Sin antecedentes penales. Las opiniones se registran de forma anónima, fuera de esta base. |
| Tipo de datos | Email, provincia declarada, código de invitación, fecha de alta. |
| Forma de recolección | Directa del titular. |
| Cesiones | No se ceden datos a terceros. |
| Actualización | A pedido del titular, en cualquier momento. |
| Conservación | Hasta 12 meses después del cierre del piloto, o hasta que el titular pida la baja. |
| Seguridad | Cifrado en tránsito y en reposo; acceso solo del responsable con segundo factor; registro de accesos; copias de respaldo cifradas. Cargo con acceso: responsable de la base. |
| Transferencia internacional | `[país del hosting]` mediante `[cláusulas contractuales del proveedor]`. Si el hosting está en Argentina, "No". |
| Interrelación | Email. |
| Derechos ARCO | Por email a `[casilla de contacto]`, indicando el email registrado. Respuesta en los plazos de la Ley 25.326 (acceso: 10 días corridos; rectificación o supresión: 5 días hábiles). |

3. Marcá la declaración jurada, guardá y confirmá. Guardá la constancia.
   Consultas: registrobasesdedatos@aaip.gob.ar.

Cuando exista la asociación: inscribir una base nueva a su nombre y dar de
baja esta.

---

## 2. Texto de consentimiento (pantalla de alta)

> **Antes de entrar**
>
> Para participar del piloto guardamos tu email, la provincia que declares y
> el código de invitación que usaste. Los usamos solo para darte acceso,
> evitar cuentas duplicadas y avisarte cambios del piloto. No los compartimos
> con nadie.
>
> **Tus votos son anónimos.** Se guardan en un registro público sin ningún
> dato tuyo. Por eso, aunque borres tu cuenta, los votos ya emitidos quedan en
> el registro: no hay forma de saber cuáles son tuyos.
>
> El responsable de los datos es `[nombre y apellido]`. Podés ver, corregir o
> borrar tus datos escribiendo a `[casilla de contacto]`. Más detalles en la
> [política de privacidad](#3-política-de-privacidad).
>
> ☐ Leí y acepto que se traten mis datos para estos fines.

La casilla empieza sin marcar y el botón de entrar queda deshabilitado hasta
marcarla. Se guarda la fecha y la versión del texto aceptado.

---

## 3. Política de privacidad

**Versión 1, `[fecha]`.**

**Quién es responsable.** `[Nombre y apellido]`, CUIT `[número]`, con
domicilio en `[domicilio]`, contacto `[casilla de contacto]`. Base inscripta en
el Registro Nacional de Bases de Datos con el número `[número]`.

**Qué datos guardamos.** Email, provincia declarada, código de invitación,
fecha de alta y versión de esta política que aceptaste. No pedimos DNI,
fotos ni datos biométricos durante el piloto.

**Para qué.** Darte acceso, evitar cuentas duplicadas y avisarte sobre el
piloto. Nada más: no hay publicidad ni perfiles.

**Tus votos.** Para votar, tu dispositivo obtiene un token anónimo (firma
ciega). El servidor sabe que recibiste un token para una consulta, pero no
puede saber cuál es ni qué votaste. El voto se publica en un registro
abierto que no contiene datos personales. Podés cambiar tu voto hasta que
cierre la consulta.

**Con quién compartimos.** Con nadie. El proveedor de servidores
`[proveedor]` aloja los datos en `[país]` y no puede usarlos para otro fin.

**Cuánto tiempo.** Hasta 12 meses después del cierre del piloto, o hasta que
pidas la baja. El registro de qué consultas ya te dieron token se borra al
cerrar cada consulta.

**Tus derechos.** Podés pedir acceso, corrección o borrado de tus datos
escribiendo a `[casilla de contacto]`. Respondemos el acceso en 10 días
corridos y la corrección o borrado en 5 días hábiles (Ley 25.326). Si no te
respondemos, podés reclamar ante la Agencia de Acceso a la Información
Pública, que es el órgano de control de la Ley 25.326.

**Cambios.** Si cambia esta política te avisamos por email y te pedimos que
la aceptes de nuevo antes de seguir votando.
