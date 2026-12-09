# Hoja de ruta

Plan de trabajo del proyecto, armado como un plan de obra: etapas, hitos,
responsables y criterio de terminado. Se actualiza cada vez que cerramos un
hito. Las fechas son estimadas: hoy somos dos personas y no hay plazo fijo.

Última actualización: 9 de diciembre de 2026.

## Responsables

| Sigla | Quién | Qué lleva |
|---|---|---|
| **FED** | Federico | Lo legal, las fuentes oficiales y los contactos (organismos, expertos, vecinos para las pruebas). Decide. |
| **COMP** | El compañero | Revisa y prueba el boceto, busca errores y cosas que no se entienden. |
| **IA** | Claude | Lo técnico: ingesta, fichas, boceto, app, documentación. |

## Dónde estamos

- ✅ Misión, visión y principios ([VISION.md](VISION.md)).
- ✅ Ingesta diaria de fuentes oficiales, nacionales y de Tucumán ([INGESTA.md](INGESTA.md)).
- ✅ Separadores por categoría e importancia ([SEPARADORES.md](SEPARADORES.md)).
- ✅ Comparativa con plataformas parecidas ([COMPARATIVA.md](COMPARATIVA.md)).
- ✅ Boceto clickeable con debate, "cómo pagarlo", presupuestos, pedido de
  acceso a la información y panel de auditoría ([boceto/](boceto/index.html)).
  PR 19 y PR 20 ya están mergeados.
- ⏳ Bases de identidad, registro de votos y datos personales: PR 17, en revisión.

## Cronograma resumido

| Etapa | Qué | Responsable principal | Inicio | Fin estimado | Depende de |
|---|---|---|---|---|---|
| E0 | Arranque y orden del equipo | FED | 9 dic | 15 dic | — |
| E1 | Catálogo de requisitos legales | FED (IA arma la base) | 12 dic | 23 dic | E0 |
| E2 | Piloto chico en San Miguel de Tucumán | IA (FED elige normas) | 16 dic | fines de enero | E1 |
| E3 | Validación del boceto con 10 a 20 personas | COMP + FED | enero | febrero | E2 (puede solaparse) |
| E4 | Asociación civil | FED | diciembre | 2 a 6 meses | Corre en paralelo, no frena nada |
| E5a | App real: fichas y encuestas simples | IA | febrero | marzo | E2 y E3 |
| E5b | App real: voto validado con DNI | IA + FED | cuando cierre E4 | — | E4, PR 17, inscripción ante la AAIP |

```
          dic        ene        feb        mar        abr ...
E0  ███
E1    ██████
E2       ████████████
E3              ██████████
E4  ████████████████████████████████████  (paralelo, 2 a 6 meses)
E5a                       ██████████
E5b                                  ░░░░░░ (arranca al cerrar E4)
```

## Hitos

| Hito | Qué tiene que estar | Fecha objetivo |
|---|---|---|
| H1 | Compañero con acceso al repo y PR 17 revisado | 15 dic |
| H2 | Catálogo de requisitos legales aprobado por FED | 23 dic |
| H3 | Circuito completo del piloto con normas reales de Tucumán | fines de enero |
| H4 | Informe de la validación con 10 a 20 personas | febrero |
| H5 | Asociación civil inscripta | entre febrero y junio |
| H6 | App publicada con fichas y encuestas simples | marzo |
| H7 | Primer voto validado con DNI | después de H5 |

---

## E0. Arranque (esta semana)

**Objetivo:** dejar el equipo y el repositorio en orden para trabajar de a dos.

- [x] Mergear PR 19 (debate, "cómo pagarlo" y pantalla 9 de presupuestos). **IA/FED**
- [ ] Sumar al compañero como colaborador del repo: en GitHub, *Settings → Collaborators → Add people*, con su usuario. **FED**
- [ ] Revisar y mergear PR 17 (bases de identidad, registro de votos y datos personales). **FED**
- [ ] Mergear este PR con la hoja de ruta. **FED**
- [ ] Pasarle al compañero el enlace del boceto y esta hoja de ruta. **FED**

**Terminado cuando:** el compañero puede abrir el repo y el boceto, y PR 17 está decidido.

## E1. Catálogo de requisitos legales (sábado 12 de diciembre)

**Objetivo:** saber, para cada tipo de norma y cada jurisdicción, qué pasos
sigue, quién la vota, qué mayoría necesita y dónde se publica. Sin esto las
fichas y las etapas de consulta (ingreso, antes del debate, después de la
votación) no se pueden armar bien.

