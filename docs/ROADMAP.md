# Lupa Ciudadana: hoja de ruta

Plan de trabajo del proyecto, armado como un plan de obra: etapas, hitos,
responsables y criterio de terminado. Se actualiza cada vez que cerramos un
hito. Las fechas son estimadas: hoy somos dos personas y no hay plazo fijo.

Última actualización: 10 de diciembre de 2026.

## Responsables

| Sigla | Quién | Qué lleva |
|---|---|---|
| **FED** | Federico | Lo legal, las fuentes oficiales y los contactos (organismos, expertos, vecinos para las pruebas). Decide. |
| **COMP** | El compañero | Revisa y prueba el boceto, busca errores y cosas que no se entienden. |
| **IA** | Claude | Lo técnico: ingesta, fichas, boceto, app, documentación. |

## Dónde estamos

- ✅ Nombre del proyecto: **Lupa Ciudadana** (antes Encuestas Libres). Neutral y abarca fichas de normas, encuestas, auditoría de compras y seguimiento de legisladores.
- ✅ Misión, visión y principios ([VISION.md](VISION.md)).
- ✅ Ingesta diaria de fuentes oficiales, nacionales y de Tucumán ([INGESTA.md](INGESTA.md)).
- ✅ Separadores por categoría e importancia ([SEPARADORES.md](SEPARADORES.md)).
- ✅ Comparativa con plataformas parecidas ([COMPARATIVA.md](COMPARATIVA.md)).
- ✅ Boceto clickeable con debate, "cómo pagarlo", presupuestos, pedido de
  acceso a la información y panel de auditoría ([boceto/](boceto/index.html)).
  PR 19 y PR 20 ya están mergeados.
- ⏳ Bases de identidad, registro de votos y datos personales: PR 17, en revisión.
- ⏳ Decisiones abiertas para cerrar entre Federico y el compañero: agenda, apoyos, costos, bien común, edad, iniciativa popular y exposición personal ([DECISIONES-ABIERTAS.md](DECISIONES-ABIERTAS.md)). Las recomendaciones de agenda, prioridades, "cómo pagarlo" e iniciativa popular ya están en la app como provisorias.

## Cronograma resumido

| Etapa | Qué | Responsable principal | Inicio | Fin estimado | Depende de |
|---|---|---|---|---|---|
| E0 | Arranque y orden del equipo | FED | 9 dic | 15 dic | — |
| E1 | Catálogo de requisitos legales | FED (IA arma la base) | 12 dic | 23 dic | E0 |
| E2 | Piloto en San Miguel de Tucumán = primera versión de la app real (fichas y encuestas simples) | IA (FED elige normas) | 16 dic | febrero | E1 |
| E3 | Validación de la app del piloto con 10 a 20 personas | COMP + FED | enero | febrero | E2 (se solapa) |
| E4 | Asociación civil | FED | diciembre | 2 a 6 meses | Corre en paralelo, no frena nada |
| E5 | Voto validado con DNI sobre la misma app | IA + FED | cuando cierre E4 | — | E4, PR 17, inscripción ante la AAIP |

```
          dic        ene        feb        mar        abr ...
E0  ███
E1    ██████
E2       ████████████████████
E3              ██████████████
E4  ████████████████████████████████████  (paralelo, 2 a 6 meses)
E5                                   ░░░░░░ (arranca al cerrar E4)
```

## Hitos

| Hito | Qué tiene que estar | Fecha objetivo |
|---|---|---|
| H1 | Compañero con acceso al repo y PR 17 revisado | 15 dic |
| H2 | Catálogo de requisitos legales aprobado por FED | 23 dic |
| H3 | App del piloto andando con las primeras normas reales de Tucumán | fines de enero |
| H4 | Informe de la validación con 10 a 20 personas | febrero |
| H5 | App del piloto publicada para todo el público de Tucumán | fines de febrero |
| H6 | Asociación civil inscripta | entre febrero y junio |
| H7 | Primer voto validado con DNI | después de H6 |

---

## E0. Arranque (esta semana)

**Objetivo:** dejar el equipo y el repositorio en orden para trabajar de a dos.

