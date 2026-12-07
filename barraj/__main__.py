"""Arranque: `python -m barraj`, o los lanzadores."""

import sys


def main() -> None:
    from . import migracion, winapi
    from .textos import tx
    from .version import NOMBRE_APP

    if not winapi.es_unica_instancia():
        sys.exit(0)
    try:
        import PIL  # noqa: F401
        import pystray  # noqa: F401
    except ImportError as error:        # con pythonw, si no, no se vería nada
        winapi.mensaje_error(NOMBRE_APP, tx("arranque.faltan_librerias", error=error))
        sys.exit(1)

    # Una 2.x abierta seguiría escribiendo en la carpeta antigua. Guarda su
    # estado con cada cambio, así que cerrarla no pierde nada del día.
    if not winapi.cerrar_version_antigua(migracion.MUTEX_ANTIGUO, migracion.GUION_ANTIGUO):
        winapi.mensaje_error(NOMBRE_APP, tx("arranque.version_antigua"))
        sys.exit(1)
    migracion.migrar()

    winapi.activar_dpi_por_monitor()    # antes de crear cualquier ventana

    from .barra import BarraJ
    BarraJ().ejecutar()


if __name__ == "__main__":
    main()
