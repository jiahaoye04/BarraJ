"""Icono de la bandeja y su menú (pystray)."""

import threading
from typing import TYPE_CHECKING

import pystray
from PIL import Image, ImageDraw

from . import rutas
from .horario import duraciones_para_hoy
from .textos import tx
from .tiempo import formatear_hhmm
from .version import NOMBRE_APP, VERSION

if TYPE_CHECKING:
    from .barra import BarraJ


class _Logo:
    """
    El .ico tal cual. pystray guarda la imagen como .ico para dársela a Windows, y
    Pillow reharía cada tamaño suavizándolo.
    """

    def save(self, fichero, format=None) -> None:
        with open(rutas.icono(), "rb") as f:
            fichero.write(f.read())


class Bandeja:
    """
    pystray vive en su propio hilo: ninguna acción del menú toca Tk
    directamente, todas pasan por `root.after`.
    """

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        menu = pystray.Menu(
            pystray.MenuItem(
                tx("bandeja.cambiar_modo"), self._accion(app.alternar_modo),
                default=lambda _item: not app.en_espera,
                enabled=lambda _item: not app.en_espera,
            ),
            pystray.MenuItem(
                tx("bandeja.configurar"), self._accion(app.pedir_configuracion),
                default=lambda _item: app.en_espera,
            ),
            pystray.MenuItem(
                tx("bandeja.gastos"), self._accion(lambda: app.pedir_configuracion(pagina="gastos")),
            ),
            pystray.MenuItem(
                tx("bandeja.recordatorios"), self._accion(lambda: app.pedir_configuracion(pagina="recordatorios")),
            ),
            pystray.MenuItem(
                tx("bandeja.hoy_trabajo"), pystray.Menu(self._duraciones),
                enabled=lambda _item: not app.en_espera,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(
                tx("bandeja.dado"), self._accion(app.tirar_dado),
                enabled=lambda _item: not app.en_espera,
            ),
            pystray.MenuItem(
                tx("bandeja.guardar_colores"), self._accion(app.guardar_favorito),
                enabled=lambda _item: app.jornada.azar is not None,
            ),
            pystray.MenuItem(
                tx("bandeja.probar_celebracion"),
                self._accion(lambda: app.lanzar_celebracion(app.cfg, lambda: None)),
            ),
            pystray.MenuItem(
                tx("bandeja.silenciar"), self._accion(app.alternar_silencio),
                checked=lambda _item: app.jornada.silenciado,
                enabled=lambda _item: not app.en_espera,
            ),
            pystray.MenuItem(
                tx("bandeja.deshacer_descanso"), self._accion(app.deshacer_descanso_auto),
                enabled=lambda _item: app.jornada.descanso_auto is not None,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tx("bandeja.terminar"), self._accion(app.terminar)),
        )
        self.icono = pystray.Icon("BarraJ", self._imagen(), f"{NOMBRE_APP} {VERSION}", menu)
        threading.Thread(target=self.icono.run, daemon=True).start()

    def _accion(self, funcion):
        def manejador(*_args) -> None:
            self.app.root.after(0, funcion)
        return manejador

    def _duraciones(self):
        """Submenú «Hoy trabajo…»: se rehace cada vez, porque depende del horario."""
        app = self.app
        actual = app.duracion_min
        for minutos in duraciones_para_hoy(app.cfg, actual):
            yield pystray.MenuItem(
                formatear_hhmm(minutos), self._accion(lambda m=minutos: app.cambiar_duracion(m)),
                checked=lambda _item, m=minutos: m == app.duracion_min, radio=True,
            )
        yield pystray.Menu.SEPARATOR
        yield pystray.MenuItem(
            tx("bandeja.otra_duracion"), self._accion(lambda: app.pedir_configuracion(pagina="general")),
        )

    def _imagen(self) -> Image.Image | _Logo:
        if self.app.en_espera:              # sin jornada no hay modo que enseñar
            return _Logo()
        cfg = self.app.cfg
        img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        d = ImageDraw.Draw(img)
        if self.app.en_horas_extra():
            d.ellipse((6, 6, 58, 58), fill=cfg["color_extra"])
            return img
        estilo = self.app.estilo_actual(self.app.modo)
        colores = estilo["colores"] if estilo["tipo"] != "plano" else estilo["colores"][:1]
        d.ellipse((6, 6, 58, 58), fill=colores[0])
        giro = 360 / len(colores)
        for i, color in enumerate(colores[1:], 1):
            d.pieslice((6, 6, 58, 58), 90 + i * giro, 90 + (i + 1) * giro, fill=color)
        return img

    def actualizar_icono(self) -> None:
        try:
            self.icono.icon = self._imagen()
        except Exception:
            pass

    def actualizar_menu(self) -> None:
        try:
            self.icono.update_menu()
        except Exception:
            pass

    def parar(self) -> None:
        try:
            self.icono.stop()
        except Exception:
            pass