- [ ] IA arma una planilla base: tipo de norma × jurisdicción (Nación, Provincia de Tucumán, San Miguel de Tucumán), con trámite, órgano, mayoría, plazo y fuente oficial. **IA**
- [ ] Sesión de trabajo del sábado 12: revisar la planilla fila por fila. **FED + IA**
- [ ] Completar lo que falte con la Constitución provincial, la Carta Orgánica municipal y los reglamentos internos de la Legislatura y el Concejo. **FED**
- [ ] Marcar qué tipos de norma admiten consulta "antes del debate" en cada cámara. **FED**
- [ ] Guardar el catálogo en el repo (`config/` o `docs/`) para que la ingesta lo use. **IA**

**Terminado cuando:** FED aprueba el catálogo y queda en el repo.

## E2. Piloto chico: San Miguel de Tucumán

**Objetivo:** recorrer el circuito completo con pocas normas reales, de punta
a punta, antes de crecer.

Circuito: fuente oficial → descarga → clasificación → ficha con citas →
auditoría → revisión humana → publicación en el boceto → encuesta de
conocimiento → opinión → resultados.

- [ ] Elegir de 5 a 10 normas reales: algunas del Boletín Oficial de Tucumán, de la Legislatura y del Concejo Deliberante, y 1 o 2 nacionales. **FED**
- [ ] Generar las fichas con la ingesta actual y corregir lo que falle. **IA**
- [ ] Revisión humana de cada ficha: que las citas existan y que no haya lenguaje valorativo. **FED**
- [ ] Cargar las fichas aprobadas en el boceto, con su cuestionario. **IA**
- [ ] Probar el circuito entero en el celular. **COMP**
- [ ] Anotar tiempos y costo por ficha (tiempo de revisión, costo de IA). **IA**

**Terminado cuando:** las normas elegidas pasan por todo el circuito sin pasos a mano que no estén documentados.

## E3. Validación del boceto con 10 a 20 personas

**Objetivo:** confirmar que un vecino común entiende las fichas, se anima a
responder el cuestionario y confía en el resultado.

- [ ] Armar una guía corta de prueba: 3 tareas para hacer y 5 preguntas al final. **IA**
- [ ] Conseguir de 10 a 20 personas variadas (edad, nivel de estudio, postura política). **FED + COMP**
- [ ] Hacer las pruebas, mirando sin ayudar y anotando dónde se traban. **COMP**
- [ ] Juntar los resultados en un informe corto con los cambios a hacer. **IA**
- [ ] Decidir qué cambios entran en la app real. **FED**

**Terminado cuando:** hay informe y lista de cambios aprobada.

## E4. Asociación civil (en paralelo)

**Objetivo:** tener una persona jurídica que pueda contratar la validación de
identidad, inscribir las bases de datos ante la AAIP y pagar los costos de IA.
Trámite ante la Dirección de Personas Jurídicas de Tucumán, de 2 a 6 meses.
No frena las etapas E1, E2, E3 ni E5a.

- [ ] Definir el objeto social, neutral y apartidario (informar sobre la actividad pública y facilitar la participación ciudadana). **FED + IA**
- [ ] Conseguir los miembros de la comisión directiva y el órgano de fiscalización que exige la ley. **FED**
- [ ] Redactar el estatuto con el modelo de la Dirección de Personas Jurídicas. **FED + IA**
- [ ] Presentar el trámite y seguirlo. **FED**
- [ ] Al tener personería: CUIT, cuenta bancaria e inscripción ante la AAIP. **FED**

**Terminado cuando:** la asociación está inscripta y tiene CUIT.

## E5. App real

### E5a. Fichas y encuestas simples

Sin identidad validada. Sirve para crecer, medir interés y pulir las fichas.

- [ ] Pasar el boceto a una app web real, que se vea bien en el celular. **IA**
- [ ] Publicar las fichas revisadas del piloto. **IA**
- [ ] Encuesta simple por asunto, con cuestionario de conocimiento, marcada claramente como "no validada". **IA**
- [ ] Página de transparencia: fuentes, código abierto y costos. **IA**
- [ ] Prueba final en celulares de distintas gamas. **COMP**

**Terminado cuando:** la app está publicada y las encuestas funcionan.

### E5b. Voto validado con DNI

Arranca recién con la asociación inscripta y con PR 17 aprobado.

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
- [ ] Revisar y mergear PR 17 y este PR.
- [ ] Sábado 12: sesión del catálogo de requisitos legales.
- [ ] Completar el catálogo con la Constitución de Tucumán, la Carta Orgánica de San Miguel de Tucumán y los reglamentos de la Legislatura y el Concejo.
- [ ] Elegir las 5 a 10 normas del piloto.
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
- [ ] Corregir el boceto con lo que encuentre el compañero.
- [ ] Borrador de objeto social y guía de prueba para la validación.

## Cómo se actualiza este plan

- Cada vez que se cierra una tarea se marca la casilla en un PR.
- Cada vez que se cierra un hito se actualiza "Dónde estamos" y la fecha de arriba.
- Si una etapa se atrasa, se corre la fecha y se anota el motivo; no se borra la fecha original.
