# Lupa Ciudadana

> Antes se llamaba **Encuestas Libres**.

Plataforma ciudadana para informarse sobre leyes y decretos argentinos a partir de fuentes oficiales, evaluar el propio conocimiento y votar con identidad validada por biometría.

Misión, visión y principios del proyecto: [docs/VISION.md](docs/VISION.md). Bases de identidad, votos y datos personales: [docs/BASES.md](docs/BASES.md).

Hoja de ruta (etapas, hitos y responsables): [docs/ROADMAP.md](docs/ROADMAP.md).

## Estado

- **Paso 2, ingesta de fuentes oficiales:** en este repositorio. Descarga a diario normas y proyectos, los clasifica y genera borradores de ficha con cita textual al documento oficial. Ver [docs/INGESTA.md](docs/INGESTA.md).
- **Paso 3, app del piloto de San Miguel de Tucumán:** fichas de normas reales con citas del Boletín Oficial, cuestionario, encuesta no validada y resultados. Ver [docs/PILOTO.md](docs/PILOTO.md).
- **Auditoría ciudadana de compras (prototipo):** precio por unidad de compras de Tucumán, comparado con la compra anterior del mismo ítem en tres vistas (misma época, inflación, dólar oficial). Ver [docs/COMPRAS.md](docs/COMPRAS.md).
- **Qué hace cada legislador:** mapa de provincias con los proyectos que firmó cada senador y diputado nacional y su presencia al votar; cómo votó cada uno en cada ley. Datos de los sitios oficiales del Senado y de Diputados (código en `congreso/`, robot `.github/workflows/congreso.yml`).
- **Robots que actualizan la app** (qué hace cada uno, dónde corre, a qué hora y qué hacer si falla): [ROBOTS.md](ROBOTS.md).
- Paso 4, identidad real y transparencia: pendiente.

## Probarlo en tu computadora

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                                  # pruebas sin internet
python -m ingesta descargar --prueba       # mira las fuentes reales sin guardar nada
```

## Licencia

- **Código:** [GNU AGPL-3.0 o posterior](LICENSE). Cualquiera puede usarlo, auditarlo y modificarlo; quien lo ofrezca como servicio web debe publicar sus cambios con la misma licencia.
- **Textos y datos** (fichas, resúmenes, resultados publicados): [Creative Commons BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/deed.es). Se pueden citar y reusar indicando la fuente y compartiendo con la misma licencia. Los documentos oficiales citados (Boletín Oficial, proyectos de ley) son públicos y conservan su propio régimen.