- [x] Mergear PR 19 (debate, "cómo pagarlo" y pantalla 9 de presupuestos). **IA/FED**
- [ ] Sumar al compañero como colaborador del repo: en GitHub, *Settings → Collaborators → Add people*, con su usuario. **FED**
- [ ] Revisar y mergear PR 17 (bases de identidad, registro de votos y datos personales). **FED**
- [x] Mergear la hoja de ruta (PR 21). **FED**
- [ ] Pasarle al compañero el enlace del boceto y esta hoja de ruta. **FED**

**Terminado cuando:** el compañero puede abrir el repo y el boceto, y PR 17 está decidido.

## E1. Catálogo de requisitos legales (sábado 12 de diciembre)

**Objetivo:** saber, para cada tipo de norma y cada jurisdicción, qué pasos
sigue, quién la vota, qué mayoría necesita y dónde se publica. Sin esto las
fichas y las etapas de consulta (ingreso, antes del debate, después de la
votación) no se pueden armar bien.

- [ ] IA arma una planilla base: tipo de norma × jurisdicción (Nación, Provincia de Tucumán, San Miguel de Tucumán), con trámite, órgano, mayoría, plazo, fuente oficial y tipo de control de cada requisito (automático, asistido o humano; ver VISION.md, principio 1). **IA**
- [ ] Sesión de trabajo del sábado 12: revisar la planilla fila por fila. **FED + IA**
- [ ] Completar lo que falte con la Constitución provincial, la Carta Orgánica municipal y los reglamentos internos de la Legislatura y el Concejo. **FED**
- [ ] Marcar qué tipos de norma admiten consulta "antes del debate" en cada cámara. **FED**
- [ ] Guardar el catálogo en el repo (`config/` o `docs/`) para que la ingesta lo use. **IA**

**Terminado cuando:** FED aprueba el catálogo y queda en el repo.

## E2. Piloto en San Miguel de Tucumán: primera versión de la app real

**Objetivo:** el piloto no es una prueba sobre el boceto, es la app real en su
versión más simple. Pocas normas reales de Tucumán, recorridas de punta a
punta, en una app web que la gente usa desde el celular y que guarda las
respuestas. Lo que se construye acá es la base que después recibe el voto con
DNI (E5); no se tira nada.

Circuito: fuente oficial → descarga → clasificación → ficha con citas →
auditoría → revisión humana → publicación en la app → cuestionario de
conocimiento → opinión → resultados.

Qué entra y qué no:

- **Entra:** fichas revisadas, cuestionario de conocimiento, encuesta de
  opinión, resultados agregados, página de transparencia (fuentes, código,
  costos).
- **No entra todavía:** validación de identidad. Las encuestas se muestran
  claramente como "no validadas" y cada respuesta lleva solo un control
  básico contra duplicados, sin guardar datos personales.

Tareas:

- [ ] Elegir de 5 a 10 normas reales: algunas del Boletín Oficial de Tucumán, de la Legislatura y del Concejo Deliberante, y 1 o 2 nacionales. **FED**
- [ ] Generar las fichas con la ingesta actual y corregir lo que falle. **IA**
- [ ] Revisión humana de cada ficha: que las citas existan y que no haya lenguaje valorativo. **FED**
- [ ] Pasar el boceto a una app web real, que se vea bien en el celular y guarde las respuestas. **IA**
- [ ] Cargar las fichas aprobadas con su cuestionario y su encuesta. **IA**
- [ ] Página de transparencia: fuentes, código abierto y costos. **IA**
- [ ] Probar el circuito entero en celulares de distintas gamas. **COMP**
- [ ] Anotar tiempos y costo por ficha (tiempo de revisión, costo de IA). **IA**
- [ ] Abrir la app primero al grupo de validación (E3) y después a todo Tucumán. **FED**

**Terminado cuando:** la app está publicada, las normas elegidas pasan por todo el circuito sin pasos a mano que no estén documentados y las respuestas quedan guardadas.

## E3. Validación de la app del piloto con 10 a 20 personas

**Objetivo:** antes de abrirla a todo Tucumán, confirmar que un vecino común
entiende las fichas, se anima a responder el cuestionario y confía en el
resultado. Se hace con la app del piloto, no con el boceto.

