"""Burbujas de aviso, junto al cursor o sobre la punta de la barra, y su cola."""

import math
import threading
import time
import tkinter as tk
from typing import TYPE_CHECKING, Callable, NamedTuple

from PIL import Image, ImageTk

from .animacion import duracion_aviso, escala_pop
from .recordatorios import esquivar
from .texto_color import pintar_texto, tiene_emojis
from .ventanas import VentanaFlotante, medir_texto, puntos_redondeados
from .winapi import area_monitor, dpi_ventana, forzar_topmost, posicion_cursor
from .zigzag import ZIGZAG_MUESTREO_S, DetectorZigzag

if TYPE_CHECKING:
    from .barra import BarraJ

# Burbujas de aviso
BURBUJA_ANCHO_TEXTO = 300
BURBUJA_RADIO = 12
BURBUJA_PADX, BURBUJA_PADY = 12, 8
BURBUJA_COLA = 12
BURBUJA_MARGEN_X = 110              # holgura lateral para que la colita se incline
BURBUJA_MARGEN_Y = BURBUJA_COLA + 10
BURBUJA_ZONA_MUERTA = 40            # px que puede alejarse el objetivo sin mover el cuerpo
BURBUJA_INERCIA = 0.18              # fracción de la distancia que recorre por fotograma
BURBUJA_INERCIA_V = 0.6             # en vertical sigue casi al instante
BURBUJA_SOBRE_CURSOR = 6            # la punta queda 6 px por encima del puntero…
BURBUJA_BAJO_CURSOR = 24            # …o 24 px por debajo (bajo la flecha) si no cabe arriba
INTERVALO_BURBUJA_MS = 16           # ~60 fps mientras hay burbuja
POP_MS = 160                        # entrada con rebote: 80 % -> 105 % -> 100 %
INTERVALO_BURBUJAS_MS = 300


class LectorZigzag(threading.Thread):
    """
    Lee el cursor a ~250 Hz en un hilo aparte mientras la burbuja está abierta.
    El bucle de Tk va a ~60 fps (y en Windows a veces menos): a ese ritmo, en
    un zigzag rápido se perdían los extremos y los tramos parecían más cortos.
    Cuando detecta la sacudida, solo marca `detectado`; la burbuja lo mira en
    su siguiente fotograma, porque Tk no se puede tocar desde otro hilo.
    """

    def __init__(self, escala: float) -> None:
        super().__init__(daemon=True)
        self.detector = DetectorZigzag(escala)
        self.detectado = threading.Event()
        self.parar = threading.Event()

    def run(self) -> None:
        while not self.parar.is_set() and not self.detectado.is_set():
            try:
                x, y = posicion_cursor()
            except OSError:
                return
            if self.detector.alimentar(x, y, time.monotonic()):
                self.detectado.set()
                return
            time.sleep(ZIGZAG_MUESTREO_S)


