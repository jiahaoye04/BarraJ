"""Los avisos de los recordatorios: ventanas con botones que no se van solas ni roban el foco."""

import time
import tkinter as tk
from typing import TYPE_CHECKING

from PIL import ImageTk

from . import winapi
from .color import mezclar
from .monitores import Monitor, alto_px, redondear
from .recordatorios import (
    AgendaGuardada, Cita, NoEntendido, apilar, fundir, leer_rapido, texto_apuntado, texto_aviso, texto_perdidas,
)
from .texto_color import pintar_texto, tiene_emojis
from .textos import tx
from .ventanas import VentanaFlotante, medir_texto, rect_redondeado

if TYPE_CHECKING:
    from .barra import BarraJ

INTERVALO_MS = 1000
CLIC_VALIDO_S = 0.5                 # recién puesta o movida, un clic iba para otra cosa

# Medidas a 96 ppp: cada ventana las multiplica por la escala de su monitor
ANCHO_TEXTO = 300
ANCHO_MIN = 220
LETRA = 13                          # lo mismo que los 10 puntos de las burbujas
RADIO = 12
MARGEN = 14
HUECO = 8                           # entre ventanas, y entre la barra y la primera
BOTON_ALTO = 28


class VentanaRecordatorio(VentanaFlotante):
    """Con el aspecto de las burbujas y dos botones: Vale y En 5 min."""

    def __init__(self, root: tk.Tk, cita: Cita, escala: float, al_aceptar, al_posponer, al_callar) -> None:
        super().__init__(root)
        self.cita = cita
        self.escala = escala
        self.acciones = {"vale": al_aceptar, "posponer": al_posponer}
        self.al_callar = al_callar
        self.tamano = (0, 0)
        self._pintado: tuple | None = None
        self._geometria = ""
        self._clicable_desde = 0.0
        self._cerrada = False

    def _px(self, valor: float) -> int:
        return redondear(valor * self.escala)

    def pintar(self, texto: str, t: dict) -> None:
        """La vuelve a dibujar si ha cambiado el texto, el tema o la escala."""
        colores = tuple(t[k] for k in ("burbuja_fondo", "burbuja_texto", "burbuja_borde"))
        if self._pintado == (texto, colores, self.escala):
            return
        self._pintado = (texto, colores, self.escala)
        fondo, letra, borde = colores
        px, lienzo = self._px, self.lienzo
        lienzo.delete("all")
        fuente = ("Segoe UI", -px(LETRA))
        # Con emojis, el texto es una imagen: Tk los pinta en blanco y negro.
        imagen = pintar_texto(texto, px(ANCHO_TEXTO), px(LETRA), letra, fondo) if tiene_emojis(texto) else None
        tw, th = imagen.size if imagen else medir_texto(lienzo, texto, fuente, px(ANCHO_TEXTO))
        ancho = max(px(ANCHO_MIN), tw + 2 * px(MARGEN))
        alto = th + px(BOTON_ALTO) + px(MARGEN) * 2 + px(8)
        rect_redondeado(lienzo, 0, 0, ancho - 1, alto - 1, px(RADIO), fill=fondo, outline=borde)
        if imagen:
            self._foto = ImageTk.PhotoImage(imagen)
            lienzo.create_image(px(MARGEN), px(MARGEN), image=self._foto, anchor="nw")
        else:
            lienzo.create_text(
                px(MARGEN), px(MARGEN), text=texto, font=fuente, fill=letra, width=px(ANCHO_TEXTO), anchor="nw",
            )
        # El texto y el fondo de la burbuja siempre contrastan: el botón principal los cambia
        y = alto - px(MARGEN) - px(BOTON_ALTO)
        medio = ancho // 2
        self._boton("vale", px(MARGEN), y, medio - px(4), letra, fondo, letra, mezclar(letra, fondo, .15))
        self._boton("posponer", medio + px(4), y, ancho - px(MARGEN), fondo, letra,
                    mezclar(fondo, letra, .35), mezclar(fondo, letra, .12))
        self.tamano = (ancho, alto)
        lienzo.configure(width=ancho, height=alto)

    def _boton(self, nombre: str, x1, y, x2, fondo: str, letra: str, borde: str, encima: str) -> None:
        px, lienzo = self._px, self.lienzo
        caja = rect_redondeado(
            lienzo, x1, y, x2, y + px(BOTON_ALTO), px(6), fill=fondo, outline=borde, tags=nombre)
        lienzo.create_text(
            (x1 + x2) // 2, y + px(BOTON_ALTO) // 2, text=tx(f"recordatorio.{nombre}"),
            font=("Segoe UI", -px(12)), fill=letra, tags=nombre,
        )
        lienzo.tag_bind(nombre, "<Enter>", lambda _e: lienzo.itemconfigure(caja, fill=encima))
        lienzo.tag_bind(nombre, "<Leave>", lambda _e: lienzo.itemconfigure(caja, fill=fondo))

        def soltar(e) -> None:              # como cualquier botón: fuera de él, no cuenta
            if x1 <= e.x <= x2 and y <= e.y <= y + px(BOTON_ALTO):
                self.pulsar(nombre)

        lienzo.tag_bind(nombre, "<ButtonRelease-1>", soltar)

    def pulsar(self, nombre: str) -> None:
        if not self._cerrada and time.monotonic() >= self._clicable_desde:
            self.acciones[nombre](self)

    def poner_en(self, x: int, y: int) -> None:
        geometria = f"{self.tamano[0]}x{self.tamano[1]}+{x}+{y}"
        if geometria == self._geometria:
            return
        primera, self._geometria = not self._geometria, geometria
        self._clicable_desde = time.monotonic() + CLIC_VALIDO_S
        if primera:
            self.mostrar(geometria, alpha=0.0, clicable=True)
            self.fundido(0.0, 1.0, 160)
        else:
            self.ventana.geometry(geometria)

    def subir(self) -> None:
        winapi.forzar_topmost(self.hwnd)

    def callar(self) -> None:
        self.al_callar(self)

    def cerrar(self) -> None:
        self._cerrada = True
        self.destruir()


