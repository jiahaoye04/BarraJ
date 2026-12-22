"""Arranque: `python -m barraj`, o los lanzadores."""

import importlib.util
import sys


def main() -> None:
    from .version import IDENTIDAD, NOMBRE_APP
    from .winapi import poner_identidad
    poner_identidad(IDENTIDAD)          # antes de crear ninguna ventana, en los dos procesos

    if "--ventana" in sys.argv[1:]:     # la de ajustes: otro proceso, junto a la barra
        from . import ventana
        ventana.main()
        return

    from . import desarrollo, inicio_windows, migracion, winapi
    from .textos import tx

    con_windows = inicio_windows.ARGUMENTO in sys.argv[1:]
    llamada = winapi.Llamada()
    if not winapi.es_unica_instancia():
        if not con_windows:
            llamada.llamar()            # la que está abierta atiende
        sys.exit(0)
    try:
        import PIL  # noqa: F401
        import pystray  # noqa: F401
        if importlib.util.find_spec("webview") is None:     # importarla tarda y aquí no se usa
            raise ImportError("No module named 'webview'")
    except ImportError as error:        # con pythonw, si no, no se vería nada
        winapi.mensaje_error(NOMBRE_APP, tx("arranque.faltan_librerias", error=error))
        sys.exit(1)

    # Una 2.x abierta seguiría escribiendo en la carpeta antigua. Guarda su
    # estado con cada cambio, así que cerrarla no pierde nada del día.
    if not desarrollo.prueba() and not winapi.cerrar_version_antigua(
        migracion.MUTEX_ANTIGUO, migracion.GUION_ANTIGUO
    ):
        winapi.mensaje_error(NOMBRE_APP, tx("arranque.version_antigua"))
        sys.exit(1)
    migracion.migrar()
    inicio_windows.reparar()

    winapi.activar_dpi_por_monitor()    # antes de crear cualquier ventana

    from .barra import BarraJ
    BarraJ(con_windows, llamada, desarrollo.reloj()).ejecutar()


if __name__ == "__main__":
    main()
