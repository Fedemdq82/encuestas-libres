"""Línea de comandos de la ingesta.

    python -m ingesta descargar            # baja lo nuevo de todas las fuentes
    python -m ingesta descargar --prueba   # prueba de humo: no guarda nada
    python -m ingesta procesar --esperar 45   # clasifica, redacta y audita con IA
    python -m ingesta diaria               # las dos cosas, como corre en GitHub Actions
    python -m ingesta estado               # cuántos items hay en cada estado
    python -m ingesta relevar URL          # enlaces de un sitio, para armar un conector
    python -m ingesta historico --desde 2021-01-01   # histórico sin IA, para análisis
"""
from __future__ import annotations

import argparse
import collections
import itertools
import os
import sys
import traceback
from datetime import date, timedelta

from . import almacen, auditar, clasificar, config, fichas, http, lotes, motor_cli
from .conectores import todos

SOLAPAMIENTO = {"hcdn": 15, "senado": 7, "infoleg": 21, "saij_provincial": 30,
                "legislatura_tucuman": 14, "concejo_smt": 14}


def ventana(conector, hoy: date) -> tuple[date, date]:
    """Desde dónde revisar: la última fecha cubierta menos un margen, porque
    algunas fuentes cargan con demora. Lo ya guardado no se repite."""
    estado = almacen.leer_estado(conector.nombre)
    if "hasta" in estado:
        desde = date.fromisoformat(estado["hasta"]) - timedelta(days=SOLAPAMIENTO.get(conector.nombre, 1))
    else:
        desde = hoy - timedelta(days=config.ingesta()["dias_iniciales"])
    return desde, hoy


def cursor_nuevo(previo: dict, hasta: date, hoy: date, hubo_datos: bool) -> dict:
    """Estado a guardar tras revisar una fuente. Al cargar el histórico
    (--hasta en el pasado) el cursor no retrocede: la corrida diaria sigue
    desde donde iba."""
    def mayor(a, b):
        return max(x for x in (a, b) if x) if (a or b) else None
    return {
        "hasta": mayor(previo.get("hasta"), hasta.isoformat()),
        "corrida": almacen.ahora(),
        "ultimo_con_datos": mayor(previo.get("ultimo_con_datos"), hoy.isoformat() if hubo_datos else None),
    }


DIAS_SIN_DATOS_TOLERADOS = 5  # cubre fines de semana largos y feriados puente


def sin_novedades(c, res: dict, hoy: date, desde: date) -> str | None:
    """Alerta si una fuente que publica todos los días hábiles lleva más de
    5 días sin traer nada: suele ser un bloqueo o un cambio de formato. Con
    feriados un día puede venir vacío sin que sea un problema."""
    if not c.minimo_esperado_dia_habil or res["vistos"]:
        return None
    ultimo = almacen.leer_estado(c.nombre).get("ultimo_con_datos")
    referencia = date.fromisoformat(ultimo) if ultimo else desde
    if (hoy - referencia).days > DIAS_SIN_DATOS_TOLERADOS:
        return (f"sin publicaciones desde {referencia}: revisar si el sitio bloquea "
                "el acceso o cambió de formato (python -m ingesta diagnostico)")
    return None


def descargar(args) -> dict:
    hoy = date.fromisoformat(args.hasta) if args.hasta else date.today()
    reporte = {"fecha": hoy.isoformat(), "inicio": almacen.ahora(), "fuentes": {}}
    for c in todos():
        if args.fuente and c.nombre not in args.fuente:
            continue
        if c.frecuencia == "semanal" and hoy.weekday() != 0 and not args.forzar_semanales:
            continue
        c.historico = bool(getattr(args, "historico", False))
        desde, hasta = ventana(c, hoy)
        if args.desde:
            desde = date.fromisoformat(args.desde)
        print(f"[{c.nombre}] {desde} a {hasta}")
        res = {"desde": desde.isoformat(), "hasta": hasta.isoformat(), "nuevos": 0, "vistos": 0}
        try:
            descargas = c.descargar(desde, hasta)
            if args.prueba:
                descargas = itertools.islice(descargas, args.limite)
            for d in descargas:
                res["vistos"] += 1
                if args.prueba:
                    print(f"  {d.item.fecha} {d.item.jurisdiccion.clave()} | {d.item.titulo[:90]}")
                    continue
                if almacen.guardar_item(d.item, d.original, d.extension,
                                        estado="historico" if args.historico else "descargado"):
                    res["nuevos"] += 1
            if not args.prueba:
                previo = almacen.leer_estado(c.nombre)
                almacen.guardar_estado(c.nombre, cursor_nuevo(previo, hasta, hoy, bool(res["vistos"])))
        except http.SoloDesdeArgentina as e:
            # Conocido y no se arregla con código: se informa sin hacer fallar la corrida.
            res["omitida"] = (f"{e}. Correr la ingesta desde una máquina en Argentina; si la PC "
                              "tiene una VPN prendida, apagarla (con VPN el sitio también rechaza).")
            print(f"  OMITIDA: {res['omitida']}")
        except Exception as e:  # noqa: BLE001 - una fuente caída no frena a las demás
            res["error"] = f"{type(e).__name__}: {e}"
            traceback.print_exc()
        if c.ultima_fecha_fuente:
            res["ultima_en_fuente"] = c.ultima_fecha_fuente
        alerta = sin_novedades(c, res, hoy, desde)
        if alerta and "error" not in res:
            res["alerta"] = alerta
        print(f"  -> {res}")
        reporte["fuentes"][c.nombre] = res
    reporte["fin"] = almacen.ahora()
    if not args.prueba and not args.historico:  # el histórico no cuenta como corrida del día
        almacen.escribir(almacen.RAIZ / "corridas" / f"{hoy.isoformat()}.json", reporte)
    return reporte


