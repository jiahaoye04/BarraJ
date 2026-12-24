"""
Icono de la bandeja (pystray). El clic derecho abre el panel de BarraJ; el menú de Windows
queda de reserva, para no quedarse nunca sin forma de cerrar la aplicación.
"""

import ctypes
import os
import queue
import threading
import traceback
from typing import TYPE_CHECKING

import pystray
from PIL import Image

from . import icono, winapi
from .horario import duraciones_para_hoy
from .textos import tx
from .tiempo import formatear_hhmm
from .version import NOMBRE_APP, VERSION

if TYPE_CHECKING:
    from .barra import BarraJ

WM_RBUTTONDOWN = 0x0204
WM_RBUTTONUP = 0x0205
ESPERA_PANEL_S = 1.5                # si en este tiempo no ha salido, sale el menú de Windows
ESPERA_CIERRE_S = 5                 # y si Terminar no se atiende, se cierra a la fuerza


class Bandeja:
    """
    pystray vive en su propio hilo: ninguna acción toca Tk directamente. Tampoco lo espera:
    `root.after` desde otro hilo se queda parado si Tk lo está, así que lo llama un mensajero.
    """

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        self._recados: queue.SimpleQueue = queue.SimpleQueue()
        self.icono = pystray.Icon("BarraJ", self._imagen(), self._titulo(), self._menu())
        self._al_notificar_original = None
        self._nativo = False                # el próximo clic derecho es para el menú de Windows
        self._interceptar()
        threading.Thread(target=self._mensajero, daemon=True).start()
        threading.Thread(target=self.icono.run, daemon=True).start()

    # ----------------------------------------------------------------- hacia Tk
    def _mensajero(self) -> None:
        while True:
            funcion = self._recados.get()
            try:
                self.app.root.after(0, funcion)
            except Exception:               # Tk se está cerrando
                traceback.print_exc()

    def _accion(self, funcion):
        return lambda *_args: self._recados.put(funcion)

    def _terminar(self, *_args) -> None:
        """Aunque la barra se haya quedado colgada. Lo del día se guarda con cada cambio."""
        forzar = threading.Timer(ESPERA_CIERRE_S, os._exit, (1,))
        forzar.daemon = True
        forzar.start()
        self._recados.put(self.app.terminar)

    # ------------------------------------------------------------- clic derecho
    def _interceptar(self) -> None:
        """
        pystray 0.19.5 no deja elegir qué hace el clic derecho: abre su menú desde
        `_on_notify`, que apunta en una tabla al crear el icono. Aquí se cambia esa entrada.
        Es interno: si en otra versión no está, el menú sigue siendo el de Windows.
        """
        try:
            from pystray._util import win32
            tabla, aviso = self.icono._message_handlers, win32.WM_NOTIFY
            self._al_notificar_original = tabla[aviso]
            self._mandar = lambda: win32.PostMessage(self.icono._hwnd, aviso, 0, WM_RBUTTONUP)
        except (ImportError, AttributeError, KeyError):
            return
        tabla[aviso] = self._al_notificar

    def _al_notificar(self, wparam, lparam):
        """En el hilo de pystray. El clic izquierdo pasa tal cual, sin esperas."""
        if self.app.panel is None:
            return self._al_notificar_original(wparam, lparam)
        if lparam == WM_RBUTTONDOWN:
            self._recados.put(self.app.panel.clic_abajo)
            return 0
        if lparam == WM_RBUTTONUP:
            if not self._nativo and not self.app.panel.fallido:
                self._pedir_panel()
                return 0
            self._nativo = False
        return self._al_notificar_original(wparam, lparam)

    def _pedir_panel(self) -> None:
        """El panel o, si falla o Tk no contesta a tiempo, el menú: uno de los dos y solo uno."""
        turno = threading.Lock()

        def abrir() -> None:
            if turno.acquire(blocking=False):
                vencer.cancel()
                if not self.app.panel.alternar():
                    self._sacar_menu()

        def rendirse() -> None:
            if turno.acquire(blocking=False):
                self._sacar_menu()

        vencer = threading.Timer(ESPERA_PANEL_S, rendirse)
        vencer.daemon = True
        vencer.start()
        self._recados.put(abrir)

    def _sacar_menu(self) -> None:
        """Repite el clic en el hilo de pystray, que es el único que puede enseñar su menú."""
        self._nativo = True
        self._mandar()

    def rect_icono(self) -> tuple[int, int, int, int] | None:
        """
        Dónde está el icono o, si está escondido, la flecha que lo esconde. pystray 0.19.5 quiere
        numerarlo con `id(self)`, pero se equivoca de campo y se queda en 0: se prueban los dos.
        """
        try:
            hwnd = self.icono._hwnd
        except AttributeError:
            return None
        return winapi.rect_icono(hwnd, 0) or winapi.rect_icono(hwnd, ctypes.c_uint32(id(self.icono)).value)

    # --------------------------------------------------------------------- menú
    def _menu(self) -> pystray.Menu:
        """El de reserva: lo mismo que el panel, con lo que da un menú de Windows."""
        app = self.app
        return pystray.Menu(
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
                tx("bandeja.silenciar"), self._accion(app.alternar_silencio),
                checked=lambda _item: app.silenciado,
            ),
            pystray.MenuItem(
                tx("bandeja.deshacer_descanso"), self._accion(app.deshacer_descanso_auto),
                enabled=lambda _item: app.jornada.descanso_auto is not None,
            ),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tx("bandeja.terminar"), self._terminar),
        )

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

    # -------------------------------------------------------------------- icono
    def _titulo(self) -> str:
        """Lo que dice Windows al pasar el ratón por el icono."""
        partes = [f"{NOMBRE_APP} {VERSION}"]
        if self.app.silenciado:
            partes.append(tx("bandeja.en_silencio"))
        if self.app.silencio.pendientes:
            partes.append(tx("bandeja.por_ver", n=len(self.app.silencio.pendientes)))
        return " · ".join(partes)

    def _imagen(self) -> Image.Image | icono.Ico:
        app = self.app
        if app.en_espera:                   # sin jornada no hay modo que enseñar
            return icono.logo(app.silenciado)
        if app.en_horas_extra():
            return icono.circulo([app.cfg["color_extra"]], app.silenciado)
        estilo = app.estilo_actual(app.modo)
        colores = estilo["colores"] if estilo["tipo"] != "plano" else estilo["colores"][:1]
        return icono.circulo(colores, app.silenciado)

    def actualizar_icono(self) -> None:
        try:
            self.icono.icon = self._imagen()
            self.icono.title = self._titulo()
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
