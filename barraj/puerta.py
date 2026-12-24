"""
La puerta por la que pasa todo lo que BarraJ enseña por su cuenta: burbujas, recordatorios y
celebraciones. En silencio está cerrada. Sin Tk ni Windows.

Una ventana flotante no se puede crear fuera de `ensenar`: así, lo próximo que se añada también
calla. El panel, la barra y su tooltip no lo son: solo salen si se buscan.
"""

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .barra import BarraJ


class Puerta:
    abierta = False                         # solo mientras `ensenar` crea la ventana

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        self._abiertas: list = []

    def ensenar(self, crear, a_proposito: bool = False):
        """
        La ventana que devuelve `crear()`, o None si está en silencio. `a_proposito` es lo que
        se acaba de pedir, como los botones de probar de Configurar.
        """
        if self.app.silenciado and not a_proposito:
            return None
        Puerta.abierta = True
        try:
            ventana = crear()
        finally:
            Puerta.abierta = False
        self._abiertas = [v for v in self._abiertas if v.existe()] + [ventana]
        return ventana

    def callar(self) -> None:
        """Cierra lo que haya a la vista. Cada ventana sabe qué hacer con lo suyo."""
        abiertas, self._abiertas = self._abiertas, []
        for ventana in abiertas:
            if ventana.existe():
                ventana.callar()
