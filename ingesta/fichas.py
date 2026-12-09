"""Borradores de ficha para los candidatos a asunto.

Por cada publicación elegida se mandan dos pedidos al modelo de mayor calidad:
1. La ficha en lenguaje simple, con la función de citas de la API: cada frase
   vuelve con el fragmento literal del documento oficial que la respalda.
2. El banco de preguntas de comprensión, cada una con su cita textual, que acá
   se verifica contra el documento; la pregunta cuya cita no aparece se descarta.

El resultado queda en datos/fichas/<id>.json y .md, en estado de borrador, para
la auditoría automática y después la revisión humana. Nada se publica solo.
"""
from __future__ import annotations

import io
import json
import re
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from . import almacen, config, http, lotes, metricas
from .modelo import sha256

DIR = almacen.RAIZ / "fichas"
PREGUNTAS_POR_FICHA = 20


def ruta(item_id: str, ext: str = "json"):
    return DIR / f"{item_id}.{ext}"


def leer_ficha(item_id: str) -> dict:
    p = ruta(item_id)
    return almacen.leer(p) if p.exists() else {}


# ---------------------------------------------------------------- selección

def seleccionar() -> list[dict]:
    cfg = config.ingesta()
    elegibles = []
    for r in almacen.items(estado="clasificado"):
        c = r.get("clasificacion") or {}
        umbral = (cfg["importancia_minima_consulta"] if r["tipo"] == "consulta_publica"
                  else cfg["importancia_minima_ficha"])
        if c.get("candidato_asunto") and c.get("importancia", 0) >= umbral:
            elegibles.append(r)
    elegibles.sort(key=lambda r: (r["clasificacion"]["importancia"], r["fecha"]), reverse=True)
    return elegibles[: cfg["fichas_por_dia"]]


# ----------------------------------------------------------- texto oficial

def _texto_pdf(datos: bytes) -> str:
    from pypdf import PdfReader
    return "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(datos)).pages)


def obtener_texto(r: dict) -> tuple[str | None, str | None]:
    """(texto, url de donde salió). Usa el texto guardado o lo descarga."""
    if r.get("texto"):
        return r["texto"], r["url"]
    s = http.sesion()
    for url in filter(None, [r.get("url_texto"), r.get("url")]):
        try:
            resp = http.get(s, url)
        except Exception as e:  # noqa: BLE001
            print(f"  [fichas] no se pudo bajar {url}: {e}")
            continue
        if "pdf" in resp.headers.get("content-type", "") or url.lower().endswith(".pdf"):
            return _texto_pdf(resp.content), url
        soup = BeautifulSoup(resp.text, "lxml")
        # Páginas de proyecto (Diputados, Senado) suelen enlazar el texto en PDF.
        pdf = soup.find("a", href=re.compile(r"\.pdf($|\?)", re.IGNORECASE))
        if pdf:
            try:
                rp = http.get(s, urljoin(url, pdf["href"]))
                return _texto_pdf(rp.content), urljoin(url, pdf["href"])
            except Exception as e:  # noqa: BLE001
                print(f"  [fichas] no se pudo bajar el PDF de {url}: {e}")
        texto = soup.get_text("\n", strip=True)
        if len(texto) > 500:
            return texto, url
    return None, None


# ----------------------------------------------------------------- pedidos

def _documento(r: dict, texto: str, citas: bool) -> dict:
    bloque = {
        "type": "document",
        "source": {"type": "text", "media_type": "text/plain", "data": texto},
        "title": r.get("norma") or r["titulo"][:200],
        "context": f"Fuente oficial: {r['url']}",
    }
    if citas:
        bloque["citations"] = {"enabled": True}
    return bloque


def solicitud_ficha(r: dict, texto: str) -> dict:
    cfg = config.ingesta()
    sistema, _ = config.prompt("redactar_ficha")
    return {
        "model": cfg["modelos"]["redactar"],
        "max_tokens": 16000,
        "system": sistema,
        "messages": [{"role": "user", "content": [
            _documento(r, texto, citas=True),
            {"type": "text", "text": "Redactá el borrador de ficha de este documento oficial."},
        ]}],
        "output_config": {"effort": cfg["esfuerzo"]["redactar"]},
    }