class Burbuja(VentanaFlotante):
    """
    Burbuja tipo chat que no captura clics: todo pasa a la ventana de debajo.
    El cuerpo persigue a su objetivo con inercia y una zona muerta, así que
    una sacudida rápida apenas lo mueve; la colita, en cambio, apunta al
    objetivo en tiempo real. Se cierra sola o sacudiendo el ratón.

      modo "cursor": el objetivo es el puntero; encima o, si no cabe, debajo.
      modo "barra":  el objetivo es la punta de la barra; siempre encima.
    """

    def __init__(
        self, root: tk.Tk, texto: str, t: dict, modo: str,
        objetivo, limites, segundos: float, al_cerrar, pop: bool = True, obstaculo=lambda: None,
    ) -> None:
        super().__init__(root)
        self.texto = texto
        self.modo = modo
        self.objetivo = objetivo            # () -> (x, y) en pantalla
        self.limites = limites              # (x, y) -> (izq, arriba, der, abajo)
        self.obstaculo = obstaculo          # () -> rectángulo que no debe tapar, o None
        self.al_cerrar = al_cerrar
        self.pop = pop
        self._cerrando = False
        self._terminada = False
        self._tam_fuente: int | None = None
        self.zigzag: LectorZigzag | None = None
        self.punta_pantalla = (0, 0)
        self.geom: str | None = None

        # Con emojis, el texto es una imagen: Tk los pinta en blanco y negro.
        self._imagen = None
        if tiene_emojis(texto):
            px = int(10 * root.winfo_fpixels("1i") / 72 + 0.5)
            self._imagen = pintar_texto(
                texto, BURBUJA_ANCHO_TEXTO, px, t["burbuja_texto"], t["burbuja_fondo"]
            )
        if self._imagen:
            tw, th = self._imagen.size
        else:
            tw, th = medir_texto(self.lienzo, texto, ("Segoe UI", 10), BURBUJA_ANCHO_TEXTO)
        self.w = tw + 2 * BURBUJA_PADX
        self.h = th + 2 * BURBUJA_PADY
        self.W = self.w + 2 * BURBUJA_MARGEN_X
        self.H = self.h + 2 * BURBUJA_MARGEN_Y
        self.lienzo.configure(width=self.W, height=self.H)

        # Orden de dibujo: cuerpo, colita, "tapa" que borra el borde en la
        # unión y, encima de todo, el texto.
        self.item_cuerpo = self.lienzo.create_polygon(
            0, 0, 0, 0, 0, 0, smooth=True, fill=t["burbuja_fondo"], outline=t["burbuja_borde"]
        )
        self.item_cola = self.lienzo.create_polygon(
            0, 0, 0, 0, 0, 0, fill=t["burbuja_fondo"], outline=t["burbuja_borde"]
        )
        self.item_tapa = self.lienzo.create_line(0, 0, 0, 0, fill=t["burbuja_fondo"], width=2)
        if self._imagen:
            self.item_texto = self.lienzo.create_image(0, 0, anchor="center")
        else:
            self.item_texto = self.lienzo.create_text(
                0, 0, text=texto, font=("Segoe UI", 10), width=BURBUJA_ANCHO_TEXTO,
                fill=t["burbuja_texto"], anchor="center", justify="left",
            )

        self.t0 = time.monotonic()
        tx, ty = self.objetivo()
        self.cx = float(tx)                 # centro del cuerpo en pantalla
        self.cy: float | None = None        # borde superior del cuerpo en pantalla
        self._actualizar(tx, ty, primera=True)
        self.mostrar(self.geom, alpha=0.0)  # click-through: no se puede pulsar
        self.zigzag = LectorZigzag(dpi_ventana(self.hwnd) / 96)
        self.zigzag.start()
        self._ultimo_topmost = time.monotonic()
        self.fundido(0.0, 1.0, 120)
        self._bucle()
        root.after(int(segundos * 1000), self.cerrar)

    # ------------------------------------------------------------ geometría
    def _actualizar(self, tx: int, ty: int, primera: bool = False) -> None:
        izq, arriba, der, abajo = self.limites(tx, ty)
        w, h = self.w, self.h

        if self.modo == "cursor":
            encima = ty - BURBUJA_SOBRE_CURSOR - BURBUJA_COLA - h >= arriba
            punta_y = ty - BURBUJA_SOBRE_CURSOR if encima else ty + BURBUJA_BAJO_CURSOR
        else:
            encima = True
            punta_y = ty

        # Horizontal: zona muerta + inercia (el zigzag casi no mueve el cuerpo).
        if primera:
            self.cx = float(tx)
        else:
            exceso = tx - self.cx
            if abs(exceso) > BURBUJA_ZONA_MUERTA:
                destino = tx - math.copysign(BURBUJA_ZONA_MUERTA, exceso)
                self.cx += (destino - self.cx) * BURBUJA_INERCIA
        self.cx = max(izq + w / 2 + 2, min(der - w / 2 - 2, self.cx))

        # Vertical: casi al instante.
        arriba_cuerpo = punta_y - BURBUJA_COLA - h if encima else punta_y + BURBUJA_COLA
        arriba_cuerpo = max(arriba + 1, min(abajo - h - 1, arriba_cuerpo))
        x, y = esquivar(
            (self.cx - w / 2, arriba_cuerpo, w, h), self.obstaculo(), (izq, arriba, der, abajo), BURBUJA_MARGEN_Y)
        if (x, y) != (self.cx - w / 2, arriba_cuerpo):
            self.cx, arriba_cuerpo = x + w / 2, y
            encima = arriba_cuerpo + h <= punta_y
        if primera or self.cy is None:
            self.cy = float(arriba_cuerpo)
        else:
            self.cy += (arriba_cuerpo - self.cy) * BURBUJA_INERCIA_V

        win_x = int(round(self.cx - w / 2 - BURBUJA_MARGEN_X))
        win_y = int(round(self.cy - BURBUJA_MARGEN_Y))
        geom = f"{self.W}x{self.H}+{win_x}+{win_y}"
        if geom != self.geom:
            self.geom = geom
            if not primera:
                self.ventana.geometry(geom)

        # Cuerpo (con el "pop" de entrada) y texto.
        s = escala_pop((time.monotonic() - self.t0) * 1000 / POP_MS) if self.pop else 1.0
        bx = BURBUJA_MARGEN_X + w / 2
        by = BURBUJA_MARGEN_Y + h / 2
        x1, y1, x2, y2 = bx - w * s / 2, by - h * s / 2, bx + w * s / 2, by + h * s / 2
        r = BURBUJA_RADIO * s
        self.lienzo.coords(self.item_cuerpo, *puntos_redondeados(x1, y1, x2, y2, r))
        tam = max(6, int(round(10 * s)))
        if tam != self._tam_fuente:
            self._tam_fuente = tam
            if self._imagen:
                medida = [max(1, int(v * tam / 10)) for v in self._imagen.size]
                self._foto = ImageTk.PhotoImage(self._imagen.resize(medida, Image.Resampling.LANCZOS))
                self.lienzo.itemconfigure(self.item_texto, image=self._foto)
            else:
                self.lienzo.itemconfigure(self.item_texto, font=("Segoe UI", tam))
        self.lienzo.coords(self.item_texto, bx, by)

        # Colita: la punta, en el objetivo real; la base, en el borde del cuerpo.
        px = max(2, min(self.W - 2, tx - win_x))
        py = max(1, min(self.H - 1, punta_y - win_y))
        base = max(x1 + r + 6, min(x2 - r - 6, px))
        borde_y = y2 - 1 if encima else y1 + 1
        self.lienzo.coords(self.item_cola, base - 7, borde_y, base + 7, borde_y, px, py)
        self.lienzo.coords(self.item_tapa, base - 6, borde_y, base + 6, borde_y)
        self.punta_pantalla = (win_x + px, win_y + py)

    def _bucle(self) -> None:
        if self._terminada or not self.existe():
            return
        try:
            tx, ty = self.objetivo()
            self._actualizar(tx, ty)
            ahora = time.monotonic()
            if not self._cerrando and self.zigzag and self.zigzag.detectado.is_set():
                self.cerrar(rapido=True)
                return
            if ahora - self._ultimo_topmost > 0.5:
                self._ultimo_topmost = ahora
                forzar_topmost(self.hwnd)
        except tk.TclError:
            return
        self.root.after(INTERVALO_BURBUJA_MS, self._bucle)

    # --------------------------------------------------------------- cierre
    def cerrar(self, rapido: bool = False) -> None:
        """Se apaga con fundido al acabar su tiempo; con el zigzag, al instante."""
        if self._cerrando:
            return
        self._cerrando = True
        if self.zigzag:
            self.zigzag.parar.set()
        if self.existe() and not rapido:
            self.fundido(1.0, 0.0, 350, self._terminar)
        else:
            self._terminar()

    def callar(self) -> None:
        self._cerrando = True               # aunque ya se estuviera apagando
        self._terminar()

    def _terminar(self) -> None:
        if self._terminada:
            return
        self._terminada = True
        if self.zigzag:
            self.zigzag.parar.set()
        self.destruir()
        self.al_cerrar()


