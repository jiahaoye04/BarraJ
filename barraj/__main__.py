"""Arranque: `python -m barraj`, o los lanzadores."""

import sys


def main() -> None:
    from . import winapi

    if not winapi.es_unica_instancia():
        sys.exit(0)
    winapi.activar_dpi_por_monitor()    # antes de crear cualquier ventana

    from .barra import BarraJ
    BarraJ().ejecutar()


if __name__ == "__main__":
    main()
