"""Piezas comunes de las ventanas: fuentes, rectángulos redondeados y ventana flotante."""

import tkinter as tk

from .puerta import Puerta
from .winapi import aplicar_estilos, forzar_topmost, hwnd_de

COLOR_CLAVE = "#010203"             # color que Windows hará transparente

FUENTE = ("Segoe UI", 9)


def puntos_redondeados(x1, y1, x2, y2, r) -> list:
    """Puntos de control de un rectángulo redondeado (polígono con smooth=True)."""
    return [
        x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
        x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1,
    ]


def rect_redondeado(lienzo: tk.Canvas, x1, y1, x2, y2, r, **kw) -> int:
    return lienzo.create_polygon(puntos_redondeados(x1, y1, x2, y2, r), smooth=True, **kw)


def medir_texto(lienzo: tk.Canvas, texto: str, fuente, ancho: int | None = None):
    kw = {"width": ancho} if ancho else {}
    item = lienzo.create_text(0, 0, text=texto, font=fuente, anchor="nw", **kw)
    x1, y1, x2, y2 = lienzo.bbox(item)
    lienzo.delete(item)
    return x2 - x1, y2 - y1


def fundir(ventana: tk.Toplevel, desde: float, hasta: float, ms: int, despues=None,
           vigente=lambda: True) -> None:
    """Cambia la opacidad poco a poco. Se deja a medias si `vigente()` pasa a ser falso."""
    pasos = max(1, ms // 20)

    def paso(i: int = 0) -> None:
        if not vigente():
            return
        try:
            ventana.attributes("-alpha", desde + (hasta - desde) * (i / pasos))
        except tk.TclError:
            return                          # la ventana ya no existe
        if i < pasos:
            ventana.after(20, paso, i + 1)
        elif despues:
            despues()

    paso()


class VentanaFlotante:
    """
    Ventana sin bordes, siempre encima, que deja pasar los clics. Solo se crea desde
    `Puerta.ensenar`, que es quien sabe si se puede enseñar algo.
    """

    def __init__(self, root: tk.Tk, geometria: str | None = None) -> None:
        if not Puerta.abierta:
            raise RuntimeError("una ventana flotante tiene que pasar por la puerta (puerta.py)")
        self.root = root
        self.ventana = tk.Toplevel(root)
        self.ventana.withdraw()
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.ventana.configure(bg=COLOR_CLAVE)
        self.ventana.attributes("-transparentcolor", COLOR_CLAVE)
        if geometria:
            self.ventana.geometry(geometria)
        self.lienzo = tk.Canvas(self.ventana, bg=COLOR_CLAVE, highlightthickness=0, bd=0)
        self.lienzo.pack(fill="both", expand=True)

    def mostrar(self, geometria: str, alpha: float = 1.0, clicable: bool = False) -> None:
        self.ventana.geometry(geometria)
        try:
            self.ventana.attributes("-alpha", alpha)
        except tk.TclError:
            pass
        self.ventana.deiconify()
        self.ventana.update_idletasks()
        self.hwnd = hwnd_de(self.ventana)
        # Clicable: recibe el clic pero sigue sin robar el foco (WS_EX_NOACTIVATE).
        # Las zonas del color clave dejan pasar el clic igualmente.
        aplicar_estilos(self.hwnd, click_through=not clicable)
        forzar_topmost(self.hwnd)

    def existe(self) -> bool:
        try:
            return bool(self.ventana.winfo_exists())
        except tk.TclError:
            return False

    def fundido(self, desde: float, hasta: float, ms: int, despues=None) -> None:
        fundir(self.ventana, desde, hasta, ms, despues)

    def callar(self) -> None:
        """Se ha puesto en silencio con la ventana a la vista."""
        self.destruir()

    def destruir(self) -> None:
        try:
            self.ventana.destroy()
        except tk.TclError:
            pass
