"""
Variables de entorno para probar BarraJ sin tocar la que esté abierta. Sin Tk ni Windows.

- BARRAJ_PRUEBA: un nombre cualquiera. La instancia de prueba usa otro mutex, no
  cierra versiones antiguas y no escribe en el registro.
- BARRAJ_AHORA: con la anterior, la hora a la que arranca («2026-03-11T12:00»). A
  partir de ahí, el reloj corre.

Los datos van aparte: con otro APPDATA en el entorno (ver rutas.base_datos).
"""

import os
from datetime import datetime


def prueba() -> str:
    return os.environ.get("BARRAJ_PRUEBA", "")


def nombre(base: str) -> str:
    """El nombre de un objeto de Windows, distinto en las instancias de prueba."""
    return f"{base}_{prueba()}" if prueba() else base


def reloj():
    """La función que dice qué hora es: la de verdad, salvo en una prueba que pida otra."""
    pedida = os.environ.get("BARRAJ_AHORA")
    if not (prueba() and pedida):
        return datetime.now
    diferencia = datetime.fromisoformat(pedida) - datetime.now()
    return lambda: datetime.now() + diferencia
