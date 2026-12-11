"""Guardián de la actualización diaria.

Corre en los servidores de GitHub (no en la PC de la ingesta), así sigue
funcionando aunque esa máquina esté apagada. Revisa:

- los tres robots (ingesta diaria, compras del país y el propio guardián): que
  la corrida programada haya arrancado (si no, la dispara) y que la última no
  haya fallado;
- que no haya corridas esperando en la cola (señal de que el runner está apagado);
- que la última corrida no haya fallado;
- el reporte de salud del día (datos/corridas/): errores, alertas y fuentes omitidas;
- cuántos días hábiles lleva cada fuente sin traer publicaciones;
- que la app publicada abra, que sus datos sean JSON válido y que los enlaces
  a sitios oficiales no den 404.

Los resultados van a un issue de GitHub que se abre, se actualiza y se cierra
solo, y a docs/app/datos/estado.json, que la app muestra como "última
actualización".

Este módulo tiene la lógica sin efectos (fácil de probar). Lo que habla con
GitHub y con la red está en __main__.py.
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

ARGENTINA = timezone(timedelta(hours=-3))
EN_COLA = {"queued", "waiting", "pending", "requested"}
ACTIVAS = EN_COLA | {"in_progress"}
BIEN = {"success", "skipped", "neutral"}


@dataclass
class Hallazgo:
    clave: str      # estable entre corridas, para saber si un problema es nuevo
    nivel: str      # "problema" (abre issue) o "aviso"
    texto: str      # en castellano, para una persona
    enlace: str | None = None
    robot: str | None = None  # id del robot al que corresponde (ver config/guardian.yaml)

    def dict(self) -> dict:
        return {k: v for k, v in asdict(self).items() if v is not None}


# ---------- fechas ----------

def hora_ar(dt: datetime) -> str:
    a = dt.astimezone(ARGENTINA)
    return f"{a.day}/{a.month} {a:%H:%M}"


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def dias_habiles_entre(desde: date, hasta: date) -> int:
    """Días de lunes a viernes después de `desde` y hasta `hasta` inclusive.
    No descuenta feriados: por eso las tolerancias tienen margen."""
    n, d = 0, desde
    while d < hasta:
        d += timedelta(days=1)
        if d.weekday() < 5:
            n += 1
    return n


def _rango(campo: str, minimo: int, maximo: int) -> set[int]:
    if campo == "*":
        return set(range(minimo, maximo + 1))
    if campo.startswith("*/"):
        return set(range(minimo, maximo + 1, int(campo[2:])))
    valores: set[int] = set()
    for parte in campo.split(","):
        if "-" in parte:
            a, b = parte.split("-")
            valores.update(range(int(a), int(b) + 1))
        else:
            valores.add(int(parte))
    return valores


def leer_cron(workflow: str) -> str:
    """La primera línea `cron:` del workflow de la ingesta."""
    m = re.search(r"cron:\s*[\"']([^\"']+)[\"']", workflow)
    if not m:
        raise ValueError("el workflow de la ingesta no tiene una línea cron")
    return m.group(1)


def horarios(cron: str, ahora: datetime) -> tuple[datetime, datetime]:
    """Último horario programado que ya pasó y el próximo, en UTC.
    Entiende la forma "M H * * D" (minuto y hora fijos, días de la semana)."""
    minuto, hora, dia_mes, mes, dia_sem = cron.split()
    if dia_mes != "*" or mes != "*":
        raise ValueError(f"cron no soportado por el guardián: {cron}")
    minutos, horas = _rango(minuto, 0, 59), _rango(hora, 0, 23)
    # En cron 0 y 7 son domingo; en Python lunes es 0.
    dias = {(d - 1) % 7 for d in _rango(dia_sem, 0, 7)}
    candidatos = []
    base = ahora.astimezone(timezone.utc).date()
    for delta in range(-8, 9):
        d = base + timedelta(days=delta)
        if d.weekday() in dias:
            candidatos += [datetime(d.year, d.month, d.day, h, m, tzinfo=timezone.utc)
                           for h in horas for m in minutos]
    candidatos.sort()
    ultimo = max(c for c in candidatos if c <= ahora)
    proximo = min(c for c in candidatos if c > ahora)
    return ultimo, proximo


# ---------- corridas en GitHub Actions ----------

def revisar_corridas(runs: list[dict], ultimo_horario: datetime | None, ahora: datetime,
                     cfg: dict, robot: dict | None = None) -> tuple[list[Hallazgo], bool]:
    """runs: corridas del workflow del robot, de la más nueva a la más vieja,
    como las da la API de GitHub. Devuelve los hallazgos y si hay que dispararlo.
    Sin robot se entiende la ingesta diaria (lo de siempre). Con ultimo_horario
    None no se revisa el atraso (el guardián no puede atrasarse a sí mismo)."""
    robot = robot or {"id": "ingesta", "nombre": "la ingesta", "en_pc": True}
    rid = robot["id"]
    de = robot.get("de") or ("de la ingesta" if rid == "ingesta" else f"de «{robot['nombre']}»")
    pre = "" if rid == "ingesta" else f"{rid}:"
    hallazgos: list[Hallazgo] = []
    margen = timedelta(minutes=30)
    for r in runs:
        creada = parse_iso(r["created_at"])
        if r["status"] in EN_COLA and ahora - creada > timedelta(hours=cfg.get("horas_en_cola", 1)):
            horas = int((ahora - creada).total_seconds() // 3600)
            causa = ("Casi siempre es que la PC de la ingesta está apagada, suspendida o sin "
                     "internet: prendela y fijate que el servicio del runner esté corriendo."
                     if robot.get("en_pc") else "GitHub está demorado; si sigue así, cancelala y corrila a mano.")
            hallazgos.append(Hallazgo(
                f"{pre}en_cola:{r['id']}", "problema",
                f"Hay una corrida {de} esperando en la cola desde hace {horas} h "
                f"(desde el {hora_ar(creada)}). {causa}", r.get("html_url"), rid))

    activas = [r for r in runs if r["status"] in ACTIVAS]
    disparar = False
    desde_horario = ([r for r in runs if parse_iso(r["created_at"]) >= ultimo_horario - margen]
                     if ultimo_horario else runs)
    atraso = ahora - ultimo_horario if ultimo_horario else timedelta(0)
    if not desde_horario and atraso > timedelta(hours=cfg.get("tolerancia_atraso_horas", 2)):
        horas = int(atraso.total_seconds() // 3600)
        disparar = bool(robot.get("disparar_si_atrasa", cfg.get("disparar_si_atrasa", True))) and not activas
        accion = (" El guardián la dispara a mano." if disparar else
                  " Ya hay una corrida en curso o en cola." if activas else "")
        hallazgos.append(Hallazgo(
            f"{pre}atrasada:{ultimo_horario:%Y-%m-%dT%H%M}", "aviso" if disparar or activas else "problema",
            f"La corrida programada {de} del {hora_ar(ultimo_horario)} no arrancó: GitHub la "
            f"lleva atrasada {horas} h.{accion}", None, rid))

    terminadas = [r for r in runs if r["status"] == "completed"]
    if terminadas and terminadas[0].get("conclusion") not in BIEN:
        r = terminadas[0]
        hallazgos.append(Hallazgo(
            f"{pre}fallo:{r['id']}", "problema",
            f"La última corrida {de} ({hora_ar(parse_iso(r['created_at']))}) terminó "
            f"con resultado «{r.get('conclusion')}». Abrí el enlace y mirá el paso en rojo.",
            r.get("html_url"), rid))
    return hallazgos, disparar


def estado_robot(robot: dict, runs: list[dict], hallazgos: list[Hallazgo],
                 proximo: datetime | None) -> dict:
    """Una fila de la tabla de robots que muestra la app: verde o rojo."""
    terminadas = [r for r in runs if r["status"] == "completed"]
    ultima = terminadas[0] if terminadas else None
    propios = [h for h in hallazgos if h.robot == robot["id"]]
    problemas = [h for h in propios if h.nivel == "problema"]
    return {
        "id": robot["id"],
        "nombre": robot["nombre"],
        "donde": robot.get("donde", ""),
        "cuando": robot.get("cuando", ""),
        "estado": "problema" if problemas else "ok",
        "ultima": ultima["created_at"] if ultima else None,
        "resultado": ultima.get("conclusion") if ultima else None,
        "enlace": ultima.get("html_url") if ultima else None,
        "proxima": proximo.isoformat() if proximo else None,
        "detalle": problemas[0].texto if problemas else (propios[0].texto if propios else None),
    }


# ---------- datos que dejó la ingesta ----------

def ultima_corrida(datos: Path) -> dict | None:
    archivos = sorted((datos / "corridas").glob("*.json"))
    if not archivos:
        return None
    return json.loads(archivos[-1].read_text(encoding="utf-8"))


def revisar_datos(datos: Path, hoy: date, cfg: dict) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    corrida = ultima_corrida(datos)
    if corrida is None:
        return [Hallazgo("sin_corridas", "problema", "No hay ningún reporte de corrida en datos/corridas/.")]

    fecha = date.fromisoformat(corrida["fecha"])
    atraso = dias_habiles_entre(fecha, hoy)
    if atraso > 1:
        hallazgos.append(Hallazgo(
            "datos_viejos", "problema",
            f"Los datos son viejos: la última corrida que guardó resultados es del "
            f"{fecha.day}/{fecha.month} ({atraso} días hábiles atrás)."))

    for nombre, res in corrida.get("fuentes", {}).items():
        if "error" in res:
            nivel = cfg.get("fuentes", {}).get(nombre, cfg.get("fuente_por_defecto", {})).get("nivel", "problema")
            hallazgos.append(Hallazgo(
                f"error:{nombre}", nivel,
                f"{nombre}: la descarga falló ({res['error'][:200]}). Puede ser el sitio caído "
                "o un cambio de formato: correr «python -m ingesta diagnostico»."))
        if "alerta" in res:
            hallazgos.append(Hallazgo(f"alerta:{nombre}", "problema", f"{nombre}: {res['alerta']}"))
        ultima = res.get("ultima_en_fuente")
        if ultima and not res.get("vistos"):
            f = date.fromisoformat(ultima)
            atraso_fuente = (hoy - f).days
            if atraso_fuente > 14:
                hallazgos.append(Hallazgo(
                    f"fuente_atrasada:{nombre}", "aviso",
                    f"{nombre}: el sitio oficial publica sus datos con atraso; lo más nuevo que tiene "
                    f"es del {f.day}/{f.month}/{f.year} ({atraso_fuente} días). No es un error nuestro."))
        if "omitida" in res:
            hallazgos.append(Hallazgo(f"omitida:{nombre}", "aviso", f"{nombre}: omitida. {res['omitida']}"))

    por_defecto = cfg.get("fuente_por_defecto", {"dias_habiles": 15, "nivel": "aviso"})
    for archivo in sorted((datos / "estado").glob("*.json")):
        nombre = archivo.stem
        estado = json.loads(archivo.read_text(encoding="utf-8"))
        regla = {**por_defecto, **(cfg.get("fuentes", {}) or {}).get(nombre, {})}
        ultimo = estado.get("ultimo_con_datos")
        if not ultimo:
            hallazgos.append(Hallazgo(
                f"nunca:{nombre}", "aviso",
                f"{nombre}: todavía no trajo ninguna publicación. Si el sitio publica, "
                "revisar el conector."))
            continue
        dias = dias_habiles_entre(date.fromisoformat(ultimo), hoy)
        if dias > regla["dias_habiles"]:
            d = date.fromisoformat(ultimo)
            hallazgos.append(Hallazgo(
                f"silencio:{nombre}", regla["nivel"],
                f"{nombre}: {dias} días hábiles sin publicaciones nuevas (la última el "
                f"{d.day}/{d.month}). Puede ser un bloqueo del sitio o un cambio de formato."))
    return hallazgos


# ---------- enlaces dentro de los datos de la app ----------

def enlaces(obj) -> list[str]:
    """Todas las direcciones http(s) que aparecen en un JSON, sin repetir y en orden."""
    vistos: dict[str, None] = {}

    def recorrer(o):
        if isinstance(o, dict):
            for v in o.values():
                recorrer(v)
        elif isinstance(o, list):
            for v in o:
                recorrer(v)
        elif isinstance(o, str) and o.startswith(("http://", "https://")) and " " not in o:
            vistos.setdefault(o, None)

    recorrer(obj)
    return list(vistos)


def muestra_por_sitio(urls: list[str], por_sitio: int, semilla: int) -> list[str]:
    """Algunos enlaces de cada sitio. La semilla (el día del año) hace que cada
    día se prueben otros, así con el tiempo se recorren todos."""
    sitios: dict[str, list[str]] = {}
    for u in urls:
        sitios.setdefault(u.split("/")[2], []).append(u)
    elegidos = []
    for lista in sitios.values():
        inicio = (semilla * por_sitio) % len(lista)
        elegidos += (lista[inicio:] + lista[:inicio])[:por_sitio]
    return elegidos


# ---------- resumen ----------

def estado_general(hallazgos: list[Hallazgo]) -> str:
    if any(h.nivel == "problema" for h in hallazgos):
        return "problema"
    return "aviso" if hallazgos else "ok"


def armar_estado(hallazgos: list[Hallazgo], corrida: dict | None, proximo: datetime | None,
                 issue: str | None, robots: list[dict] | None = None) -> dict:
    """Contenido de docs/app/datos/estado.json (sin la marca de tiempo, que se
    agrega solo si algo cambió, para no hacer un commit en cada revisión)."""
    return {
        "version": 1,
        "estado": estado_general(hallazgos),
        "fecha_datos": corrida["fecha"] if corrida else None,
        "ultima_ingesta": corrida.get("fin") if corrida else None,
        "proxima_programada": proximo.isoformat() if proximo else None,
        "problemas": [{"nivel": h.nivel, "texto": h.texto} for h in hallazgos],
        "issue": issue,
        "robots": robots or [],
    }


def cuerpo_issue(hallazgos: list[Hallazgo], corrida_url: str | None, avisar_a: str | None) -> str:
    def lista(nivel):
        return "\n".join(
            f"- {h.texto}" + (f" [Ver]({h.enlace})" if h.enlace else "")
            for h in hallazgos if h.nivel == nivel) or "- Ninguno"
    claves = json.dumps(sorted(h.clave for h in hallazgos if h.nivel == "problema"))
    partes = [
        "<!-- guardian -->",
        f"<!-- claves: {claves} -->",
        "El guardián revisa la actualización diaria varias veces por día. Este issue "
        "se actualiza solo y se cierra cuando todo vuelve a estar en orden.",
        "",
        "## Problemas",
        lista("problema"),
        "",
        "## Avisos (no abren issue por sí solos)",
        lista("aviso"),
    ]
    if corrida_url:
        partes += ["", f"Última revisión: [corrida del guardián]({corrida_url})."]
    if avisar_a:
        partes += ["", f"cc @{avisar_a}"]
    return "\n".join(partes)


def claves_en_cuerpo(cuerpo: str) -> set[str]:
    m = re.search(r"<!-- claves: (\[.*?\]) -->", cuerpo or "")
    return set(json.loads(m.group(1))) if m else set()
