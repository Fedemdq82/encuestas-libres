"""Proyectos parlamentarios de Diputados.

Fuente principal (desde diciembre de 2026): la API JSON del buscador de
proyectos de la Cámara, www.hcdn.gob.ar/proyectos/buscador/api/v1/proyectos,
con filtros fecha_desde y fecha_hasta. Está al día; solo responde desde
Argentina. Si falla, se usa el portal de datos abiertos (abajo), que en
diciembre de 2026 llegaba solo hasta el 6/10/2026.


Portal CKAN en https://datos.hcdn.gob.ar (licencia Creative Commons
Attribution). El paquete `proyectos-parlamentarios` trae un CSV con todos los
proyectos, de ambas cámaras de origen, con columnas PROYECTO_ID, TITULO,
PUBLICACION_FECHA, CAMARA_ORIGEN, EXP_DIPUTADOS, EXP_SENADO, TIPO y AUTOR.
Se baja entero y se quedan las filas publicadas desde la última corrida.
"""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Iterator

import requests

from .. import http
from ..modelo import Item, Jurisdiccion, fecha_iso
from . import ckan
from .base import Conector, Descarga

PORTAL = "https://datos.hcdn.gob.ar"
API = "https://www.hcdn.gob.ar/proyectos/buscador/api/v1/proyectos"
URL_BUSCADOR = "https://www.hcdn.gob.ar/proyectos/buscador/?proyecto={clave}"
MAX_PAGINAS = 50  # el buscador no da más de 50 páginas (~20 proyectos c/u)
VENTANA = 30  # días por consulta (~450 proyectos), para no llegar a ese tope
PAQUETE = "proyectos-parlamentarios"
URL_PROYECTO = "https://www.hcdn.gob.ar/proyectos/proyecto.jsp?exp={exp}"

RE_EXP = re.compile(r"(\d+)\s*[-/]\s*([A-Z]{1,3})\s*[-/]\s*(\d{2,4})", re.IGNORECASE)


def normalizar_expediente(valor: str | None) -> str | None:
    """'1361-D-2026', '1361/D/26' -> '1361-D-2026'."""
    m = RE_EXP.search(valor or "")
    if not m:
        return None
    anio = m.group(3)
    if len(anio) == 2:
        anio = "20" + anio
    return f"{int(m.group(1))}-{m.group(2).upper()}-{anio}"


def _na(v: str | None) -> str | None:
    v = (v or "").strip()
    return None if not v or v.upper() == "NA" else v


def fila_a_item(fila: dict) -> Item | None:
    pid, titulo = _na(fila.get("proyecto_id")), _na(fila.get("titulo"))
    fecha = fecha_iso(fila.get("publicacion_fecha"))
    if not pid or not titulo or not fecha:
        return None
    exp = normalizar_expediente(fila.get("exp_diputados")) or normalizar_expediente(fila.get("exp_senado"))
    camara = _na(fila.get("camara_origen")) or ""
    tipo_proyecto = (_na(fila.get("tipo")) or "").upper()
    return Item(
        fuente="hcdn",
        id_externo=pid,
        tipo="proyecto_en_tramite",
        titulo=titulo,
        fecha=fecha,
        url=URL_PROYECTO.format(exp=exp) if exp and "-D-" in exp else "https://www.hcdn.gob.ar/proyectos/",
        jurisdiccion=Jurisdiccion("nacional"),
        norma=f"Proyecto de {tipo_proyecto.lower()} {exp or pid}".strip(),
        organismo=("Honorable Senado de la Nación" if camara.lower().startswith("senado")
                   else "Honorable Cámara de Diputados de la Nación"),
        sumario_oficial=titulo,
        extra={
            "expediente": exp,
            "tipo_proyecto": tipo_proyecto or None,
            "autor": _na(fila.get("autor")),
            "camara_origen": camara or None,
        },
    )


def api_a_item(p: dict) -> Item | None:
    """Un proyecto de la API del buscador. El número de 'pap-NNN' es el mismo
    proyecto_id del portal de datos abiertos: no se duplican."""
    clave = _na(p.get("clave"))
    titulo = _na(p.get("titulo"))
    fecha = fecha_iso(p.get("publicacion_fecha") or p.get("fecha_presentacion"))
    if not clave or not titulo or not fecha:
        return None
    pid = clave.removeprefix("pap-")
    exp = normalizar_expediente(p.get("exp_diputados")) or normalizar_expediente(p.get("exp_senado")) \
        or normalizar_expediente(p.get("expediente"))
    camara = _na(p.get("camara_origen")) or ""
    tipo_proyecto = (_na(p.get("tipo")) or "").upper()
    return Item(
        fuente="hcdn",
        id_externo=pid,
        tipo="proyecto_en_tramite",
        titulo=titulo,
        fecha=fecha,
        url=URL_BUSCADOR.format(clave=clave),
        jurisdiccion=Jurisdiccion("nacional"),
        norma=f"Proyecto de {tipo_proyecto.lower()} {exp or pid}".strip(),
        organismo=("Honorable Senado de la Nación" if camara.lower().startswith("senado")
                   else "Honorable Cámara de Diputados de la Nación"),
        sumario_oficial=_na(p.get("sumario")) or titulo,
        extra={
            "expediente": exp,
            "tipo_proyecto": tipo_proyecto or None,
            "autor": _na(p.get("autor")),
            "autor_distrito": _na(p.get("autor_distrito")),
            "autor_bloque": _na(p.get("autor_bloque")),
            "cantidad_firmantes": p.get("cantidad_firmantes"),
            "camara_origen": camara or None,
            "comisiones": p.get("comisiones") or [],
            "estado": _na(p.get("estado")),
            "publicacion": " ".join(str(x) for x in (p.get("publicacion_tipo"), p.get("publicacion_numero")) if x) or None,
            "texto_pdf": _na(p.get("texto_pdf")),
            "fuente_api": "buscador",
        },
    )