MANEJADORES = {
    "clasificar": (clasificar.manejar, clasificar.revertir),
    "redactar": (fichas.manejar, fichas.revertir),
    "auditar": (auditar.manejar, auditar.revertir),
}


def procesar(args) -> None:
    if not os.environ.get("ANTHROPIC_API_KEY") and not motor_cli.disponible():
        print("Sin ANTHROPIC_API_KEY ni CLAUDE_CODE_OAUTH_TOKEN: se omite el procesamiento con IA.")
        return
    print("Motor de IA:", "Claude Code con la suscripción" if motor_cli.disponible()
          else "Batches API con clave de API")
    lotes.MANEJADORES.update(MANEJADORES)
    esperar = args.esperar
    if not motor_cli.disponible():
        print("Recogiendo lotes pendientes de corridas anteriores")
        lotes.recoger(MANEJADORES)
    for paso, enviar in (("Clasificar", clasificar.enviar), ("Redactar fichas", fichas.enviar),
                         ("Auditar fichas", auditar.enviar)):
        print(paso)
        if enviar():
            pendientes = lotes.recoger(MANEJADORES, esperar_minutos=esperar)
            if pendientes:
                print(f"  {pendientes} lote(s) siguen en curso; se recogen en la próxima corrida")
                return


def estado(_args) -> None:
    cuenta = collections.Counter((r["fuente"], r.get("estado")) for r in almacen.items())
    for (fuente, est), n in sorted(cuenta.items()):
        print(f"{fuente:20} {est:22} {n}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="python -m ingesta")
    sub = p.add_subparsers(dest="cmd", required=True)
    for nombre in ("descargar", "diaria"):
        sp = sub.add_parser(nombre)
        sp.add_argument("--fuente", action="append", help="limitar a una fuente (repetible)")
        sp.add_argument("--desde", help="AAAA-MM-DD, pisa el cursor guardado")
        sp.add_argument("--hasta", help="AAAA-MM-DD, por defecto hoy")
        sp.add_argument("--historico", action="store_true",
                        help="carga de histórico: guarda sin pasar por la IA")
        sp.add_argument("--forzar-semanales", action="store_true", help="correr InfoLEG y SAIJ aunque no sea lunes")
        sp.add_argument("--prueba", action="store_true", help="no guarda nada, muestra lo que encuentra")
        sp.add_argument("--limite", type=int, default=5, help="con --prueba, máximo por fuente")
        sp.add_argument("--esperar", type=float, default=45, help="minutos de espera por lote de IA")
    sp = sub.add_parser("procesar")
    sp.add_argument("--esperar", type=float, default=45)
    sub.add_parser("estado")
    sub.add_parser("diagnostico", help="qué responde cada sitio oficial")
    sp = sub.add_parser("historico", help="descarga histórica sin IA, para análisis")
    sp.add_argument("--desde", default="2021-01-01")
    sp.add_argument("--fuente", action="append", help="infoleg, saij_provincial, hcdn_proyectos, "
                    "hcdn_tramite, tucuman_expedientes (repetible)")
    sp = sub.add_parser("relevar", help="enlaces y rutas de API de un sitio, para armar un conector")
    sp.add_argument("urls", nargs="+")
    sp.add_argument("--contexto", action="append", default=[],
                    help="texto a buscar en los scripts de la página (repetible)")
    args = p.parse_args(argv)

    if args.cmd == "diagnostico":
        from . import diagnostico
        return diagnostico.main()
    if args.cmd == "historico":
        from . import historico
        return historico.main(args.desde, args.fuente)
    if args.cmd == "relevar":
        from . import relevar
        s = http.sesion()
        for u in args.urls:
            relevar.relevar(u, s, tuple(args.contexto))
        return 0
    if args.cmd == "estado":
        estado(args)
        return 0
    if args.cmd == "procesar":
        procesar(args)
        return 0
    reporte = descargar(args)
    if args.cmd == "diaria" and not args.prueba:
        procesar(args)
    problemas = {k: v.get("error") or v.get("alerta") for k, v in reporte["fuentes"].items()
                 if v.get("error") or v.get("alerta")}
    omitidas = {k: v["omitida"] for k, v in reporte["fuentes"].items() if v.get("omitida")}
    for k, v in omitidas.items():
        print(f"\nAVISO {k}: {v}")
    if problemas:
        print("\nFuentes con problemas:")
        for k, v in problemas.items():
            print(f"  {k}: {v}")
        # Una fuente caída no frena las demás ni pone en rojo toda la corrida:
        # el guardián la informa con el nivel de esa fuente (config/guardian.yaml).
        # Solo falla si no anduvo ninguna.
        if len(problemas) + len(omitidas) >= len(reporte["fuentes"]):
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
