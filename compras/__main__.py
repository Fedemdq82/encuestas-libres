"""python -m compras            -> arma docs/app/datos/compras.json y compras_actuales.json
python -m compras nacion [DIAS] -> baja adjudicaciones del Boletín Oficial de la Nación (tercera sección)
python -m compras descargar  -> baja las compras adjudicadas del portal de Tucumán (correr desde Argentina)
python -m compras listado    -> baja el listado completo del portal (rubro oficial de cada compra), para el autoaprendizaje
"""
import sys

from compras import actuales, boletin_nacion, comparar, portal_tucuman

if len(sys.argv) > 1 and sys.argv[1] == "descargar":
    ids = [int(x) for x in sys.argv[2:]] or None
    hechas = portal_tucuman.descargar(ids)
    print(f"{len(hechas)} compras descargadas en datos/compras/tucuman/")
    sys.exit(0)
if len(sys.argv) > 1 and sys.argv[1] == "listado":
    todas = portal_tucuman.bajar_listado()
    print(f"{len(todas)} compras del listado en {portal_tucuman.LISTADO_PORTAL}")
    sys.exit(0 if todas else 1)
if len(sys.argv) > 1 and sys.argv[1] == "nacion":
    boletin_nacion.descargar(int(sys.argv[2]) if len(sys.argv) > 2 else 30)
    sys.exit(boletin_nacion.main())
sys.exit(comparar.main() or actuales.main() or boletin_nacion.main())
