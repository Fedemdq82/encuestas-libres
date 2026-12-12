"""Aprender palabras para los temas de la vida diaria.

Toma los proyectos de Diputados que tienen etiqueta (el tema que sale de su
comisión) y busca palabras del título que casi siempre van con un tema y que
las reglas actuales no tienen. Las prueba igual que la app: como comienzo de
palabra, en el orden de los temas, gana el primero que coincide. Solo propone
las que hacen que más títulos queden bien de los que quedan mal.

También mide cómo andan las reglas de hoy y marca palabras que aciertan poco.
"""
from __future__ import annotations

import bisect
import re
from collections import Counter, defaultdict

import yaml

from piloto.cotidiano import CONFIG as TEMAS_CONFIG
from piloto.cotidiano import _plano

PALABRA = re.compile(r"[a-zñ]+")
CORTAS = {"de", "la", "el", "los", "las", "y", "e", "en", "del", "a", "al", "por", "para", "con",
          "que", "se", "o", "u", "su", "sus", "un", "una", "lo", "le", "les", "sobre", "segun"}


def reglas_actuales(ruta=TEMAS_CONFIG) -> dict[str, list[str]]:
    cfg = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    return {k: [_plano(p) for p in v["palabras"]] for k, v in cfg["temas"].items()}


class Clasificador:
    """Lo mismo que piloto.cotidiano.clasificar, pero solo por palabras (sin el
    tema de la comisión) y con reglas que se pueden cambiar para probar."""

    def __init__(self, reglas: dict[str, list[str]]):
        self.orden = list(reglas)
        self.reglas = reglas
        self._rx = [(k, re.compile(r"\b(?:" + "|".join(re.escape(p) for p in v) + r")")) for k, v in reglas.items() if v]

    def tema(self, plano: str) -> str | None:
        for k, rx in self._rx:
            if rx.search(plano):
                return k
        return None

    def palabra_que_decide(self, plano: str) -> tuple[str, str] | None:
        for k in self.orden:
            for p in self.reglas[k]:
                if re.search(r"\b" + re.escape(p), plano):
                    return k, p
        return None


def _tokens(plano: str) -> list[str]:
    return PALABRA.findall(plano)


def evaluar(titulos: list[dict], clas: Clasificador) -> dict:
    """Cómo andan las reglas: por fuente, cuánto se entiende (no queda en
    "otros"); con etiqueta, cuánto se acierta."""
    por_fuente: dict[str, Counter] = defaultdict(Counter)
    por_tema: dict[str, Counter] = defaultdict(Counter)
    for t in titulos:
        pred = t["_pred"]
        c = por_fuente[t["fuente"]]
        c["total"] += 1
        c["con_tema"] += pred is not None
        if t["etiqueta"]:
            c["con_etiqueta"] += 1
            c["aciertos"] += pred == t["etiqueta"]
            por_tema[t["etiqueta"]]["etiquetados"] += 1
            por_tema[t["etiqueta"]]["encontrados"] += pred == t["etiqueta"]
            if pred:
                por_tema[pred]["asignados"] += 1
                por_tema[pred]["bien_asignados"] += pred == t["etiqueta"]
    fuentes = {f: {"titulos": c["total"],
                   "entendidos": round(c["con_tema"] / c["total"], 3) if c["total"] else 0,
                   **({"acierto": round(c["aciertos"] / c["con_etiqueta"], 3), "con_etiqueta": c["con_etiqueta"]}
                      if c["con_etiqueta"] else {})}
               for f, c in sorted(por_fuente.items())}
    temas = {}
    for k in clas.orden:
        c = por_tema.get(k, Counter())
        temas[k] = {"etiquetados": c["etiquetados"],
                    "encuentra": round(c["encontrados"] / c["etiquetados"], 3) if c["etiquetados"] else None,
                    "acierta": round(c["bien_asignados"] / c["asignados"], 3) if c["asignados"] else None}
    return {"por_fuente": fuentes, "por_tema": temas}


def _candidatas(etiquetados: list[dict], minimo: int, largo: int, nunca: set[str]) -> Counter:
    df: Counter = Counter()
    for t in etiquetados:
        toks = t["_tok"]
        vistos = {w for w in toks if len(w) >= largo and w not in nunca}
        for a, b in zip(toks, toks[1:]):
            if a not in CORTAS and b not in CORTAS and len(a) >= 3 and len(b) >= 3 and not ({a, b} & nunca):
                vistos.add(f"{a} {b}")
        df.update(vistos)
    return Counter({w: n for w, n in df.items() if n >= minimo})