class Aviso(NamedTuple):
    texto: str
    segundos: float | None = None           # None = según el texto
    respetar_no_molestar: bool = True
    a_proposito: bool = False               # se acaba de pedir: sale también en silencio
    al_callar: Callable[[], None] | None = None     # si no llega a verse, dónde se apunta


class GestorBurbujas:
    """Cola de avisos: se muestran de uno en uno y respetan el 'no molestar' y el silencio."""

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        self.cola: list[Aviso] = []
        self.actual: Burbuja | None = None
        self._aviso: Aviso | None = None    # el de la burbuja que se ve
        self._bucle()

    def encolar(
        self, texto: str, segundos: float | None = None, urgente: bool = False,
        respetar_no_molestar: bool = True, a_proposito: bool = False, al_callar=None,
    ) -> None:
        if not texto.strip():
            return
        aviso = Aviso(texto, segundos, respetar_no_molestar, a_proposito, al_callar)
        if self.app.silenciado and not a_proposito:
            self._callado(aviso)
        elif urgente:
            self.cola.insert(0, aviso)
        else:
            self.cola.append(aviso)

    @staticmethod
    def _callado(aviso: Aviso) -> None:
        if aviso.al_callar:
            aviso.al_callar()

    def por_ver(self) -> bool:
        """¿Espera algo que no se puede perder, como los recordatorios de mientras no estabas?"""
        return any(aviso.al_callar for aviso in self.cola)

    def callar(self) -> None:
        """Los que esperaban ya no salen. El que se ve lo cierra la puerta."""
        callados, self.cola = self.cola, []
        if self.actual and self._aviso:
            callados.insert(0, self._aviso)
        for aviso in callados:
            self._callado(aviso)

    def _bucle(self) -> None:
        try:
            if self.actual is None and self.cola:
                aviso = self.cola[0]
                ocupado = (
                    aviso.respetar_no_molestar and self.app.cfg["no_molestar"] and self.app.pantalla_ocupada()
                )
                if not ocupado:
                    self.cola.pop(0)
                    self._aviso = aviso
                    self.actual = self.app.puerta.ensenar(
                        lambda: self._mostrar(aviso.texto, aviso.segundos), aviso.a_proposito)
                    if self.actual is None:
                        self._callado(aviso)
        finally:
            self.app.root.after(INTERVALO_BURBUJAS_MS, self._bucle)

    def _mostrar(self, texto: str, segundos: float | None) -> Burbuja:
        cfg = self.app.cfg
        if segundos is None:
            segundos = duracion_aviso(texto, cfg["aviso_segundos"])
        modo = cfg["aviso_posicion"]
        if modo == "cursor":
            objetivo, limites = posicion_cursor, area_monitor
        else:
            self.app.asomar(segundos + 1.0)
            objetivo, limites = self.app.punta_en_pantalla, self.app.limites_barra
        burbuja = Burbuja(
            self.app.root, texto, self.app.tokens_burbuja(), modo, objetivo, limites,
            segundos, self._al_cerrar, obstaculo=lambda: self.app.avisador.rect,
        )
        self.app.root.after(150, lambda: self.app.diagnostico_burbuja(burbuja))
        return burbuja

    def _al_cerrar(self) -> None:
        self.actual = None
