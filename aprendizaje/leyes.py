"""Aprender el nombre común de las leyes que se citan por número.

Los títulos dicen "Ley 20628" y nadie sabe qué es. Pero muchos otros títulos
dicen "Impuesto a las ganancias - Ley 20628 - Modificación": de ahí se aprende
que la 20.628 es la de Ganancias. También se usa el Boletín (Infoleg), que da
el tema de cada ley nueva, y el sumario de leyes de Diputados.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from piloto.cotidiano import _plano

NUM = r"(\d{1,2}\.?\d{3})"
# "Impuesto a las ganancias - Ley 20628 - ..." (formato de Diputados)
SEGMENTO_LEY = re.compile(r"ley\s+(?:n[°º.]?\s*)?" + NUM + r"\.?", re.I)
# "Ley de Contrato de Trabajo 20.744", "Ley de Tránsito N° 24.449"
LEY_DE_NOMBRE = re.compile(r"\bley (?:nacional )?(de[l]? [a-záéíóúüñ ,]{4,70}?),? (?:n[°º.]?\s*)?" + NUM + r"\b")
# "Ley 24.449 de Tránsito"
LEY_NUM_DE = re.compile(r"\bley (?:n[°º.]?\s*)?" + NUM + r",? (de[l]? [a-záéíóúüñ ]{4,60}?)(?=[,.;:()\-]| y | sobre | en | para |$)")
GENERICO = re.compile(r"^(?:de[l]? )?(?:la |el )?(?:modificaci|derogaci|sustituci|incorporaci|reforma|prorroga|articulo|fecha|su |sus )")


def _limpiar(nombre: str) -> str:
    n = re.sub(r"\s+", " ", nombre).strip(" .,-;:")
    n = re.sub(r"^(?:ley (?:de|del) |de |del )", "", n)
    return n


def _numero(n: str) -> str:
    return n.replace(".", "")


def _votar(votos, formas, num: str, texto: str) -> None:
    """Cuenta un nombre por su forma sin acentos, pero guarda cómo se escribe."""
    forma = _limpiar(texto.lower())
    clave = _plano(forma)
    votos[_numero(num)][clave] += 1
    formas[clave][forma] += 1


def aprender(titulos: list[dict], sumario=(), minimo: int = 2) -> dict[str, dict]:
    """numero -> {"nombre", "menciones", "fuente"}"""
    votos: dict[str, Counter] = defaultdict(Counter)
    formas: dict[str, Counter] = defaultdict(Counter)
    for t in titulos:
        bajo = re.sub(r"\s+", " ", t["titulo"].lower())
        if t["fuente"] == "diputados":
            segs = [s.strip() for s in re.split(r"\s+-\s+", t["titulo"])]
            for i, s in enumerate(segs):
                m = SEGMENTO_LEY.fullmatch(s)
                if m and i > 0 and 4 <= len(segs[i - 1]) <= 90:
                    _votar(votos, formas, m.group(1), segs[i - 1])
        for m in LEY_DE_NOMBRE.finditer(bajo):
            _votar(votos, formas, m.group(2), m.group(1))
        for m in LEY_NUM_DE.finditer(bajo):
            _votar(votos, formas, m.group(1), m.group(2))
    out: dict[str, dict] = {}
    for num, c in votos.items():
        # Juntar variantes casi iguales ("impuestos a las ganancias" y "impuesto ...")
        c = Counter({k: v for k, v in c.items() if k and not GENERICO.match(k) and len(k) >= 4})
        if not c:
            continue
        nombre, n = c.most_common(1)[0]
        total = sum(v for k, v in c.items() if k[:10] == nombre[:10])
        if total >= minimo:
            # La forma con acentos más usada, si hay alguna con acentos.
            escritas = sorted(formas[nombre].items(), key=lambda kv: (-(kv[0] != _plano(kv[0])), -kv[1]))
            out[num] = {"nombre": escritas[0][0] if escritas else nombre, "menciones": total, "fuente": "títulos de proyectos"}
    # Leyes nuevas: el Boletín da el tema; Diputados da el título de la ley.
    for t in titulos:
        num = t.get("_ley")
        if num and num not in out and t["titulo"]:
            nombre = t["titulo"].split(" - ")[0].lower().strip(" .")
            if nombre and not _plano(nombre).startswith("ley "):
                out[_numero(num)] = {"nombre": nombre[:90], "menciones": 1, "fuente": "Boletín Oficial"}
    for r in sumario:
        num = (r.get("ley") or "").strip()
        if num and num not in out and r.get("titulo"):
            out[num] = {"nombre": r["titulo"].lower()[:90].strip(" ."), "menciones": 1, "fuente": "sumario de leyes de Diputados"}
    # El tema de cada ley: el de las comisiones que estudian los proyectos que la citan.
    temas: dict[str, Counter] = defaultdict(Counter)
    cita = re.compile(r"\bley(?:es)?\s+(?:n[°º.]?\s*)?(\d{1,2})\.?(\d{3})\b", re.I)
    for t in titulos:
        if t.get("etiqueta"):
            for m in set(cita.findall(t["titulo"])):
                temas["".join(m)][t["etiqueta"]] += 1
    for num, c in temas.items():
        tema, n = c.most_common(1)[0]
        if num in out and n >= 3 and n / sum(c.values()) >= 0.7:
            out[num]["tema"] = tema
    return dict(sorted(out.items(), key=lambda kv: int(kv[0])))
