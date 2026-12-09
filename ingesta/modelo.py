"""Modelo común: todo lo que traen los conectores se convierte en un `Item`.

Un Item es una publicación oficial (norma, proyecto, consulta) tal como la
publicó la fuente. Todavía no es un "asunto": pasa a serlo si la clasificación
lo marca como candidato y un humano lo aprueba.
"""
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from datetime import date

# Niveles de gobierno. El voto de un asunto provincial o municipal queda
# habilitado solo para quien tenga domicilio en esa jurisdicción según el DNI.
# "comunal" son las comunas rurales (en Tucumán, el gobierno local más chico).
NIVELES = ("nacional", "provincial", "municipal", "comunal")

# Tipos de asunto del documento de diseño (paso 1).
TIPOS = (
    "norma_vigente",       # ley, decreto, DNU, resolución ya publicada
    "proyecto_en_tramite", # proyecto de ley u ordenanza
    "consulta_publica",    # elaboración participativa de normas
)


@dataclass
class Jurisdiccion:
    nivel: str = "nacional"
    provincia: str | None = None   # nombre oficial, ej. "Mendoza"
    municipio: str | None = None   # ej. "General Pueyrredón"

    def clave(self) -> str:
        """Identificador estable, ej. 'nacional', 'provincial/mendoza'."""
        partes = [self.nivel]
        if self.provincia:
            partes.append(slug(self.provincia))
        if self.municipio:
            partes.append(slug(self.municipio))
        return "/".join(partes)


@dataclass
class Item:
    fuente: str                 # nombre del conector, ej. "boletin_oficial"
    id_externo: str             # id que usa la fuente
    tipo: str                   # uno de TIPOS
    titulo: str
    fecha: str                  # ISO YYYY-MM-DD (publicación o ingreso)
    url: str                    # enlace al documento oficial
    jurisdiccion: Jurisdiccion = field(default_factory=Jurisdiccion)
    norma: str | None = None    # "Decreto 436/2026", "Expediente 1361-S-2026"
    organismo: str | None = None
    sumario_oficial: str | None = None  # síntesis que publica la propia fuente
    texto: str | None = None    # texto completo, si la fuente lo da
    url_texto: str | None = None  # PDF u HTML con el texto completo
    extra: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return f"{self.fuente}--{slug(self.id_externo)}"

    def to_dict(self) -> dict:
        d = asdict(self)
        d["id"] = self.id
        d["jurisdiccion_clave"] = self.jurisdiccion.clave()
        return d

    @classmethod
    def from_dict(cls, d: dict) -> "Item":
        d = {k: v for k, v in d.items() if k in cls.__dataclass_fields__}
        d["jurisdiccion"] = Jurisdiccion(**d.get("jurisdiccion") or {})
        return cls(**d)


def sha256(data: bytes | str) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def slug(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto)
    t = "".join(c for c in t if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", "-", t).strip("-")


def fecha_iso(valor: str | None) -> str | None:
    """Acepta 'YYYY-MM-DD', 'YYYYMMDD', 'DD/MM/YYYY' y variantes con hora."""
    v = (valor or "").strip()
    if not v or v.upper() == "NA":
        return None
    m = re.match(r"^(\d{4})-(\d{2})-(\d{2})", v)
    if m:
        return m.group(0)
    m = re.match(r"^(\d{4})(\d{2})(\d{2})$", v)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    m = re.match(r"^(\d{1,2})/(\d{1,2})/(\d{4})", v)
    if m:
        return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return None


def hoy() -> date:
    return date.today()
