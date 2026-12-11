"""Normas publicadas en los boletines que todavía no tienen ficha.

"Ya decidido" muestra las fichas (resumen, preguntas y citas). Mientras las
fichas no se arman solas, la app lista además el resto de las normas con su
título oficial y el enlace al Boletín, para que se vea todo lo que se publicó y
no solo lo que tiene ficha. Incluye lo traído como histórico (sin IA).

Sale de lo que ya bajó la lectura diaria (datos/items/), sin IA. No se muestra
el texto de la norma: solo el título oficial, el organismo y, en las normas
nacionales, la síntesis oficial corta del sumario.

Uso:  python -m piloto.boletin
Escribe docs/app/datos/boletin/indice.json (meses con datos) y un archivo por
mes (AAAA-MM.json), para que el celular baje solo el mes que se mira.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ITEMS = RAIZ / "datos" / "items"
NORMAS_APP = RAIZ / "docs" / "app" / "datos" / "normas.json"
SALIDA = RAIZ / "docs" / "app" / "datos" / "boletin"

# Nación: normas, no avisos, concursos ni remates.
RUBROS_NACION = ("LEYES", "DECRETOS", "RESOLUCIONES", "RESOLUCIONES GENERALES",
                 "RESOLUCIONES CONJUNTAS", "DISPOSICIONES", "RESOLUCIONES SINTETIZADAS",
                 "DISPOSICIONES SINTETIZADAS", "DECISIONES ADMINISTRATIVAS")
# Tucumán: lo de la sección de normas; fuera edictos de sociedades y varios.
RUBROS_FUERA_TUCUMAN = ("SOCIEDADES", "VARIOS", "EDICTOS", "LICITACIONES")
RE_CODIGO = re.compile(r"^[A-Z]{2,}[-\w#]*-\d{4}-[\w#-]+\s+-\s+")
RE_DATO_PERSONAL = re.compile(r"\bD\.?N\.?I\b|\bCUI[LT]\b", re.I)


def _rubro_ok(it: dict) -> bool:
    rubro = re.sub(r"\s+", " ", (it.get("extra") or {}).get("rubro") or "").strip().upper()
    if it["fuente"] == "boletin_oficial":
        return rubro in RUBROS_NACION
    return not any(rubro.startswith(x) for x in RUBROS_FUERA_TUCUMAN) and \
        (it.get("extra") or {}).get("seccion") != "avisos_generales"


def _resumen(it: dict) -> str | None:
    """Síntesis oficial corta del Boletín nacional ("Designación.", "Modificación
    de la Ley 24.144."), sin el código del expediente."""
    if it["fuente"] != "boletin_oficial":
        return None
    s = RE_CODIGO.sub("", (it.get("sumario_oficial") or "").strip())
    s = re.sub(r"\s+", " ", s).strip()
    if not s or re.fullmatch(r"[A-Z]{2,}[-\w#]*-\d{4}-[\w#-]+", s):  # solo el código
        return None
    if len(s) > 160 or RE_DATO_PERSONAL.search(s):
        return None
    return s


def _peso(n: dict) -> int:
    t = n["titulo"].upper()
    return 0 if t.startswith("LEY") else 1 if t.startswith("DECRETO") else 2


def armar(items: Path = ITEMS, normas_app: Path = NORMAS_APP) -> dict:
    """{"indice": {...}, "meses": {"AAAA-MM": {"mes": ..., "normas": [...]}}}"""
    con_ficha = set()
    if normas_app.exists():
        con_ficha = {(n.get("fuente") or {}).get("item") for n in json.loads(normas_app.read_text(encoding="utf-8"))["normas"]}
    meses: dict[str, list] = {}
    for fuente in ("boletin_oficial", "boletin_tucuman"):
        for f in sorted((items / fuente).glob("*/*.json")):
            it = json.loads(f.read_text(encoding="utf-8"))
            if it.get("tipo") != "norma_vigente" or it["id"] in con_ficha or not _rubro_ok(it):
                continue
            j = it.get("jurisdiccion") or {}
            n = {"id": it["id"], "nivel": j.get("nivel"), "fecha": it["fecha"],
                 "titulo": re.sub(r"\s+", " ", it["titulo"]).strip(), "url": it["url"]}
            if j.get("municipio"):
                n["municipio"] = j["municipio"]
            if it.get("organismo") and it["organismo"] not in n["titulo"]:
                n["organismo"] = it["organismo"]
            r = _resumen(it)
            if r:
                n["resumen"] = r
            meses.setdefault(it["fecha"][:7], []).append(n)
    salida, indice = {}, []
    for mes in sorted(meses, reverse=True):
        normas = meses[mes]
        # Primero leyes y decretos (lo que más pesa), después el resto; cada
        # grupo de lo más nuevo a lo más viejo.
        normas.sort(key=lambda n: (n["fecha"], n["id"]), reverse=True)
        normas.sort(key=_peso)
        salida[mes] = {"version": 2, "mes": mes, "normas": normas}
        cuenta = {}
        for n in normas:
            cuenta[n["nivel"]] = cuenta.get(n["nivel"], 0) + 1
        indice.append({"mes": mes, "desde": min(n["fecha"] for n in normas),
                       "hasta": max(n["fecha"] for n in normas), "cantidad": cuenta})
    return {"indice": {"version": 2, "meses": indice}, "meses": salida}


def _escribir(ruta: Path, datos: dict) -> None:
    texto = json.dumps(datos, ensure_ascii=False, separators=(",", ":")) + "\n"
    if not ruta.exists() or ruta.read_text(encoding="utf-8") != texto:
        ruta.write_text(texto, encoding="utf-8")


def main() -> int:
    datos = armar()
    SALIDA.mkdir(parents=True, exist_ok=True)
    for mes, contenido in datos["meses"].items():
        _escribir(SALIDA / f"{mes}.json", contenido)
    for f in SALIDA.glob("*.json"):  # meses que ya no tienen nada
        if f.stem != "indice" and f.stem not in datos["meses"]:
            f.unlink()
    _escribir(SALIDA / "indice.json", datos["indice"])
    total = sum(len(m["normas"]) for m in datos["meses"].values())
    print(f"{total} normas sin ficha en {len(datos['meses'])} meses → {SALIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