- [ ] Armar una guía corta de prueba: 3 tareas para hacer y 5 preguntas al final. **IA**
- [ ] Conseguir de 10 a 20 personas variadas (edad, nivel de estudio, postura política). **FED + COMP**
- [ ] Hacer las pruebas, mirando sin ayudar y anotando dónde se traban. **COMP**
- [ ] Juntar los resultados en un informe corto con los cambios a hacer. **IA**
- [ ] Decidir qué cambios entran antes de abrir la app a todo el público. **FED**

**Terminado cuando:** hay informe, los cambios aprobados están en la app y se puede abrir al público.

## E4. Asociación civil (en paralelo)

**Objetivo:** tener una persona jurídica que pueda contratar la validación de
identidad, inscribir las bases de datos ante la AAIP y pagar los costos de IA.
Trámite ante la Dirección de Personas Jurídicas de Tucumán, de 2 a 6 meses.
No frena las etapas E1, E2 ni E3.

- [ ] Registrar la marca "Lupa Ciudadana" en el INPI (clases 9, 35, 38, 41, 42 y 45) y los dominios lupaciudadana.org.ar y lupaciudadana.ar. **FED**
- [ ] Definir el objeto social, neutral y apartidario (informar sobre la actividad pública y facilitar la participación ciudadana). **FED + IA**
- [ ] Conseguir los miembros de la comisión directiva y el órgano de fiscalización que exige la ley. **FED**
- [ ] Redactar el estatuto con el modelo de la Dirección de Personas Jurídicas. **FED + IA**
- [ ] Presentar el trámite y seguirlo. **FED**
- [ ] Al tener personería: CUIT, cuenta bancaria e inscripción ante la AAIP. **FED**

**Terminado cuando:** la asociación está inscripta y tiene CUIT.

## E5. Voto validado con DNI

Se suma sobre la misma app del piloto. Arranca recién con la asociación
inscripta y con PR 17 aprobado.

- [ ] Elegir y contratar el proveedor de validación (DNI + prueba de vida contra RENAPER). **FED**
- [ ] Inscribir la base ante la AAIP. **FED**
- [ ] Implementar los tokens anónimos (firma ciega) y el registro de votos público y auditable. **IA**
- [ ] Restringir el voto por domicilio del DNI. **IA**
- [ ] Auditoría externa antes de abrir el voto. **FED** (consigue a quien audita)

**Terminado cuando:** una persona real valida su DNI, vota de forma anónima y puede comprobar que su voto está en el recuento.

---

## Próximas 2 semanas (9 al 23 de diciembre)

### Federico
- [ ] Sumar al compañero como colaborador del repo.
- [ ] Revisar y mergear PR 17.
- [ ] Sábado 12: sesión del catálogo de requisitos legales.
- [ ] Completar el catálogo con la Constitución de Tucumán, la Carta Orgánica de San Miguel de Tucumán y los reglamentos de la Legislatura y el Concejo.
- [ ] Elegir las 5 a 10 normas del piloto.
- [ ] Buscar "Lupa Ciudadana" en el INPI, registrar lupaciudadana.org.ar en NIC Argentina y crear el mail del proyecto.
- [x] Renombrar el repositorio a `lupa-ciudadana`.
- [ ] Averiguar en la Dirección de Personas Jurídicas de Tucumán los requisitos y el modelo de estatuto.

### Compañero
- [ ] Aceptar la invitación al repo.
- [ ] Recorrer el boceto completo en el celular y anotar todo lo que no se entienda o falle.
- [ ] Leer VISION.md y esta hoja de ruta, y marcar lo que no le cierre.
- [ ] Pensar 5 a 10 personas para la validación de enero.

### Claude
- [ ] Armar la planilla base del catálogo legal antes del sábado 12.
- [ ] Pasar el catálogo aprobado al repo.
- [ ] Generar las fichas del piloto apenas estén elegidas las normas.
- [ ] Corregir el boceto con lo que encuentre el compañero; esos cambios pasan directo a la app del piloto.
- [ ] Proponer cómo se arma la app del piloto (tecnología, hosting gratuito, cómo guarda respuestas sin datos personales).
- [ ] Borrador de objeto social y guía de prueba para la validación.

## Cómo se actualiza este plan

- Cada vez que se cierra una tarea se marca la casilla en un PR.
- Cada vez que se cierra un hito se actualiza "Dónde estamos" y la fecha de arriba.
- Si una etapa se atrasa, se corre la fecha y se anota el motivo; no se borra la fecha original.
