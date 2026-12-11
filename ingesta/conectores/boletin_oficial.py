"""Boletín Oficial de la República Argentina, primera sección.

No hay API documentada. El sitio arma el HTML en el servidor y es estable
(estructura relevada en 2026):

- Listado: GET /seccion/primera/AAAAMMDD. Cada aviso es un
  <a href="/detalleAviso/primera/<id>/<AAAAMMDD>"> con un p.item (organismo) y
  dos p.item-detalle (tipo y número; sumario). Los rubros ("Leyes",
  "Decretos", ...) son encabezados h5.seccion-rubro intercalados.
- El listado trae solo los primeros 100 avisos. El resto se pide con
  GET /seccion/actualizar/primera?pag=N&ult_rubro=..., con la cookie de la
  sesión del listado. Devuelve JSON {html, hay_mas_datos, sig_pag, ult_rubro}.
- Detalle: GET /detalleAviso/primera/<id>/<AAAAMMDD>, texto en
  div#cuerpoDetalleAviso.

Las consultas públicas del Decreto 1172/2003 (elaboración participativa de
normas) se convocan por resolución publicada acá, así que también se detectan
desde esta fuente.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Iterator

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion
from .base import Conector, Descarga
from .infoleg import clave_norma

BASE = "https://www.boletinoficial.gob.ar"
TOPE_LISTADO = 100
MAX_PAGINAS = 20

RE_CONSULTA = re.compile(
    r"elaboraci[oó]n\s+participativa\s+de\s+normas|consulta\s+p[uú]blica|"
    r"documento\s+de\s+consulta|per[ií]odo\s+de\s+observaciones",
    re.IGNORECASE,
)
RE_DNU = re.compile(
    r"art[íi]culo\s*99[^.]{0,80}?inciso\s*3|necesidad\s+y\s+urgencia|"
    r"comisi[óo]n\s+bicameral\s+permanente",
    re.IGNORECASE | re.DOTALL,
)
RE_NORMA = re.compile(r"^(.*?)\s+(\d[\d.]*)/(\d{4})")
RE_ULTIMO_RUBRO = re.compile(r"ultimoRubro\s*=\s*['\"]([^'\"]*)['\"]")


def parsear_listado(html: str, seccion: str = "primera", rubro_inicial: str | None = None) -> list[dict]:
    """Avisos de un listado (página inicial o fragmento paginado)."""
    soup = BeautifulSoup(html, "lxml")
    prefijo = f"/detalleAviso/{seccion}/"
    rubro = rubro_inicial
    avisos, vistos = [], set()
    for el in soup.select(f'h5.seccion-rubro, a[href*="{prefijo}"]'):
        if el.name == "h5":
            rubro = el.get_text(" ", strip=True) or rubro
            continue
        m = re.search(rf"{re.escape(prefijo)}([A-Za-z]?\d+)/(\d{{8}})", el.get("href", ""))
        if not m:
            continue
        organismo = el.select_one("p.item")
        detalles = [d.get_text(" ", strip=True) for d in el.select("p.item-detalle")]
        if organismo is None and not detalles:
            continue  # enlace de navegación, no un aviso
        aviso_id = m.group(1)
        if aviso_id in vistos:  # el mismo aviso aparece con ?anexos=1
            continue
        vistos.add(aviso_id)
        avisos.append({
            "id": aviso_id,
            "fecha": m.group(2),
            "organismo": organismo.get_text(" ", strip=True) if organismo else None,
            "norma": detalles[0] if detalles else None,
            "sumario": detalles[1] if len(detalles) > 1 else None,
            "rubro": rubro,
        })
    return avisos


def parsear_detalle(html: str) -> str | None:
    cuerpo = BeautifulSoup(html, "lxml").select_one("#cuerpoDetalleAviso")
    if cuerpo is None:
        return None
    return cuerpo.get_text("\n", strip=True) or None


def _clave(norma: str) -> str | None:
    m = RE_NORMA.match(norma or "")
    return clave_norma(m.group(1), m.group(2).replace(".", ""), m.group(3)) if m else None


def clasificar_tipo(aviso: dict, texto: str | None) -> str:
    base = " ".join(filter(None, [aviso.get("sumario"), texto and texto[:4000]]))
    return "consulta_publica" if RE_CONSULTA.search(base) else "norma_vigente"


class BoletinOficial(Conector):
    nombre = "boletin_oficial"
    descripcion = "Boletín Oficial de la Nación, primera sección (leyes, DNU, decretos, resoluciones)"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 10

    def listar_dia(self, s, dia: date, seccion: str = "primera") -> tuple[list[dict], bool]:
        """Devuelve (avisos, completo). `completo` es False si la paginación falló."""
        r = http.get(s, f"{BASE}/seccion/{seccion}/{dia:%Y%m%d}")
        avisos = parsear_listado(r.text, seccion=seccion)
        if len(avisos) < TOPE_LISTADO:
            return avisos, True
        m = RE_ULTIMO_RUBRO.search(r.text)
        ult_rubro = m.group(1) if m else (avisos[-1]["rubro"] or "")
        pagina = 2
        try:
            for _ in range(MAX_PAGINAS):
                rp = http.get(s, f"{BASE}/seccion/actualizar/{seccion}",
                              params={"pag": pagina, "ult_rubro": ult_rubro},
                              headers={"X-Requested-With": "XMLHttpRequest"})
                datos = rp.json()
                nuevos = parsear_listado(datos.get("html", ""), seccion=seccion, rubro_inicial=ult_rubro)
                ids = {a["id"] for a in avisos}
                avisos.extend(a for a in nuevos if a["id"] not in ids)
                if not datos.get("hay_mas_datos"):
                    return avisos, True
                pagina = datos.get("sig_pag") or pagina + 1
                ult_rubro = datos.get("ult_rubro") or ult_rubro
        except Exception as e:  # noqa: BLE001 - se reporta como listado incompleto
            print(f"  [boletin_oficial] paginación falló el {dia}: {e}")
        return avisos, False

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        dia = desde
        while dia <= hasta:
            if dia.weekday() < 5:  # el BO no sale sábados ni domingos
                avisos, completo = self.listar_dia(s, dia)
                if not completo:
                    print(f"  [boletin_oficial] AVISO: listado del {dia} posiblemente incompleto")
                for a in avisos:
                    if self.ya_guardado(a["id"]):
                        continue
                    url = f"{BASE}/detalleAviso/primera/{a['id']}/{a['fecha']}"
                    r = http.get(s, url)
                    texto = parsear_detalle(r.text)
                    norma = a.get("norma") or ""
                    item = Item(
                        fuente=self.nombre,
                        id_externo=a["id"],
                        tipo=clasificar_tipo(a, texto),
                        titulo=" - ".join(filter(None, [norma, a.get("organismo")])) or a["id"],
                        fecha=f"{a['fecha'][:4]}-{a['fecha'][4:6]}-{a['fecha'][6:]}",
                        url=url,
                        jurisdiccion=Jurisdiccion("nacional"),
                        norma=norma or None,
                        organismo=a.get("organismo"),
                        sumario_oficial=a.get("sumario"),
                        texto=texto,
                        extra={
                            "clave_norma": _clave(norma),
                            "rubro": a.get("rubro"),
                            "es_dnu": bool(texto and RE_DNU.search(texto)),
                            "listado_completo": completo,
                        },
                    )
                    yield Descarga(item, r.content, "html")
            dia += timedelta(days=1)
