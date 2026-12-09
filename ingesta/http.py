"""Cliente HTTP prudente: se identifica, reintenta y espera entre pedidos.

Los sitios oficiales no son APIs: no hay que golpearlos. Una pausa fija entre
pedidos al mismo sitio y reintentos con espera creciente alcanzan.
"""
from __future__ import annotations

import tempfile
import time
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlparse

import certifi

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

USER_AGENT = "encuestas-libres/0.1 (+https://github.com/fedemdq82/encuestas-libres)"
PAUSA_SEGUNDOS = 1.0
TIMEOUT = 60

_ultimo_pedido: dict[str, float] = {}


# Algunos sitios oficiales (por ejemplo www.smt.gob.ar) mandan su certificado
# sin el intermedio de la cadena. Los navegadores lo completan solos; acá se
# suman los intermedios públicos que faltan, guardados en config/certificados.
# La verificación TLS sigue activa: solo se completa la cadena.
CERTIFICADOS_EXTRA = Path(__file__).resolve().parents[1] / "config" / "certificados"


@lru_cache(maxsize=1)
def _bundle() -> str:
    extras = sorted(CERTIFICADOS_EXTRA.glob("*.pem")) if CERTIFICADOS_EXTRA.exists() else []
    if not extras:
        return certifi.where()
    f = tempfile.NamedTemporaryFile("w", suffix=".pem", delete=False, encoding="utf-8")
    f.write(Path(certifi.where()).read_text(encoding="utf-8"))
    for e in extras:
        f.write("\n" + e.read_text(encoding="utf-8"))
    f.close()
    return f.name


def sesion() -> requests.Session:
    s = requests.Session()
    s.headers["User-Agent"] = USER_AGENT
    s.verify = _bundle()
    reintentos = Retry(
        total=4,
        backoff_factor=2,
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "POST"),
    )
    s.mount("https://", HTTPAdapter(max_retries=reintentos))
    s.mount("http://", HTTPAdapter(max_retries=reintentos))
    return s


def _esperar_turno(url: str) -> None:
    host = urlparse(url).netloc
    espera = _ultimo_pedido.get(host, 0) + PAUSA_SEGUNDOS - time.monotonic()
    if espera > 0:
        time.sleep(espera)
    _ultimo_pedido[host] = time.monotonic()


class SoloDesdeArgentina(Exception):
    """El sitio rechaza conexiones desde fuera del país (por ejemplo, desde los
    servidores de GitHub). No es un error del conector: hay que correrlo desde
    una máquina en Argentina (ver docs/INGESTA.md)."""


def _verificar(r: requests.Response) -> requests.Response:
    if r.status_code == 403 and "solo admite conexiones desde la rep" in r.text.lower():
        raise SoloDesdeArgentina(f"{r.url} solo acepta conexiones desde Argentina")
    r.raise_for_status()
    return r


def get(s: requests.Session, url: str, **kw) -> requests.Response:
    _esperar_turno(url)
    return _verificar(s.get(url, timeout=kw.pop("timeout", TIMEOUT), **kw))


def post(s: requests.Session, url: str, **kw) -> requests.Response:
    _esperar_turno(url)
    return _verificar(s.post(url, timeout=kw.pop("timeout", TIMEOUT), **kw))