def esquema_preguntas() -> dict:
    return {
        "type": "object",
        "properties": {"preguntas": {"type": "array", "items": {
            "type": "object",
            "properties": {
                "pregunta": {"type": "string"},
                "opciones": {"type": "array", "items": {"type": "string"}},
                "indice_correcta": {"type": "integer", "enum": [0, 1, 2, 3]},
                "cita_textual": {"type": "string"},
                "dificultad": {"type": "string", "enum": ["facil", "media", "dificil"]},
            },
            "required": ["pregunta", "opciones", "indice_correcta", "cita_textual", "dificultad"],
            "additionalProperties": False,
        }}},
        "required": ["preguntas"],
        "additionalProperties": False,
    }


def solicitud_preguntas(r: dict, texto: str) -> dict:
    cfg = config.ingesta()
    sistema, _ = config.prompt("preguntas")
    return {
        "model": cfg["modelos"]["redactar"],
        "max_tokens": 16000,
        "system": sistema,
        "messages": [{"role": "user", "content": [
            _documento(r, texto, citas=False),  # las citas de la API no admiten salida estructurada
            {"type": "text", "text": f"Generá {PREGUNTAS_POR_FICHA} preguntas de comprensión."},
        ]}],
        "output_config": {"effort": cfg["esfuerzo"]["redactar"],
                          "format": {"type": "json_schema", "schema": esquema_preguntas()}},
    }


def enviar() -> str | None:
    cfg = config.ingesta()
    solicitudes = []
    for r in seleccionar():
        texto, origen = obtener_texto(r)
        if not texto:
            almacen.actualizar(r, estado="revision_manual", motivo="No se pudo obtener el texto oficial")
            continue
        if len(texto) > cfg["max_caracteres_texto"]:
            almacen.actualizar(r, estado="revision_manual",
                               motivo=f"Texto de {len(texto)} caracteres supera el máximo configurado")
            continue
        ficha = {
            "item_id": r["id"], "titulo": r["titulo"], "norma": r.get("norma"),
            "tipo": r["tipo"], "jurisdiccion": r["jurisdiccion_clave"],
            "clasificacion": r.get("clasificacion"), "url_oficial": r["url"],
            "documento": {"url": origen, "sha256": sha256(texto), "caracteres": len(texto)},
            "estado": "redactando", "creada": almacen.ahora(),
        }
        DIR.mkdir(parents=True, exist_ok=True)
        ruta(r["id"], "txt").write_text(texto, encoding="utf-8")  # texto exacto que vio el modelo
        almacen.escribir(ruta(r["id"]), ficha)
        _, v_ficha = config.prompt("redactar_ficha")
        _, v_preg = config.prompt("preguntas")
        solicitudes.append((r["id"], solicitud_ficha(r, texto), {"parte": "ficha", "prompt": v_ficha}))
        solicitudes.append((r["id"], solicitud_preguntas(r, texto), {"parte": "preguntas", "prompt": v_preg}))
        almacen.actualizar(r, estado="redactando")
    print(f"  {len(solicitudes) // 2} fichas para redactar")
    return lotes.enviar("redactar", solicitudes)


# -------------------------------------------------------------- resultados

def _bloques(msg) -> list[dict]:
    out = []
    for b in msg.content:
        if b.type != "text":
            continue
        citas = [{"texto_citado": c.cited_text,
                  "desde": getattr(c, "start_char_index", None),
                  "hasta": getattr(c, "end_char_index", None)} for c in (b.citations or [])]
        out.append({"texto": b.text, "citas": citas})
    return out


RE_MARCA = re.compile(r"\s*⟦(.+?)⟧\.?", re.DOTALL)