def proponer_palabras(titulos: list[dict], reglas: dict[str, list[str]], cfg: dict) -> list[dict]:
    """Palabras nuevas, de la más útil a la menos útil, con ejemplos."""
    p = cfg["palabras"]
    etiq = [t for t in titulos if t["etiqueta"]]
    nunca = {_plano(w) for w in p["nunca"]}
    cands = _candidatas(etiq, p["minimo_proyectos"], p["largo_minimo"], nunca)
    existentes = [w for v in reglas.values() for w in v]
    # Ya cubierta: alguna palabra de las reglas es comienzo de la candidata.
    cands = {w: n for w, n in cands.items()
             if not any(w.startswith(e) or (" " not in e and any(x.startswith(e) for x in w.split())) for e in existentes)}

    # Índice: palabra -> títulos; y vocabulario ordenado para buscar por comienzo.
    indice: dict[str, list[int]] = defaultdict(list)
    for i, t in enumerate(etiq):
        for w in set(t["_tok"]):
            indice[w].append(i)
    vocab = sorted(indice)
    orden = {k: i for i, k in enumerate(reglas)}

    def coinciden(w: str) -> set[int]:
        if " " in w:
            primero = w.split()[0]
            base = coinciden(primero)
            rx = re.compile(r"\b" + re.escape(w))
            return {i for i in base if rx.search(etiq[i]["_plano"])}
        out: set[int] = set()
        j = bisect.bisect_left(vocab, w)
        while j < len(vocab) and vocab[j].startswith(w):
            out.update(indice[vocab[j]])
            j += 1
        return out

    pred = [t["_pred"] for t in etiq]

    def medir(w: str, ids: set[int]) -> dict | None:
        cuenta = Counter(etiq[i]["etiqueta"] for i in ids)
        tema, n_tema = cuenta.most_common(1)[0]
        precision = n_tema / len(ids)
        ganancia = 0
        cambian = []
        for i in ids:
            viejo = pred[i]
            if viejo is not None and orden[viejo] <= orden[tema]:
                continue  # gana una regla anterior: no cambia nada
            ganancia += (tema == etiq[i]["etiqueta"]) - (viejo == etiq[i]["etiqueta"])
            cambian.append(i)
        return {"palabra": w, "tema": tema, "titulos": len(ids), "precision": round(precision, 3),
                "ganancia": ganancia, "_cambian": cambian}

    medidas = []
    conjuntos = {}
    for w in cands:
        ids = coinciden(w)
        if len(ids) < p["minimo_proyectos"]:
            continue
        m = medir(w, ids)
        if m["precision"] >= p["precision_minima"] and m["ganancia"] >= p["ganancia_minima"]:
            medidas.append(m)
            conjuntos[w] = ids

    # De a una: la mejor primero; después se recalcula el resto con esa aceptada,
    # así no se proponen dos palabras que arreglan los mismos títulos.
    elegidas: list[dict] = []
    por_tema: Counter = Counter()
    pendientes = sorted(medidas, key=lambda m: -m["ganancia"])[:200]
    while pendientes:
        pendientes.sort(key=lambda m: (-m["ganancia"], m["palabra"]))
        m = pendientes.pop(0)
        if m["ganancia"] < p["ganancia_minima"]:
            break
        if por_tema[m["tema"]] >= p["maximo_por_tema"]:
            continue
        por_tema[m["tema"]] += 1
        for i in m.pop("_cambian"):
            pred[i] = m["tema"]
        m["ejemplos"] = [etiq[i]["titulo"][:160] for i in sorted(conjuntos[m["palabra"]])[:3]]
        m["segura"] = m["precision"] >= p["aplicar_precision"] and m["ganancia"] >= p["aplicar_ganancia"]
        elegidas.append(m)
        pendientes = [medir(x["palabra"], conjuntos[x["palabra"]]) for x in pendientes]
        pendientes = [x for x in pendientes if x["precision"] >= p["precision_minima"]]
    return elegidas


def palabras_flojas(titulos: list[dict], clas: Clasificador, cfg: dict) -> list[dict]:
    """Palabras de las reglas que, cuando deciden el tema, aciertan poco."""
    p = cfg["palabras"]
    cuenta: dict[tuple[str, str], Counter] = defaultdict(Counter)
    ejemplos: dict[tuple[str, str], list[str]] = defaultdict(list)
    for t in titulos:
        if not t["etiqueta"] or not t["_pred"]:
            continue
        kp = clas.palabra_que_decide(t["_plano"])
        if not kp:
            continue
        cuenta[kp]["total"] += 1
        bien = t["etiqueta"] == kp[0]
        cuenta[kp]["bien"] += bien
        if not bien and len(ejemplos[kp]) < 3:
            ejemplos[kp].append(f"{t['titulo'][:140]} (comisión: {t.get('comision')})")
    out = []
    for (tema, palabra), c in cuenta.items():
        prec = c["bien"] / c["total"]
        if c["total"] >= p["floja_minimo"] and prec < p["floja_precision"]:
            out.append({"palabra": palabra, "tema": tema, "decide_en": c["total"],
                        "acierta": round(prec, 3), "ejemplos_mal": ejemplos[(tema, palabra)]})
    return sorted(out, key=lambda x: x["acierta"])


def dudosos(titulos: list[dict], cuantos: int = 60) -> list[dict]:
    """Lo que la app muestra hoy y las reglas no saben de qué trata, más
    títulos con etiqueta donde las reglas dicen otro tema. Para la corrida con IA."""
    sin_tema = [t for t in titulos if t["fuente"] == "agenda" and t["_pred"] is None]
    mal = [t for t in titulos if t["etiqueta"] and t["_pred"] and t["_pred"] != t["etiqueta"]]
    out = [{"titulo": t["titulo"][:220], "fuente": t["fuente"], "reglas_dicen": None} for t in sin_tema[: cuantos * 2 // 3]]
    paso = max(1, len(mal) // max(1, cuantos - len(out)))
    out += [{"titulo": t["titulo"][:220], "fuente": t["fuente"], "reglas_dicen": t["_pred"],
             "comision_dice": t["etiqueta"], "comision": t.get("comision")} for t in mal[::paso]][: cuantos - len(out)]
    return out


def preparar(titulos: list[dict], clas: Clasificador) -> None:
    for t in titulos:
        t["_plano"] = _plano(t["titulo"])
        t["_tok"] = _tokens(t["_plano"])
        t["_pred"] = clas.tema(t["_plano"])