def tramos(desde: date, hasta: date, dias: int) -> list[tuple[date, date]]:
    """Parte [desde, hasta] en tramos consecutivos de a lo sumo `dias` días."""
    out, d = [], desde
    while d <= hasta:
        h = min(hasta, d + timedelta(days=dias - 1))
        out.append((d, h))
        d = h + timedelta(days=1)
    return out


class Hcdn(Conector):
    nombre = "hcdn"
    descripcion = "Proyectos de ley, resolución y declaración (datos abiertos de Diputados)"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 0  # el CSV se actualiza con demora variable

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        partes = tramos(desde, hasta, VENTANA)
        try:
            primera = self._pagina_api(s, *partes[0], 1)
        except http.SoloDesdeArgentina:
            raise
        except Exception as e:  # noqa: BLE001 - si el buscador cambia, queda el portal viejo
            print(f"  buscador de Diputados no disponible ({type(e).__name__}: {e}); se usa el portal de datos abiertos")
            yield from self._desde_ckan(s, desde, hasta)
            return
        # El buscador no da más de 50 páginas por consulta (la 51 responde
        # 422). Para rangos largos se consulta por tramos de VENTANA días.
        for i, (d, h) in enumerate(partes):
            yield from self._desde_api(s, d, h, primera if i == 0 else self._pagina_api(s, d, h, 1))

    def _pagina_api(self, s, desde: date, hasta: date, pagina: int) -> dict:
        r = http.get(s, API, params={"pagina": pagina, "fecha_desde": desde.isoformat(),
                                     "fecha_hasta": hasta.isoformat()},
                     headers={"Accept": "application/json"})
        datos = r.json()
        if not isinstance(datos, dict) or not isinstance(datos.get("items"), list):
            raise ValueError("respuesta sin 'items'")
        return datos

    def _desde_api(self, s, desde: date, hasta: date, primera: dict) -> Iterator[Descarga]:
        d, h = desde.isoformat(), hasta.isoformat()
        hasta_fuente = (primera.get("datos") or {}).get("hasta")
        if hasta_fuente:
            self.ultima_fecha_fuente = fecha_iso(hasta_fuente) or self.ultima_fecha_fuente
        datos, pagina, vistos = primera, 1, set()
        while datos.get("items"):
            for p in datos["items"]:
                item = api_a_item(p)
                if not item or item.id_externo in vistos:
                    continue
                vistos.add(item.id_externo)
                if (self.ultima_fecha_fuente or "") < item.fecha:
                    self.ultima_fecha_fuente = item.fecha
                if d <= item.fecha <= h:
                    yield Descarga(item, None)
            pagina += 1
            if pagina > MAX_PAGINAS:
                print(f"  buscador de Diputados: se cortó en {MAX_PAGINAS} páginas")
                break
            try:
                datos = self._pagina_api(s, desde, hasta, pagina)
            except requests.HTTPError as e:
                if e.response is not None and e.response.status_code == 422:
                    print(f"  buscador de Diputados: tope de páginas en {desde}..{hasta}")
                    break
                raise

    def _desde_ckan(self, s, desde: date, hasta: date) -> Iterator[Descarga]:
        recurso = ckan.elegir_recurso(ckan.recursos(s, PORTAL, PAQUETE), formatos=("CSV",))
        archivo = ckan.descargar_a_disco(s, recurso["url"])
        d, h = desde.isoformat(), hasta.isoformat()
        for fila in ckan.filas_csv(archivo):
            item = fila_a_item(fila)
            if item and (self.ultima_fecha_fuente or "") < item.fecha:
                # Hasta qué fecha llega el archivo: el portal se actualiza con
                # semanas de demora y sin esto solo se vería "no trajo nada".
                self.ultima_fecha_fuente = item.fecha
            if item and d <= item.fecha <= h:
                item.extra["recurso_ckan"] = recurso["url"]
                yield Descarga(item, None)