def _bloques_desde_marcas(texto: str, documento: str) -> tuple[list[dict], list[str]]:
    """Convierte 'Frase. ⟦cita literal⟧' (motor Claude Code) en el mismo formato
    de bloques que devuelve la función de citas de la API. Solo cuenta como cita
    la que aparece tal cual en el documento; las demás se informan aparte."""
    bloques, no_verificadas, pos = [], [], 0
    for m in RE_MARCA.finditer(texto):
        frase = texto[pos:m.start()]
        cita = m.group(1).strip()
        ok = metricas.cita_verificada(cita, documento, minimo=10)
        if not ok:
            no_verificadas.append(cita)
        bloques.append({"texto": frase, "citas": [{"texto_citado": cita}] if ok else []})
        pos = m.end()
    if pos < len(texto):
        bloques.append({"texto": texto[pos:], "citas": []})
    return bloques, no_verificadas


def _markdown(ficha: dict) -> str:
    """Ficha legible con notas al pie que muestran la cita literal."""
    partes, notas, n = [f"# {ficha['titulo']}\n",
                        f"_Borrador generado por IA, pendiente de revisión humana. "
                        f"Fuente oficial: {ficha['url_oficial']}_\n"], [], 0
    for b in ficha.get("bloques", []):
        marcas = ""
        for c in b["citas"]:
            n += 1
            marcas += f"[^{n}]"
            notas.append(f"[^{n}]: «{c['texto_citado'].strip()}»")
        partes.append(b["texto"] + marcas)
    md = "".join(partes) + "\n\n" + "\n".join(notas) + "\n"
    if ficha.get("preguntas"):
        md += "\n## Banco de preguntas (borrador)\n\n"
        for i, p in enumerate(ficha["preguntas"], 1):
            opciones = " / ".join(("**" + o + "**") if j == p["indice_correcta"] else o
                                  for j, o in enumerate(p["opciones"]))
            md += f"{i}. {p['pregunta']} ({p['dificultad']})  \n   {opciones}  \n   Cita: «{p['cita_textual']}»\n"
    return md


def manejar(item_id: str, meta: dict, msg) -> None:
    ficha = leer_ficha(item_id)
    if not ficha:
        return
    texto_doc = ruta(item_id, "txt").read_text(encoding="utf-8")
    if meta["parte"] == "ficha":
        if meta.get("citas_en_linea"):
            texto_msg = "".join(b.text for b in msg.content if b.type == "text")
            bloques, no_verificadas = _bloques_desde_marcas(texto_msg, texto_doc)
            ficha["citas_no_verificadas"] = no_verificadas
        else:
            bloques = _bloques(msg)
        ficha["bloques"] = bloques
        ficha["redaccion"] = {"modelo": msg.model, "prompt": meta["prompt"],
                              "motor": meta.get("motor", "api")}
        texto = "".join(b["texto"] for b in bloques)
        ficha["metricas"] = {
            **metricas.cobertura_citas(bloques),
            "palabras_valorativas": metricas.palabras_valorativas(texto),
        }
    else:
        datos = json.loads(next(b.text for b in msg.content if b.type == "text"))
        validas, descartadas = [], []
        for p in datos["preguntas"]:
            ok = len(p["opciones"]) == 4 and metricas.cita_verificada(p["cita_textual"], texto_doc)
            (validas if ok else descartadas).append(p)
        ficha["preguntas"] = validas
        ficha["preguntas_descartadas"] = descartadas
        ficha["preguntas_meta"] = {"modelo": msg.model, "prompt": meta["prompt"]}
    if "bloques" in ficha and "preguntas" in ficha:
        ficha["estado"] = "borrador"
        r = almacen.buscar(item_id)
        if r:
            almacen.actualizar(r, estado="ficha_borrador")
    almacen.escribir(ruta(item_id), ficha)
    ruta(item_id, "md").write_text(_markdown(ficha), encoding="utf-8")


def revertir(item_id: str) -> None:
    r = almacen.buscar(item_id)
    if r and r.get("estado") == "redactando":
        almacen.actualizar(r, estado="clasificado")
