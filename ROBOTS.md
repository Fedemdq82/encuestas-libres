# Los robots de Lupa Ciudadana

Cuatro programas mantienen la app al día solos. Este es el único lugar donde están
todos juntos. Los horarios son de Argentina.

| Robot | Qué hace | Dónde corre | Cuándo | Archivo |
|---|---|---|---|---|
| Lectura diaria | Baja el Boletín Oficial de la Nación y de Tucumán, el Senado, Diputados, la Legislatura y el Concejo de San Miguel; arma las fichas de la app. | Tu PC en Argentina (runner propio) | Lunes a viernes, 8:17 | `.github/workflows/ingesta-diaria.yml` |
| Congreso | Baja senadores y diputados, los proyectos que firmó cada uno y cómo votó cada uno en cada votación; arma "Qué hace cada legislador". Solo baja lo nuevo. | Tu PC en Argentina (runner propio) | Lunes a viernes, 10:37 | `.github/workflows/congreso.yml` |
| Compras del país | Baja las adjudicaciones de la tercera sección del Boletín Oficial de la Nación y arma "En qué gasta el Estado" para el país. | Servidores de GitHub | Lunes a viernes, 9:00 | `.github/workflows/compras-nacion.yml` |
| Guardián | Revisa a los otros dos y a sí mismo: que hayan arrancado, que no hayan fallado y que cada fuente siga trayendo datos. Escribe el estado que muestra la app y abre un aviso (issue) que te llega por mail. | Servidores de GitHub | Cada 2 horas y apenas termina cada uno de los otros dos | `.github/workflows/guardian.yml` |

| Autoaprendizaje | Repasa todo el histórico, mide cuánto aciertan las reglas de temas y de lenguaje simple y propone reglas nuevas. Sin IA. Lo que aprende llega como PR para revisar. Ver `docs/APRENDIZAJE.md`. | Servidores de GitHub | Domingos, 9:00 | `.github/workflows/aprendizaje.yml` |

La revisión con IA del autoaprendizaje se corre a mano: Actions → Autoaprendizaje → Run workflow → modo `ia` (necesita el secreto `CLAUDE_CODE_OAUTH_TOKEN`).

Además hay un robot que se corre a mano, una vez:

| Robot | Qué hace | Dónde corre | Cómo |
|---|---|---|---|
| Histórico del Boletín | Trae normas viejas, del mes más nuevo al más viejo, y guarda después de cada mes. No usa IA ni gasta tokens: las normas viejas se listan con su título oficial y el enlace. No mueve la lectura diaria. Si el sitio no tiene nada en 3 meses seguidos, termina solo. | Tu PC en Argentina (runner propio) | Actions → "Cargar histórico del Boletín" → Run workflow. Elegís la fuente (`boletin_oficial` para Nación, `boletin_tucuman` para Tucumán) y el mes más viejo (por ejemplo 2026-01). Una corrida por fuente. Se puede volver a correr: lo ya traído no se baja de nuevo. |

Por qué la lectura diaria corre en tu PC: varios sitios del Estado (Diputados,
por ejemplo) solo aceptan conexiones desde Argentina. Las compras del país y el
guardián corren en GitHub porque el Boletín nacional responde bien desde ahí y
porque el guardián tiene que poder avisar aunque tu PC esté apagada.

## Dónde ver si andan

- En la app: pantalla **Estado de los datos** (tocá el renglón verde o rojo de
  arriba). Cada robot aparece en verde (anda bien) o rojo (hay que mirarlo),
  con la última vez que corrió y un enlace a esa corrida.
- En GitHub: pestaña **Actions** del repositorio.
- Por mail: si hay un problema, el guardián abre un issue con la etiqueta
  `guardian` y te menciona. Lo cierra solo cuando se arregla.

## Qué hacer si falla

**Lectura diaria en rojo**

1. Si dice que la corrida está "esperando en la cola": tu PC está apagada,
   suspendida o sin internet. Prendela y fijate que el servicio del runner
   esté andando (en PowerShell como administrador:
   `Get-Service actions.runner.* | Restart-Service`).
2. Si dice que terminó con error: abrí el enlace "ver", buscá el paso en rojo y
   pasale el texto del error a Claude.
3. Para correrla a mano: Actions → Ingesta diaria → Run workflow.

**Compras del país en rojo**

1. Abrí el enlace "ver" y mirá el paso en rojo. Lo más común es que el Boletín
   esté caído un rato: esperá a la corrida del día siguiente.
2. Para correrla a mano: Actions → Compras nacionales → Run workflow. Podés
   elegir cuántos días hacia atrás buscar (por defecto 5). Lo que ya bajó se
   guarda día por día, así que si se corta no se pierde nada.

**Congreso en rojo**

1. Si dice "esperando en la cola": igual que la lectura diaria, la PC está
   apagada o sin internet.
2. Si terminó con error: abrí "ver" y buscá el paso en rojo. Si dice que el
   sitio "solo acepta conexiones desde Argentina", fijate que la VPN de la PC
   esté apagada. Lo ya bajado no se pierde y la app sigue mostrando lo último.
3. Para correrlo a mano: Actions → Congreso → Run workflow.

**Guardián en rojo**

El guardián se revisa a sí mismo en la corrida siguiente. Si su última corrida
falló, abrí el enlace y mirá el error. Para correrlo a mano: Actions → Guardián
→ Run workflow.

**Ningún robot corrió en todo el día**

GitHub a veces atrasa o saltea las corridas programadas. El guardián dispara a
mano la lectura diaria y las compras si pasan 2 horas sin que arranquen. Si el
guardián tampoco corrió, revisá en Actions que los workflows no estén
desactivados (GitHub los apaga si el repositorio pasa 60 días sin cambios).

## Para cambiar algo

- Horarios: la línea `cron` de cada workflow (está en hora UTC: 11:17 UTC son
  8:17 en Argentina). Si cambiás un horario, actualizá también el campo
  `cuando` en `config/guardian.yaml` y esta tabla.
- Qué vigila el guardián y con cuánta tolerancia: `config/guardian.yaml`.
- Más detalle técnico: `docs/INGESTA.md` (lectura diaria y guardián) y
  `docs/COMPRAS.md` (compras).
