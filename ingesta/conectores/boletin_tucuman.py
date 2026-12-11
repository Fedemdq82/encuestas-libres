"""Boletín Oficial de la Provincia de Tucumán (boletin.tucuman.gob.ar).

La portada del boletín se arma con un servicio JSON público que devuelve la
última edición agrupada por tipo de aviso:

    /api/frontend/GetAvisosFromTodayBoletin/2   normas (leyes, decretos,
                                                acordadas, resoluciones, varios)
    /api/frontend/GetAvisosFromTodayBoletin/1   avisos generales: licitaciones,
                                                edictos y avisos de terceros. De
                                                acá se toman solo los que emite
                                                una municipalidad, una comuna
                                                rural o un concejo deliberante
                                                (decretos, ordenanzas,
                                                resoluciones, licitaciones
                                                municipales). El resto se saltea.

Cada aviso trae su texto en `sumario` y un enlace al detalle
(/Aviso/Detalle/<id>/<clase>), que se guarda como original. El servicio solo
da la última edición; la corrida diaria la toma cada mañana. Para el
histórico (python -m ingesta descargar --historico) se recorre la biblioteca de
boletines (/Boletines/SearchBoletin?Clase=2&BoletinFilter.Numero=N), que lista
los avisos oficiales de cada edición bajo su rubro.
"""
from __future__ import annotations

import json
import re
from datetime import date
from typing import Iterator

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion, slug
from .base import Conector, Descarga
from .infoleg import clave_norma

BASE = "https://boletin.tucuman.gob.ar"
PROVINCIA = "Tucumán"
CLASES = (2, 1)
CLASE_NORMAS, CLASE_GENERALES = 2, 1

# Los 19 municipios de Tucumán, con el nombre oficial. Lo que no está acá y
# lo emite una comuna rural se guarda con el nombre como venga.
MUNICIPIOS = (
    "San Miguel de Tucumán", "Yerba Buena", "Tafí Viejo", "Las Talitas",
    "Banda del Río Salí", "Alderetes", "Concepción", "Aguilares", "Monteros",
    "Famaillá", "Lules", "Bella Vista", "Juan Bautista Alberdi", "La Cocha",
    "Simoca", "Tafí del Valle", "Trancas", "Graneros", "Burruyacú",
)
RE_EMISOR = re.compile(
    r"\b(?P<tipo>MUNICIPALIDAD|COMUNA(?:\s+RURAL)?|(?:H(?:ONORABLE|\.)?\s*)?CONCEJO\s+DELIBERANTE)"
    r"\s+(?:DE(?:\s+LA)?\s+)?(?:CIUDAD\s+DE\s+)?(?P<lugar>[A-ZÁÉÍÓÚÑÜ][A-ZÁÉÍÓÚÑÜ .]{2,40}?)"
    r"(?=\s*(?:[.,;:\-–(\n]|\s{2}|$|\bDECRETO|\bORDENANZA|\bRESOLUCI|\bLICITACI|\bDPTO|\bDEPARTAMENTO))",
    re.IGNORECASE,
)

RE_NORMA = re.compile(
    r"^(?P<tipo>LEY|DECRETO(?:\s+ACUERDO)?|RESOLUCI[OÓ]N(?:ES)?|ACORDADA|DISPOSICI[OÓ]N(?:ES)?|ORDENANZA)"
    r"\s+N[°ºo.]*\s*(?P<numero>[\d.]+(?:/\d+)?)"
    r"(?:\s*\((?P<organismo>[^)]+)\))?"
    r"(?:.*?\bdel?\s+(?P<fecha>\d{1,2}/\d{1,2}/\d{4}))?",
    re.IGNORECASE,
)
TIPOS_SINGULAR = {"resoluciones": "Resolución", "resolucion": "Resolución", "resolución": "Resolución",
                  "disposiciones": "Disposición", "disposicion": "Disposición"}


