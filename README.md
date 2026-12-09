# encuestas-libres
Plataforma ciudadana para informarse sobre leyes y decretos argentinos a partir de fuentes oficiales, evaluar el propio conocimiento y votar con identidad validada por biometría.

Misión, visión y principios del proyecto: [docs/VISION.md](docs/VISION.md). Bases de identidad, votos y datos personales: [docs/BASES.md](docs/BASES.md).

## Estado

- **Paso 2, ingesta de fuentes oficiales:** en este repositorio. Descarga a diario normas y proyectos, los clasifica y genera borradores de ficha con cita textual al documento oficial. Ver [docs/INGESTA.md](docs/INGESTA.md).
- Paso 3, prototipo web: pendiente.
- Paso 4, identidad real y transparencia: pendiente.

## Probarlo en tu computadora

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q                                  # pruebas sin internet
python -m ingesta descargar --prueba       # mira las fuentes reales sin guardar nada
```
