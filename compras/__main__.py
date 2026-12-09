"""python -m compras            -> arma docs/app/datos/compras.json y compras_actuales.json
python -m compras descargar  -> baja las compras adjudicadas del portal de Tucumán (correr desde Argentina)
"""
import sys

from compras import actuales, comparar, portal_tucuman

if len(sys.argv) > 1 and sys.argv[1] == "descargar":
    ids = [int(x) for x in sys.argv[2:]] or None
    hechas = portal_tucuman.descargar(ids)
    print(f"{len(hechas)} compras descargadas en datos/compras/tucuman/")
    sys.exit(0)
sys.exit(comparar.main() or actuales.main())
