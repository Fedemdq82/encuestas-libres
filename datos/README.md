# Datos de la ingesta

Esta carpeta la escribe la corrida diaria (`.github/workflows/ingesta-diaria.yml`).
No se edita a mano. Cada archivo queda en el historial de git, así que se puede
ver qué se descargó, cuándo y con qué hash.

| Carpeta | Contenido |
|---|---|
| `items/<fuente>/<AAAA-MM>/` | Una publicación oficial por archivo: datos, texto, clasificación y estado |
| `originales/<fuente>/<AAAA-MM>/` | El documento tal como lo sirvió la fuente, comprimido con gzip. `gunzip -c archivo.gz \| sha256sum` tiene que dar el `sha256` guardado en el item |
| `indices/` | Ids ya descargados de cada fuente, para no repetir pedidos |
| `fichas/` | Borradores de ficha: `.md` para leer, `.json` con citas y métricas, `.txt` con el texto exacto que vio el modelo |
| `estado/` | Hasta qué fecha llegó cada fuente |
| `corridas/` | Reporte de salud de cada día |
| `costos/` | Tokens y costo estimado de cada lote de IA, por mes |
| `compras/<jurisdicción>/originales/` | Páginas de compras adjudicadas tal como las sirvió el portal (gzip). Las lee `python -m compras` (ver docs/COMPRAS.md) |
| `referencias/` | Series oficiales usadas para comparar precios (IPC del INDEC, dólar del BCRA), con su fuente en la cabecera |
| `lotes/` | Lotes de IA enviados que todavía no terminaron |