class Avisador:
    """
    Mira la agenda cada segundo y pone sus ventanas sobre la barra. No depende de la
    jornada: funciona también en espera y con los ajustes abiertos. En silencio no salen: se
    apuntan para verlos en el panel.
    """

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        self.agenda = AgendaGuardada()
        self.ventanas: dict[str, VentanaRecordatorio] = {}      # por recordatorio, la primera abajo
        self._sitio: tuple[str, float] | None = None            # monitor y centro: no siguen al ratón
        self.rect: tuple[int, int, int, int] | None = None      # lo que ocupan todas
        self._por_guardar = False
        app.root.after(0, self._bucle)

    def _bucle(self) -> None:
        try:
            # Con la sesión bloqueada no hay nadie: al volver sale el último que tocaba.
            if not winapi.sesion_bloqueada():
                self._mirar(self.app.ahora())
        finally:
            self.app.root.after(INTERVALO_MS, self._bucle)

    def _mirar(self, ahora) -> None:
        antes = self.agenda.estado_a_json()["citas"]
        primera = self.agenda.estado["mirado"] is None and bool(self.agenda.datos["recordatorios"])
        # Lo que se calla queda apuntado en su fichero antes de guardar aquí que está avisado
        ventanas, perdidas = self.agenda.avanzar(ahora)
        for cita in ventanas:
            self._abrir(cita)
        for cita in perdidas:
            self._cerrar(cita.id)           # había una de otro día sin atender
        if perdidas:
            self.app.burbujas.encolar(
                texto_perdidas(perdidas, ahora), al_callar=lambda: self.app.apuntar_citas(perdidas))
        if self.agenda.recargar(ahora):
            self._quitar_las_que_no_estan()
        if self.agenda.limpiar(ahora, self.ventanas):
            self.app.comprobar_guardado(self.agenda.guardar_datos())
        if primera or self.agenda.estado_a_json()["citas"] != antes:
            self._por_guardar = True
        # Lo callado no se da por avisado hasta que está escrito que queda por ver
        if self._por_guardar and not self.app.silencio.sin_guardar:
            self._por_guardar = False
            self.app.comprobar_guardado(self.agenda.guardar_estado())
        self._actualizar(ahora)

    def cambiar(self, datos: dict, base: dict) -> None:
        """
        Los que vienen de los ajustes, que se abrieron con `base`. Lo que venciera justo
        ahora sale antes, y lo que haya cambiado mientras en el fichero no se pierde.
        """
        if datos == base:
            return
        ahora = self.app.ahora()
        self._mirar(ahora)
        self.app.comprobar_guardado(self.agenda.cambiar(fundir(base, datos, self.agenda.datos), ahora))
        self._quitar_las_que_no_estan()
        self._actualizar(ahora)

    def anadir(self, texto: str) -> str:
        """
        El recordatorio rápido del panel. Devuelve lo que se ha apuntado, para enseñarlo; si no
        vale o no se puede guardar, NoEntendido.
        """
        ahora = self.app.ahora()
        nuevo = leer_rapido(texto, ahora)
        self._mirar(ahora)                  # lo que venciera justo ahora sale antes
        if not self.agenda.anadir(nuevo):
            raise NoEntendido(tx("rapido.sin_guardar"))
        self.app.comprobar_guardado(self.agenda.guardar_estado(ahora))
        return texto_apuntado(nuevo, ahora)

    # ------------------------------------------------------------- ventanas
    def _abrir(self, cita: Cita) -> None:
        """Si ya había una del mismo recordatorio, la sustituye en su sitio."""
        vieja = self.ventanas.get(cita.id)
        if vieja:
            vieja.cita = cita
            return
        ventana = self.app.puerta.ensenar(lambda: VentanaRecordatorio(
            self.app.root, cita, 1.0, self._aceptar, self._posponer, self._callar))
        if ventana:
            self.ventanas[cita.id] = ventana
        else:
            self.app.apuntar_citas([cita])

    def _cerrar(self, ident: str) -> None:
        ventana = self.ventanas.pop(ident, None)
        if ventana:
            ventana.cerrar()

    def _callar(self, ventana: VentanaRecordatorio) -> None:
        self.app.apuntar_citas([ventana.cita])
        self._cerrar(ventana.cita.id)
        self._actualizar(self.app.ahora())

    def _aceptar(self, ventana: VentanaRecordatorio) -> None:
        self._cerrar(ventana.cita.id)
        self.app.dar_por_vistos([ventana.cita.clave])       # por si antes venció en silencio
        self._actualizar(self.app.ahora())

    def _posponer(self, ventana: VentanaRecordatorio) -> None:
        self.agenda.posponer(ventana.cita, self.app.ahora())
        self.app.comprobar_guardado(self.agenda.guardar_estado())
        self._aceptar(ventana)

    def _quitar_las_que_no_estan(self) -> None:
        for ident, ventana in list(self.ventanas.items()):
            if self.agenda.vigente(ventana.cita):
                ventana.cita = ventana.cita._replace(nombre=self.agenda.nombre(ventana.cita))
            else:
                self._cerrar(ident)

    def _monitor(self) -> Monitor:
        """El de la primera ventana, mientras siga conectado."""
        if self._sitio:
            m = next((m for m in self.app.monitores if m.nombre == self._sitio[0]), None)
            if m:
                return m
        monitor = self.app.monitor_punta()
        izq, _, der, _ = monitor.trabajo
        self._sitio = (monitor.nombre, (izq + der) / 2 if self.app.en_espera else self.app.punta_en_pantalla()[0])
        return monitor

    def _actualizar(self, ahora) -> None:
        if not self.ventanas:
            self._sitio = self.rect = None
            return
        monitor, tokens = self._monitor(), self.app.tokens_burbuja()
        abiertas = list(self.ventanas.values())
        for v in abiertas:
            v.escala = monitor.escala
            v.pintar(texto_aviso(v.cita, ahora), tokens)
        hueco = redondear(HUECO * monitor.escala)
        base = monitor.trabajo[3] - alto_px(self.app.altura, monitor) - hueco
        posiciones = apilar([v.tamano for v in abiertas], self._sitio[1], base, monitor.trabajo, hueco)
        for v, (x, y) in zip(abiertas, posiciones):
            v.poner_en(x, y)
            v.subir()
        cajas = [(x, y, x + v.tamano[0], y + v.tamano[1]) for v, (x, y) in zip(abiertas, posiciones)]
        self.rect = (
            min(c[0] for c in cajas), min(c[1] for c in cajas), max(c[2] for c in cajas), max(c[3] for c in cajas))

    def quedan(self) -> bool:
        """¿Hay algo abierto o que falte por avisar hoy?"""
        return bool(self.ventanas) or self.agenda.quedan(self.app.ahora())
