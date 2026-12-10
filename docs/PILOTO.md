# Piloto de San Miguel de Tucumán: la app

Primera versión de la app real (etapa E2 de [ROADMAP.md](ROADMAP.md)). Web
pensada para el celular, sin instalar nada.

- **Dirección:** https://fedemdq82.github.io/lupa-ciudadana/app/
- **Código:** `docs/app/` (lo que ve la gente), `piloto/` (fichas y servidor).

## Qué hace

1. **Inicio:** lista de normas reales publicadas en el Boletín Oficial de Tucumán.
2. **Ficha:** qué dice la norma en palabras simples. Cada frase tiene el botón
   "Ver qué dice el texto oficial" con la cita textual, más el enlace al
   Boletín Oficial, el texto completo y su huella SHA-256.
3. **Tres preguntas** (fácil, media, difícil) para ver si se entendió. Se
   pueden saltear: nadie se queda sin opinar.
4. **Opinión:** de acuerdo / no estoy de acuerdo / sin posición, en orden al
   azar. Marcada como **no validada**.
5. **Resultados:** se ven recién después de opinar, en total y según cuántas
   preguntas acertó cada grupo.
6. **Cómo funciona:** fuentes, qué se guarda, por qué es "no validada", código.
7. **Agenda ciudadana (provisoria):** proyectos de ley presentados en
   Diputados, el Senado y la Legislatura de Tucumán que todavía no se votaron. La
   persona elige sus temas y marca hasta 3 prioridades por tema, con "Lo
   quiero" o "Lo quiero y propongo cómo pagarlo". Incluye la lista de
   prioridades y una pantalla sobre la iniciativa popular con enlace a la
   Cámara Nacional Electoral. Las reglas son las de
   [DECISIONES-ABIERTAS.md](DECISIONES-ABIERTAS.md), temas 1, 2, 3 y 6.

## Qué se guarda

Por respuesta: fecha, norma, opinión, aciertos, cantidad de preguntas y un
número al azar que genera cada celular (sirve para no contar dos veces y para
poder cambiar la opinión). No se guarda nombre, DNI, teléfono, mail, ubicación
ni IP.

Por cada prioridad de la agenda: fecha, proyecto, tema, tipo de apoyo, de
dónde saldría la plata (si se eligió) y el mismo número al azar del celular.

### Datos de la agenda

`docs/app/datos/agenda.json` se arma sin IA con `python -m piloto.agenda`, a
partir del histórico oficial (`historico/hcdn_proyectos.csv.gz`, los giros a
comisión de Diputados, `historico/senado_proyectos.csv.gz` y
`historico/tucuman_expedientes.csv.gz`). El buscador del Senado no informa a
qué comisión va cada proyecto: para esos, el tema sale de palabras del título
(`tema_por_palabras` en `config/agenda.yaml`) y la app lo aclara. Las reglas
(desde qué fecha, qué se descarta por ceremonial, "a quién afecta" y las
fuentes de pago) están en `config/agenda.yaml`. Cuando se actualiza el
histórico, hay que volver a correr el comando; la prueba
`tests/test_agenda.py` avisa si quedó desactualizado.

## Las fichas

Están en [`piloto/fichas.yaml`](../piloto/fichas.yaml), una por norma, en
texto fácil de leer y corregir. Para publicarlas:

```bash
python -m piloto     # verifica cada cita contra el texto oficial y escribe docs/app/datos/normas.json
```

Si una cita no aparece tal cual en el documento descargado por la ingesta, no
se escribe nada y se avisa cuál falla. Las pruebas (`pytest`) hacen el mismo
control en cada PR.

**Revisión humana (FED):** cada ficha tiene `revisada: false`. La app la
muestra con la etiqueta "Borrador: falta revisión humana". Al revisarla
(que las citas digan lo que la ficha dice y que no haya lenguaje valorativo),
cambiar a `revisada: true` y volver a correr `python -m piloto`.

Normas del piloto (Boletín Oficial de Tucumán N° 31.337, 4/12/2026):

| Ficha | Norma |
|---|---|
| Lengua de Señas Argentina | Ley 10.028 |
| Enfermedades Poco Frecuentes | Ley 10.029 |
| "Ley Joaquín", seguridad de arcos y aros | Ley 10.030 |
| Rana Marsupial, Monumento Natural | Ley 10.031 |
| Prórroga del plan de pagos de impuestos | Decreto 2974/3 (MEyP) |
| Plan de pagos para empresas de colectivos | Decreto 2975/3 (MEyP) |
| $8.300 millones al subsidio de colectivos | Decreto 2898/3 (SH) |

Quedaron afuera: las leyes 10.032 y 10.033 (modifican otras leyes sin decir
qué regulan, y la ficha no podría explicarlas solo con el documento), los
decretos de cesantías policiales (tienen nombres y DNI de personas) y los
proyectos nacionales del Senado (la ingesta todavía no trae su texto).
Del Concejo Deliberante y la Legislatura no hubo publicaciones nuevas en esos
días.

## Conectar la planilla (para juntar las respuestas de todos)

Sin esto la app anda en **modo prueba**: cada celular guarda solo lo suyo.
Se hace una vez, en unos 10 minutos, con una cuenta de Google:

1. Abrir https://sheets.new (crea una planilla nueva). Ponerle de nombre
   "Lupa Ciudadana · respuestas del piloto".
2. Menú **Extensiones → Apps Script**.
3. Borrar lo que aparece y pegar todo el contenido de
   [`piloto/apps-script/Codigo.gs`](../piloto/apps-script/Codigo.gs). Guardar (ícono de disquete).
4. Botón azul **Implementar → Nueva implementación**. En el engranaje elegir
   **Aplicación web**. Completar:
   - Ejecutar como: **Yo**
   - Quién tiene acceso: **Cualquier usuario**
5. **Implementar**, y aceptar los permisos (Google avisa que la app "no está
   verificada": tocar *Configuración avanzada → Ir a … (no seguro)*; es el
   script propio).
6. Copiar la **URL de la aplicación web** (termina en `/exec`) y pegarla en
   [`docs/app/config.js`](app/config.js), en `servidor: ''`. O pasársela a
   Claude para que la cargue.

Las respuestas aparecen en la pestaña `respuestas` de la planilla, y las prioridades de la agenda en la pestaña `apoyos`. Si se
cambia el código del script, hay que hacer *Implementar → Gestionar
implementaciones → editar → Versión nueva*, así la URL no cambia.

## Lo que sigue

- Revisión humana de las 7 fichas (FED).
- Probar en celulares de distintas gamas (COMP).
- Validación con 10 a 20 personas (E3).
- Voto validado con DNI sobre esta misma app (E5).
