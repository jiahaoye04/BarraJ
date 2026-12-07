"""Dónde se guardan los datos del usuario. Sin Tk ni Windows."""

import os

NOMBRE_CARPETA = "BarraJ"

_carpeta: str | None = None


def base_datos() -> str:
    return os.environ.get("APPDATA") or os.path.expanduser("~")


def carpeta() -> str:
    return _carpeta or os.path.join(base_datos(), NOMBRE_CARPETA)


def usar_carpeta(ruta: str | None) -> None:
    """Cambia la carpeta de datos de este proceso (None = la de siempre)."""
    global _carpeta
    _carpeta = ruta


def estado() -> str:
    return os.path.join(carpeta(), "estado.json")


def preferencias() -> str:
    return os.path.join(carpeta(), "preferencias.json")


def gastos() -> str:
    return os.path.join(carpeta(), "gastos.json")


def gastos_estado() -> str:
    return os.path.join(carpeta(), "gastos_estado.json")


# Diagnóstico: crea un fichero vacío "diagnostico.on" en la carpeta de datos
# y la barra irá apuntando en "diagnostico.log" dónde coloca cada burbuja.
def diagnostico_on() -> str:
    return os.path.join(carpeta(), "diagnostico.on")


def diagnostico_log() -> str:
    return os.path.join(carpeta(), "diagnostico.log")
