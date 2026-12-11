"""Contrato que cumple cada conector.

Sumar una fuente nueva (otra provincia, un municipio, una comuna) es escribir
una clase que herede de `Conector` y registrarla en `conectores/__init__.py`,
o, si la fuente es un listado HTML simple, agregar una entrada en
`config/fuentes.yaml` sin escribir código (ver `pagina_listado.py`).
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Iterator

from .. import almacen
from ..modelo import Item


@dataclass
class Descarga:
    item: Item
    original: bytes | None = None   # bytes exactos que devolvió la fuente
    extension: str = "html"


class Conector:
    nombre: str = ""
    descripcion: str = ""
    # "diaria" corre todos los días; "semanal" solo los lunes (datasets pesados).
    frecuencia: str = "diaria"
    # Si es mayor que cero, la fuente publica todos los días hábiles y la
    # corrida avisa cuando pasan más de 5 días sin traer nada: suele
    # significar que el sitio bloquea el acceso o cambió de formato.
    minimo_esperado_dia_habil: int = 0
    # Fecha más nueva que trae la fuente aunque quede fuera de la ventana
    # (la completa el conector si la conoce; se guarda en el reporte).
    ultima_fecha_fuente: str | None = None
    # Carga de histórico (--historico): el conector puede usar otro camino
    # para fechas viejas, si el de todos los días solo da lo último.
    historico: bool = False

    def descargar(self, desde: date, hasta: date) -> Iterator[Descarga]:
        raise NotImplementedError

    def ya_guardado(self, id_externo: str) -> bool:
        """Para saltear pedidos de detalle de lo que ya se descargó antes."""
        return almacen.existe_id(self.nombre, id_externo)
