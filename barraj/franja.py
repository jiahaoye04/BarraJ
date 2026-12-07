"""La ventana de la barra en un monitor. En cadena hay una por monitor."""

import tkinter as tk

from PIL import Image, ImageTk

from .monitores import Monitor, alto_px
from .ventanas import fundir
from .winapi import aplicar_estilos, forzar_topmost, hwnd_de, rect_ventana

FUNDIDO_MS = 160


class Franja:
    def __init__(self, root: tk.Tk, monitor: Monitor, altura: int, fondo: str) -> None:
        self.root = root
        self.monitor = monitor
        self.altura = altura                # la configurada, a 96 ppp
        self.visible = 0.0                  # cuánta asoma, en la misma medida
        self._foto = None
        self._fundido = 0                   # para dejar sin efecto un fundido anterior
        self.ventana = tk.Toplevel(root)
        self.ventana.withdraw()
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.lienzo = tk.Canvas(self.ventana, bg=fondo, highlightthickness=0, bd=0)
        self.lienzo.pack(fill="both", expand=True)
        self._item = self.lienzo.create_image(0, 0, anchor="nw")
        self.ventana.update_idletasks()
        self.hwnd = hwnd_de(self.ventana)
        aplicar_estilos(self.hwnd, click_through=True)

    # Todo en píxeles físicos del monitor
    @property
    def x(self) -> int:
        return self.monitor.trabajo[0]

    @property
    def base_y(self) -> int:
        return self.monitor.trabajo[3]

    @property
    def ancho(self) -> int:
        return self.monitor.ancho

    @property
    def alto(self) -> int:
        return alto_px(self.altura, self.monitor)

    def contiene(self, x: int, y: int, minimo: int) -> bool:
        """¿Está el cursor sobre la franja (o donde saldría, si está oculta)?"""
        return (
            self.x <= x < self.x + self.ancho
            and self.base_y - max(self.alto, minimo) - 1 <= y < self.base_y + 1
        )

    def rect(self) -> tuple[int, int, int, int]:
        """Dónde está la franja entera: lo que dice Windows o, si está oculta, lo pedido."""
        real = rect_ventana(self.hwnd) if self.visible > 0 else None
        izq, der, abajo = (real[0], real[2], real[3]) if real else (
            self.x, self.x + self.ancho, self.base_y)
        return izq, abajo - self.alto, der, abajo

    def mostrar(self, visible: float) -> None:
        """Ajusta cuánta barra asoma por el borde inferior (0 = oculta)."""
        self.visible = visible
        try:
            if visible <= 0:
                self.ventana.withdraw()
                return
            alto = max(1, alto_px(visible, self.monitor))
            # La geometría, antes: si no, la primera vez sale en la esquina superior.
            self.ventana.geometry(f"{self.ancho}x{alto}+{self.x}+{self.base_y - alto}")
            self.ventana.deiconify()
        except tk.TclError:
            return
        forzar_topmost(self.hwnd)

    def colocar(self, monitor: Monitor, altura: int) -> None:
        self.monitor, self.altura = monitor, altura
        self.mostrar(min(self.visible, altura))

    def pintar(self, imagen: Image.Image) -> None:
        self._foto = ImageTk.PhotoImage(imagen)
        self.lienzo.itemconfigure(self._item, image=self._foto)

    def mudar(self, hacer_cambio) -> None:
        """Se apaga, llama a `hacer_cambio` (que la coloca en otro sitio) y se enciende."""
        self._fundido += 1
        turno = self._fundido

        def vigente() -> bool:
            return turno == self._fundido

        def encender() -> None:
            hacer_cambio()
            aplicar_estilos(self.hwnd, click_through=True)
            fundir(self.ventana, 0.0, 1.0, FUNDIDO_MS, vigente=vigente)

        if self.visible <= 0:
            self.ventana.attributes("-alpha", 1.0)      # por si había un fundido a medias
            hacer_cambio()
        else:
            fundir(self.ventana, 1.0, 0.0, FUNDIDO_MS, encender, vigente)

    def asegurar_encima(self) -> None:
        self.ventana.attributes("-topmost", True)
        if self.visible > 0:
            aplicar_estilos(self.hwnd, click_through=True)
            forzar_topmost(self.hwnd)

    def destruir(self) -> None:
        try:
            self.ventana.destroy()
        except tk.TclError:
            pass
