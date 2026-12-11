"""python -m guardian                 revisa todo, dispara la ingesta si se atrasó,
                                    abre/actualiza/cierra el issue y escribe estado.json
   python -m guardian --solo-leer      muestra los hallazgos sin tocar GitHub ni archivos
   python -m guardian --sin-red        sin probar la app ni los enlaces

En GitHub Actions usa GITHUB_TOKEN y GITHUB_REPOSITORY. Sin token revisa solo
los datos del repositorio.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests
import yaml

from . import (Hallazgo, armar_estado, claves_en_cuerpo, cuerpo_issue, enlaces, estado_robot, hora_ar,
               horarios, leer_cron, muestra_por_sitio, revisar_corridas, revisar_datos,
               ultima_corrida)

RAIZ = Path(__file__).resolve().parent.parent
DATOS = Path(os.environ.get("ENCUESTAS_DATOS", RAIZ / "datos"))
ESTADO_APP = RAIZ / "docs" / "app" / "datos" / "estado.json"
MARCA = "<!-- guardian -->"
ETIQUETA = "guardian"
TITULO = "Guardián: problemas en la actualización diaria"


class GitHub:
    def __init__(self, repo: str, token: str):
        self.base = f"https://api.github.com/repos/{repo}"
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bearer {token}",
                               "Accept": "application/vnd.github+json",
                               "X-GitHub-Api-Version": "2022-11-28"})

    def get(self, ruta, **params):
        r = self.s.get(self.base + ruta, params=params, timeout=30)
        r.raise_for_status()
        return r.json()

    def send(self, metodo, ruta, cuerpo):
        r = self.s.request(metodo, self.base + ruta, json=cuerpo, timeout=30)
        r.raise_for_status()
        return r.json() if r.content else {}


def revisar_app(cfg: dict, dia: int) -> list[Hallazgo]:
    hallazgos: list[Hallazgo] = []
    url = cfg["app_url"]
    s = requests.Session()
    s.headers["User-Agent"] = "lupa-ciudadana-guardian"
    try:
        r = s.get(url, timeout=30)
        if r.status_code != 200:
            hallazgos.append(Hallazgo("app", "problema", f"La app no abre: {url} respondió {r.status_code}.", url))
    except requests.RequestException as e:
        hallazgos.append(Hallazgo("app", "problema", f"La app no abre: {type(e).__name__}.", url))

    urls: list[str] = []
    for nombre in cfg.get("datos_app", []):
        u = url.rstrip("/") + "/datos/" + nombre
        try:
            r = s.get(u, timeout=60)
            r.raise_for_status()
            urls += enlaces(r.json())
        except (requests.RequestException, ValueError) as e:
            hallazgos.append(Hallazgo(f"app_datos:{nombre}", "problema",
                                      f"La app no puede leer {nombre}: {type(e).__name__}.", u))

    for u in muestra_por_sitio(urls, cfg.get("enlaces_por_sitio", 3), dia):
        try:
            r = s.head(u, timeout=20, allow_redirects=True)
            if r.status_code in (403, 405, 501):
                r = s.get(u, timeout=20, allow_redirects=True, stream=True)
                r.close()
        except requests.RequestException:
            continue  # bloqueo o tiempo de espera: no se puede saber desde acá
        if r.status_code in (404, 410):
            hallazgos.append(Hallazgo(f"enlace:{u}", "aviso",
                                      f"Enlace roto en la app ({r.status_code}): {u}", u))
    return hallazgos


def gestionar_issue(gh: GitHub, hallazgos: list[Hallazgo], corrida_url: str | None,
                    avisar_a: str | None) -> str | None:
    """Un solo issue abierto con la marca del guardián: se crea si hay problemas,
    se actualiza (con un comentario si aparece algo nuevo, para que llegue el
    mail) y se cierra cuando ya no hay problemas. Devuelve su dirección."""
    abiertos = [i for i in gh.get("/issues", state="open", per_page=100)
                if MARCA in (i.get("body") or "") and "pull_request" not in i]
    issue = abiertos[0] if abiertos else None
    problemas = [h for h in hallazgos if h.nivel == "problema"]
    cuerpo = cuerpo_issue(hallazgos, corrida_url, avisar_a)

    if not problemas:
        if issue:
            gh.send("POST", f"/issues/{issue['number']}/comments",
                    {"body": "Todo en orden de nuevo. Cierro el issue."})
            gh.send("PATCH", f"/issues/{issue['number']}", {"state": "closed", "state_reason": "completed"})
        return None

    titulo = f"{TITULO} ({len(problemas)})"
    if not issue:
        try:
            issue = gh.send("POST", "/issues", {"title": titulo, "body": cuerpo, "labels": [ETIQUETA]})
        except requests.HTTPError:
            issue = gh.send("POST", "/issues", {"title": titulo, "body": cuerpo})
        return issue["html_url"]

    nuevos = [h for h in problemas if h.clave not in claves_en_cuerpo(issue.get("body"))]
    if nuevos or issue["body"] != cuerpo or issue["title"] != titulo:
        gh.send("PATCH", f"/issues/{issue['number']}", {"title": titulo, "body": cuerpo})
    if nuevos:
        texto = "Problemas nuevos:\n" + "\n".join(
            f"- {h.texto}" + (f" [Ver]({h.enlace})" if h.enlace else "") for h in nuevos)
        gh.send("POST", f"/issues/{issue['number']}/comments", {"body": texto})
    return issue["html_url"]


def escribir_estado(contenido: dict) -> bool:
    """Escribe estado.json solo si cambió algo además de la marca de tiempo."""
    previo = {}
    if ESTADO_APP.exists():
        previo = json.loads(ESTADO_APP.read_text(encoding="utf-8"))
        previo.pop("generado", None)
    if previo == contenido:
        return False
    ESTADO_APP.write_text(json.dumps(
        {**contenido, "generado": datetime.now(timezone.utc).isoformat(timespec="seconds")},
        ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return True


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m guardian")
    p.add_argument("--solo-leer", action="store_true", help="no dispara, no toca issues ni archivos")
    p.add_argument("--sin-red", action="store_true", help="no prueba la app ni los enlaces")
    args = p.parse_args(argv)

    cfg = yaml.safe_load((RAIZ / "config" / "guardian.yaml").read_text(encoding="utf-8"))
    ahora = datetime.now(timezone.utc)
    hoy = ahora.astimezone(timezone.utc).date()
    workflow = cfg["workflow_ingesta"]
    ultimo, proximo = horarios(leer_cron((RAIZ / ".github" / "workflows" / workflow).read_text(encoding="utf-8")), ahora)

    hallazgos: list[Hallazgo] = []
    repo, token = os.environ.get("GITHUB_REPOSITORY"), os.environ.get("GITHUB_TOKEN")
    gh = GitHub(repo, token) if repo and token else None
    esta_corrida = os.environ.get("GITHUB_RUN_ID")

    # Los tres robots (ver ROBOTS.md). Sin la lista en la config, solo la ingesta.
    robots = cfg.get("robots") or [{"id": "ingesta", "workflow": workflow, "nombre": "la ingesta", "en_pc": True}]
    corridas: dict[str, list[dict]] = {}
    proximos: dict[str, datetime | None] = {}
    if gh:
        for robot in robots:
            wf = robot["workflow"]
            try:
                runs = gh.get(f"/actions/workflows/{wf}/runs", per_page=30)["workflow_runs"]
            except requests.HTTPError as e:
                hallazgos.append(Hallazgo(f"{robot['id']}:sin_workflow", "problema",
                                          f"No se pudo leer el robot «{robot['nombre']}» ({wf}): "
                                          f"{e.response.status_code}.", None, robot["id"]))
                continue
            # El guardián no se juzga por la corrida que está haciendo ahora.
            runs = [r for r in runs if str(r["id"]) != esta_corrida]
            corridas[robot["id"]] = runs
            ult = prox = None
            if not robot.get("solo_resultado"):
                ult, prox = horarios(leer_cron((RAIZ / ".github" / "workflows" / wf).read_text(encoding="utf-8")), ahora)
            proximos[robot["id"]] = prox
            h, disparar = revisar_corridas(runs, ult, ahora, cfg, robot)
            if disparar and not args.solo_leer:
                try:
                    gh.send("POST", f"/actions/workflows/{wf}/dispatches", {"ref": "main"})
                    print(f"{robot['nombre']}: disparado a mano ({hora_ar(ahora)})")
                except requests.HTTPError as e:
                    h.append(Hallazgo(f"{robot['id']}:disparo" if robot["id"] != "ingesta" else "disparo",
                                      "problema", f"El guardián no pudo disparar «{robot['nombre']}»: "
                                      f"{e.response.status_code}.", None, robot["id"]))
            hallazgos += h
    else:
        print("Sin GITHUB_TOKEN/GITHUB_REPOSITORY: no se revisan las corridas de Actions.")

    for h in revisar_datos(DATOS, hoy, cfg):
        h.robot = h.robot or "ingesta"
        hallazgos.append(h)
    if not args.sin_red:
        hallazgos += revisar_app(cfg, ahora.timetuple().tm_yday)

    for h in hallazgos:
        print(f"[{h.nivel}] {h.texto}" + (f"  {h.enlace}" if h.enlace else ""))
    if not hallazgos:
        print("Todo en orden.")
    if args.solo_leer:
        return 0

    issue = None
    if gh:
        server = os.environ.get("GITHUB_SERVER_URL", "https://github.com")
        run_id = os.environ.get("GITHUB_RUN_ID")
        corrida_url = f"{server}/{repo}/actions/runs/{run_id}" if run_id else None
        avisar_a = cfg.get("avisar_a") or os.environ.get("GITHUB_REPOSITORY_OWNER")
        issue = gestionar_issue(gh, hallazgos, corrida_url, avisar_a)
        if issue:
            print("Issue:", issue)

    filas = [estado_robot(r, corridas[r["id"]], hallazgos, proximos.get(r["id"]))
             for r in robots if r["id"] in corridas]
    if escribir_estado(armar_estado(hallazgos, ultima_corrida(DATOS), proximo, issue, filas)):
        print("estado.json actualizado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
