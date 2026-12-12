# Motor de autoaprendizaje

La idea: que la app entienda cada vez mejor lo que pasa en el Congreso y el
Boletín, y lo cuente en palabras de Doña Rosa y del pibe de la esquina, **sin
que la IA decida nada sobre los datos**. Todo lo procesan scripts abiertos que
cualquiera puede leer y criticar. La IA solo propone mejoras a esos scripts y a
sus reglas, y una persona las acepta o no.

## Las tres partes

| Parte | Qué hace | Usa IA | Cuándo |
|---|---|---|---|
| Reglas | Ponen el tema de la vida diaria (`config/temas_cotidianos.yaml`) y pasan los títulos a palabras simples (`config/glosario.yaml`, `datos/aprendizaje/leyes.json`). | No | Todos los días, con la lectura diaria |
| Motor que aprende | Repasa hacia atrás todo el histórico (más de 170.000 títulos), mide cuánto aciertan las reglas y propone reglas nuevas. | No | Domingos 9:00, solo |
| Revisión con IA | Claude lee lo que el motor no resolvió y mejora las reglas, el glosario y el código del decodificador. | Sí | Cuando vos quieras, con un botón |

Lo que proponen el motor y la IA llega siempre como un **PR**: lo mirás en
*Files changed* y, si te parece bien, lo aceptás. Nada cambia solo.

## Cómo aprende sin IA

Diputados manda cada proyecto a una comisión (Deportes, Previsión Social,
Transporte...). Eso lo deciden personas de la Cámara y dice de qué trata el
proyecto. El motor usa los proyectos de 2021 a hoy como ejemplos resueltos:

1. **Palabras nuevas.** Busca palabras del título que casi siempre van con un
   tema (por ejemplo "campeón" con Deporte) y que las reglas no tienen. Las
   prueba igual que la app y solo propone las que hacen que más títulos queden
   bien. Las "seguras" (aciertan 90% o más y arreglan 10 títulos o más) entran
   solas en el PR del domingo.
2. **Palabras flojas.** Marca palabras de las reglas que aciertan poco. Ejemplo
   real: "colectivo" manda a Transporte los proyectos de "convenio colectivo",
   que son de Trabajo.
3. **Leyes por número.** Aprende que la "Ley 20.628" es la de Ganancias porque
   muchos títulos lo dicen juntos. Hoy reconoce más de 1.500 leyes.
4. **Glosario.** Junta abreviaturas ("cdad.", "expte.") y comienzos de título
   ("Solicitar al Poder Ejecutivo...") que todavía no se traducen.

Cada domingo deja en `datos/aprendizaje/`:

- `informe.md`: para leer. Cuánto se entiende, qué propone y por qué.
- `historial.csv`: una línea por corrida, para ver si cada vez se entiende más.
- `leyes.json`, `propuestas.json`, `dudosos.json`: lo mismo, para los programas.

## También las compras

El mismo motor aprende los rubros de las compras del Estado
(`config/rubros_compras.yaml`). Los ejemplos son las compras del portal de
Tucumán que traen rubro oficial: el Estado ya dice "MEDICAMENTOS" o
"ALQUILER DE VEHICULOS", y eso se traduce a un rubro de la vida diaria. Con
esos ejemplos se proponen palabras para reconocer el rubro de las compras que
no lo traen (las del Boletín Oficial). El domingo, antes de aprender, un paso
baja el listado del portal (`python -m compras listado`) en el runner en
Argentina. Ver docs/COMPRAS.md.

## Revisión con IA (opcional)

1. Cargá la llave una vez: en GitHub, Settings → Secrets and variables →
   Actions → New repository secret, nombre `CLAUDE_CODE_OAUTH_TOKEN` (se genera
   en tu PC con `claude setup-token`).
2. Actions → **Autoaprendizaje** → Run workflow → modo `ia`. Conviene
   hacerlo cuando se renuevan los tokens (por ejemplo, el domingo).
3. Claude sigue las instrucciones de `prompts/aprendizaje_ia.md`: solo puede
   tocar las reglas, el glosario y el código del decodificador, tiene que
   correr las pruebas y no puede bajar el acierto. Lo que cambió lo explica en
   la descripción del PR.

Sin la llave, el modo `ia` hace lo mismo que el modo gratis y avisa.

Para que el robot pueda abrir PRs: Settings → Actions → General → Workflow
permissions → tildar **Allow GitHub Actions to create and approve pull
requests**. Si no está tildado, el robot igual deja la rama lista y en la
corrida aparece el enlace para abrir el PR con un clic.

## Probarlo en tu computadora

```bash
python -m aprendizaje repasar                     # repasa todo (unos 20 segundos)
python -m aprendizaje probar "Modificación del artículo 245 de la Ley 20.744" --tipo ley
python -m aprendizaje aplicar                     # pasa las palabras seguras a las reglas
```

Qué etiqueta usa cada comisión y qué tan seguro tiene que estar el motor para
proponer algo: `config/aprendizaje.yaml`.
