"""Proyectos ingresados por Mesa de Entradas del Senado.

El Senado no tiene un portal CKAN. Su buscador "Ingresados por Mesa de
Entradas" (POST /parlamentario/parlamentaria/fechaMesa) devuelve una tabla
HTML con columnas Exp, Tipo, Origen, Exp. HCD, Fec. Ing. Mesa Entrada y
Extracto, paginada con ?page=N dentro de la misma sesión. El formulario usa
campos bp[fechaDesdeMesa][day|month|year] y bp[fechaHastaMesa][...].
"""
from __future__ import annotations

from datetime import date
from typing import Iterator

from bs4 import BeautifulSoup

from .. import http
from ..modelo import Item, Jurisdiccion, fecha_iso
from .base import Conector, Descarga
from .hcdn import normalizar_expediente

BASE = "https://www.senado.gob.ar"
FORM = f"{BASE}/parlamentario/parlamentaria/"
BUSQUEDA = f"{BASE}/parlamentario/parlamentaria/fechaMesa"
MAX_PAGINAS = 60

TIPOS = {
    "PL": "ley", "PD": "declaración", "PR": "resolución", "PC": "comunicación",
    "OV": "oficial varios", "DV": "diversos", "CD": "comunicación de diputados",
    "PE": "mensaje del Poder Ejecutivo",
}


def campos_formulario(html: str) -> dict:
    """Campos ocultos del formulario (tokens), si los hay."""
    soup = BeautifulSoup(html, "lxml")
    return {i["name"]: i.get("value", "") for i in soup.select("input[type=hidden][name]")}


def parsear_tabla(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "lxml")
    filas = []
    for tabla in soup.select("table"):
        encabezados = [th.get_text(" ", strip=True).lower() for th in tabla.select("thead th, tr th")]
        if not encabezados or not any(h.startswith("exp") for h in encabezados):
            continue
        for tr in tabla.select("tbody tr") or tabla.select("tr")[1:]:
            celdas = tr.select("td")
            if len(celdas) < len(encabezados):
                continue
            valores = [c.get_text(" ", strip=True) for c in celdas]
            fila = dict(zip(encabezados, valores))
            enlace = celdas[0].select_one("a[href]")
            fila["_href"] = enlace["href"] if enlace else None
            filas.append(fila)
    return filas


def _campo(fila: dict, *prefijos: str) -> str:
    for k, v in fila.items():
        if any(k.startswith(p) for p in prefijos):
            return v
    return ""


def fila_a_item(fila: dict) -> Item | None:
    exp_txt, origen = _campo(fila, "exp"), _campo(fila, "origen")
    tipo = _campo(fila, "tipo").upper()
    fecha = fecha_iso(_campo(fila, "fec"))
    extracto = _campo(fila, "extracto")
    num, _, anio = exp_txt.partition("/")
    if not num.strip().isdigit() or not fecha:
        return None
    exp = normalizar_expediente(f"{num}-{origen or 'S'}-{anio}")
    href = fila.get("_href")
    url = href if href and href.startswith("http") else (BASE + href if href else BUSQUEDA)
    autor, _, resumen = extracto.partition(":")
    return Item(
        fuente="senado",
        id_externo=exp or exp_txt,
        tipo="proyecto_en_tramite",
        titulo=(resumen or extracto).strip().capitalize(),
        fecha=fecha,
        url=url,
        jurisdiccion=Jurisdiccion("nacional"),
        norma=f"Expediente {exp or exp_txt} ({TIPOS.get(tipo, tipo)})",
        organismo="Honorable Senado de la Nación",
        sumario_oficial=extracto,
        extra={"expediente": exp, "tipo_proyecto": tipo, "autor": autor.strip() if resumen else None,
               "exp_hcd": _campo(fila, "exp. hcd") or None},
    )


class Senado(Conector):
    nombre = "senado"
    descripcion = "Proyectos ingresados por Mesa de Entradas del Senado"
    frecuencia = "diaria"
    minimo_esperado_dia_habil = 0  # hay semanas sin ingresos (receso)

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        s = http.sesion()
        datos = campos_formulario(http.get(s, FORM).text)
        for prefijo, d in (("fechaDesdeMesa", desde), ("fechaHastaMesa", hasta)):
            datos[f"bp[{prefijo}][day]"] = str(d.day)
            datos[f"bp[{prefijo}][month]"] = str(d.month)
            datos[f"bp[{prefijo}][year]"] = str(d.year)
        r = http.post(s, BUSQUEDA, data=datos)
        pagina, vistos = 1, set()
        while True:
            nuevas = 0
            for fila in parsear_tabla(r.text):
                item = fila_a_item(fila)
                if item and item.id_externo not in vistos:
                    vistos.add(item.id_externo)
                    nuevas += 1
                    yield Descarga(item, None)
            pagina += 1
            if nuevas == 0 or pagina > MAX_PAGINAS or f"page={pagina}" not in r.text:
                break
            r = http.get(s, BUSQUEDA, params={"page": pagina})