def norma_de_titulo(titulo: str, fecha_aviso: str) -> dict:
    """'DECRETO N° 2898/3 (SH) del 18/11/2026' -> tipo, número, organismo y
    clave para cruzar con otras fuentes (prefijada con la provincia, porque
    los números se repiten entre jurisdicciones)."""
    m = RE_NORMA.match((titulo or "").strip())
    if not m:
        return {}
    tipo = m.group("tipo").strip().title()
    tipo = TIPOS_SINGULAR.get(tipo.lower(), tipo)
    numero = m.group("numero").replace(".", "")
    anio = fecha_aviso[:4]
    if m.group("fecha"):
        anio = m.group("fecha")[-4:]
    clave = clave_norma(tipo, numero, anio)
    return {
        "norma": f"{tipo} {numero}",
        "organismo": m.group("organismo"),
        "clave_norma": f"{slug(PROVINCIA)}/{clave}" if clave else None,
    }


def _sin_tildes(t: str) -> str:
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn").upper()


def emisor_local(*textos: str) -> dict | None:
    """Busca en el título o el comienzo del texto quién emite un aviso local.

    'MUNICIPALIDAD DE LAS TALITAS. Decreto N° 508' ->
        {"nivel": "municipal", "municipio": "Las Talitas", "organismo": "Municipalidad de Las Talitas"}
    'COMUNA RURAL DE RANCHILLOS - Ordenanza 12' ->
        {"nivel": "comunal", "municipio": "Comuna Rural Ranchillos", ...}
    Devuelve None si el aviso no lo emite un gobierno local.
    """
    for texto in textos:
        # Solo al principio: así no se confunde un edicto "contra la
        # Municipalidad de ..." con un aviso que emite la municipalidad.
        m = RE_EMISOR.search((texto or "")[:200])
        if not m or m.start() > 60:
            continue
        lugar = re.sub(r"\s+", " ", m.group("lugar")).strip(" .")
        canon = {_sin_tildes(x): x for x in MUNICIPIOS}
        tipo = _sin_tildes(m.group("tipo"))
        nombre = canon.get(_sin_tildes(lugar))
        if tipo.startswith("COMUNA") and not nombre:
            nombre = lugar.title().replace(" De ", " de ").replace(" Del ", " del ").replace(" La ", " la ").replace(" Y ", " y ")
            return {"nivel": "comunal", "municipio": f"Comuna Rural {nombre}",
                    "organismo": f"Comuna Rural {nombre}"}
        if not nombre:
            continue   # "municipalidad" seguida de algo que no es un municipio de Tucumán
        organismo = "Concejo Deliberante de " + nombre if "CONCEJO" in tipo else "Municipalidad de " + nombre
        return {"nivel": "municipal", "municipio": nombre, "organismo": organismo}
    return None


def norma_local(local: dict, fecha_aviso: str, *textos: str) -> dict:
    """Número de decreto u ordenanza de un aviso municipal o comunal. La clave
    lleva el municipio, porque cada uno numera sus normas por su cuenta."""
    for texto in textos:
        t = texto or ""
        for m in re.finditer(r"\b(?=(?:DECRETO|ORDENANZA|RESOLUCI[OÓ]N)\b)", t[:600], re.IGNORECASE):
            n = norma_de_titulo(t[m.start():m.start() + 120], fecha_aviso)
            if n.get("norma"):
                clave = n["clave_norma"].split("/", 1)[1] if n.get("clave_norma") else None
                return {**n, "clave_norma": f"{slug(PROVINCIA)}/{slug(local['municipio'])}/{clave}" if clave else None}
    return {}


def avisos(datos: dict) -> Iterator[tuple[str, dict]]:
    for grupo in datos.get("tiposAviso") or []:
        for a in grupo.get("avisos") or []:
            yield grupo.get("tipoAviso") or "", a


def texto_detalle(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for basura in soup.select("nav, header, footer, script, style, .no-print"):
        basura.decompose()
    cuerpo = soup.select_one("main") or soup.body or soup
    return cuerpo.get_text("\n", strip=True)


MESES = {m: i for i, m in enumerate(("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto",
                                      "septiembre", "octubre", "noviembre", "diciembre"), 1)}
RE_EDICION = re.compile(r"Bolet[ií]n\s+n[uú]mero\s+([\d.,]+)\s+del\s+\w+,?\s+(\d{1,2})\s+de\s+(\w+)\s+de\s+(\d{4})", re.I)
RE_ENLACE_EDICION = re.compile(r"BoletinFilter\.Numero=(\d+)")
RE_FECHA_DMA = re.compile(r"(\d{1,2})/(\d{1,2})/(\d{4})")
RE_DETALLE = re.compile(r"/Aviso/Detalle/(\d+)/(\d)")


def dias_habiles(desde: date, hasta: date) -> int:
    """Días de lunes a viernes en (desde, hasta]. Negativo si hasta < desde."""
    from datetime import timedelta
    if hasta < desde:
        return -dias_habiles(hasta, desde)
    n, d = 0, desde
    while d < hasta:
        d += timedelta(days=1)
        n += d.weekday() < 5
    return n


def parsear_edicion(html: str) -> dict:
    """Página de la biblioteca de boletines. Sin número: la lista de las
    últimas ediciones ("ultima": (número, fecha)). Con número: la fecha de esa
    edición y sus avisos con el rubro bajo el que aparecen."""
    soup = BeautifulSoup(html, "lxml")
    out: dict = {"avisos": []}
    texto = soup.get_text(" ", strip=True)
    m = RE_EDICION.search(texto)
    if m and MESES.get(m.group(3).lower()):
        out["numero"] = int(re.sub(r"\D", "", m.group(1)))
        out["fecha"] = date(int(m.group(4)), MESES[m.group(3).lower()], int(m.group(2))).isoformat()
    for a in soup.select("a[href]"):
        e = RE_ENLACE_EDICION.search(a["href"])
        f = RE_FECHA_DMA.search(a.get_text(" ", strip=True))
        if e and f and "ultima" not in out:
            out["ultima"] = (int(e.group(1)), date(int(f.group(3)), int(f.group(2)), int(f.group(1))))
    rubro = ""
    cuerpo = soup.select_one("main") or soup.body or soup
    for nodo in cuerpo.descendants:
        if getattr(nodo, "name", None) == "a":
            m = RE_DETALLE.search(nodo.get("href", ""))
            if m:
                titulo = re.sub(r"(\s*-\s*)+$", "", nodo.get_text(" ", strip=True).lstrip("▸ ").strip())
                out["avisos"].append({"id": m.group(1), "clase": int(m.group(2)), "rubro": rubro,
                                      "titulo": re.sub(r"\s+", " ", titulo),
                                      "url": f"/Aviso/Detalle/{m.group(1)}/{m.group(2)}"})
        elif isinstance(nodo, str) and nodo.parent is not None and nodo.parent.find_parent("a") is None \
                and nodo.parent.name != "a":
            t = nodo.strip()
            if 2 < len(t) <= 40 and t.upper() == t and re.search(r"[A-ZÁÉÍÓÚÑ]{3}", t) and "▸" not in t:
                rubro = t
    return out


class BoletinTucuman(Conector):
    nombre = "boletin_tucuman"
    descripcion = "Boletín Oficial de la Provincia de Tucumán (leyes, decretos, resoluciones y normas municipales y comunales)"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 1

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        if self.historico:
            yield from self._historico(s, desde, hasta)
            return
        for clase in CLASES:
            datos = http.get(s, f"{BASE}/api/frontend/GetAvisosFromTodayBoletin/{clase}").json()
            edicion = (datos.get("boletinDelDia") or {}).get("titulo")
            print(f"  [{self.nombre}] clase {clase}: {edicion}")
            for rubro, a in avisos(datos):
                d = self._armar(s, clase, rubro, a, edicion, hasta)
                if d:
                    yield d

    def _armar(self, s, clase: int, rubro: str, a: dict, edicion, hasta: date) -> Descarga | None:
        id_ext = str(a["detalleBoletinId"])
        if self.ya_guardado(id_ext):
            return None
        # En la sección de normas provinciales se mira solo el título:
        # una ley que dona un terreno "a la Municipalidad de ..." sigue
        # siendo provincial.
        local = (emisor_local(a.get("titulo", ""), a.get("sumario", "")) if clase == CLASE_GENERALES
                 else emisor_local(a.get("titulo", "")))
        if clase == CLASE_GENERALES and not local:
            return None   # edictos judiciales, licitaciones y avisos de privados
        juris_aviso = (Jurisdiccion(local["nivel"], provincia=PROVINCIA, municipio=local["municipio"])
                       if local else Jurisdiccion("provincial", provincia=PROVINCIA))
        fecha = (a.get("fecha") or hasta.isoformat())[:10]
        url = BASE + (a.get("url") or f"/Aviso/Detalle/{id_ext}/{clase}")
        norma = (norma_local(local, fecha, a.get("titulo", ""), a.get("sumario", "")) if local
                 else norma_de_titulo(a.get("titulo", ""), fecha))
        sumario = (a.get("sumario") or "").strip()
        original, ext, texto = json.dumps(a, ensure_ascii=False).encode("utf-8"), "json", sumario
        try:
            r = http.get(s, url)
            detalle = texto_detalle(r.text)
            original, ext = r.content, "html"
            if len(detalle) > len(sumario):
                texto = detalle
        except Exception as e:  # noqa: BLE001 - el sumario ya trae el texto
            print(f"  [{self.nombre}] detalle {url}: {e}")
        return Descarga(Item(
            fuente=self.nombre,
            id_externo=id_ext,
            tipo="norma_vigente",
            titulo=(a.get("titulo") or norma.get("norma") or id_ext)[:300],
            fecha=fecha,
            url=url,
            jurisdiccion=juris_aviso,
            norma=norma.get("norma"),
            organismo=(local or {}).get("organismo") or norma.get("organismo"),
            sumario_oficial=sumario[:1000] or None,
            texto=texto or None,
            url_texto=url,
            extra={
                "clave_norma": norma.get("clave_norma"),
                "rubro": rubro,
                "seccion": "normas" if clase == CLASE_NORMAS else "avisos_generales",
                "numero_boletin": a.get("numeroBoletin"),
                "numero_aviso": a.get("numeroAviso"),
                "edicion": edicion,
            },
        ), original, ext)

    # ---- histórico: la biblioteca de boletines, edición por edición ----
    def _edicion(self, s, numero: int | None = None) -> dict | None:
        params = {"Clase": CLASE_NORMAS, "BoletinFilter.Fecha": "", "BoletinFilter.Numero": numero} if numero else None
        try:
            r = http.get(s, f"{BASE}/Boletines/SearchBoletin", params=params)
        except Exception as e:  # noqa: BLE001 - una edición que no carga no frena el resto
            print(f"  [{self.nombre}] edición {numero}: {e}")
            return None
        return parsear_edicion(r.text)

    def _historico(self, s, desde: date, hasta: date) -> Iterator[Descarga]:
        """Recorre las ediciones de la más nueva a la más vieja del rango. El
        número de edición sube uno por día hábil, así que se estima dónde
        empezar y se baja de a una."""
        portada = self._edicion(s)
        if not portada or not portada.get("ultima"):
            raise ValueError("no se encontró la última edición en la biblioteca de boletines")
        ultima_num, ultima_fecha = portada["ultima"]
        numero = min(ultima_num, ultima_num - dias_habiles(hasta, ultima_fecha) + 3)
        fallas = 0
        while numero > 0 and fallas < 10:
            ed = self._edicion(s, numero)
            numero -= 1
            if not ed or not ed.get("fecha"):
                fallas += 1
                continue
            fallas = 0
            f = date.fromisoformat(ed["fecha"])
            if f > hasta:
                continue
            if f < desde:
                break
            titulo = f"Boletín número {ed['numero']} del {f:%d/%m/%Y}"
            print(f"  [{self.nombre}] {titulo}: {len(ed['avisos'])} avisos")
            for a in ed["avisos"]:
                d = self._armar(s, a["clase"], a["rubro"], {
                    "detalleBoletinId": a["id"], "titulo": a["titulo"], "fecha": ed["fecha"],
                    "url": a["url"], "numeroBoletin": ed["numero"]}, titulo, f)
                if d:
                    yield d
