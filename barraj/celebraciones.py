"""Celebraciones de fin de jornada (módulos intercambiables)."""

import math
import random
import tkinter as tk

from PIL import Image, ImageDraw, ImageFont, ImageTk

from .color import hex_a_rgb
from .emojis import EMOJIS_DEF, separar_emojis
from .monitores import Rect
from .temas import TEMAS
from .texto_color import RUTA_FUENTE_EMOJI
from .textos import tx
from .ventanas import COLOR_CLAVE, VentanaFlotante, medir_texto, rect_redondeado
from .winapi import forzar_topmost

# Celebración final
NUM_PARTICULAS = 45
INTERVALO_PARTICULAS_MS = 33


class _Lluvia(VentanaFlotante):
    """Base de partículas a pantalla completa. Las subclases dan las imágenes."""

    TAMANOS = [28, 34, 40, 48, 56]

    def __init__(self, root: tk.Tk, pantalla: Rect, segundos: float, al_terminar, sube: bool) -> None:
        super().__init__(root)
        self.al_terminar = al_terminar
        self._terminada = False
        self.sube = sube
        izq, arriba, der, abajo = pantalla
        self.ancho, self.alto = der - izq, abajo - arriba
        self.lienzo.configure(width=self.ancho, height=self.alto)
        self.mostrar(f"{self.ancho}x{self.alto}+{izq}+{arriba}")
        self.cache: dict = {}
        self.particulas = [self._nueva(inicial=True) for _ in range(NUM_PARTICULAS)]
        self._animar()
        root.after(int(segundos * 1000), self._cerrar)

    def _elegir(self):
        """Devuelve (texto_alternativo, foto_o_None, tamaño)."""
        raise NotImplementedError

    def _nueva(self, inicial: bool = False) -> dict:
        alternativo, foto, tam = self._elegir()
        x = random.uniform(0, self.ancho)
        if inicial:
            y = random.uniform(0, self.alto)
        else:
            y = self.alto + tam if self.sube else -tam
        if foto is not None:
            item = self.lienzo.create_image(x, y, image=foto, anchor="center")
        else:
            item = self.lienzo.create_text(
                x, y, text=alternativo, font=("Segoe UI Emoji", tam // 2), fill="#ffd166"
            )
        return {
            "item": item, "foto": foto, "x": x, "y": y, "tam": tam,
            "vy": random.uniform(1.4, 3.6),
            "fase": random.uniform(0, 6.28),
            "amplitud": random.uniform(0.6, 2.2),
        }

    def _animar(self) -> None:
        if not self.existe():
            return
        for p in self.particulas:
            p["fase"] += 0.08
            p["y"] += -p["vy"] if self.sube else p["vy"]
            p["x"] += p["amplitud"] * math.sin(p["fase"])
            if self.sube and p["y"] < -p["tam"]:
                p["y"] = self.alto + p["tam"]
                p["x"] = random.uniform(0, self.ancho)
            elif not self.sube and p["y"] > self.alto + p["tam"]:
                p["y"] = -p["tam"]
                p["x"] = random.uniform(0, self.ancho)
            self.lienzo.coords(p["item"], p["x"], p["y"])
        forzar_topmost(self.hwnd)
        self.root.after(INTERVALO_PARTICULAS_MS, self._animar)

    def _cerrar(self) -> None:
        if self._terminada:
            return                          # se calló antes de tiempo
        self._terminada = True
        self.destruir()
        self.al_terminar()

    callar = _cerrar                        # callada o no, el final de la jornada sigue su curso


class CelebracionEmojis(_Lluvia):
    def __init__(self, root, pantalla: Rect, segundos, al_terminar, emojis: list[str] | None = None):
        self.emojis = emojis or separar_emojis(EMOJIS_DEF)
        super().__init__(root, pantalla, segundos, al_terminar, sube=True)

    def _elegir(self):
        tam = random.choice(self.TAMANOS)
        emoji = random.choice(self.emojis)
        clave = (emoji, tam)
        if clave not in self.cache:
            try:
                fuente = ImageFont.truetype(RUTA_FUENTE_EMOJI, tam)
                img = Image.new("RGBA", (int(tam * 1.6), int(tam * 1.6)), (0, 0, 0, 0))
                ImageDraw.Draw(img).text((tam * 0.1, 0), emoji, font=fuente, embedded_color=True)
                self.cache[clave] = ImageTk.PhotoImage(img)
            except Exception:
                self.cache[clave] = None
        return emoji, self.cache[clave], tam


class CelebracionImagen(_Lluvia):
    TAMANOS = [40, 52, 64, 80, 96]

    def __init__(self, root, pantalla: Rect, segundos, al_terminar, ruta: str):
        # Se carga ANTES de crear la ventana: si falla, no queda nada abierto.
        self.base = Image.open(ruta).convert("RGBA")
        super().__init__(root, pantalla, segundos, al_terminar, sube=False)

    def _elegir(self):
        tam = random.choice(self.TAMANOS)
        if tam not in self.cache:
            img = self.base.copy()
            img.thumbnail((tam, tam), Image.LANCZOS)
            # El color clave no admite semitransparencia: se binariza el alfa
            # para evitar un halo oscuro alrededor de la imagen.
            mascara = img.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
            lienzo = Image.new("RGB", img.size, hex_a_rgb(COLOR_CLAVE))
            lienzo.paste(img.convert("RGB"), (0, 0), mascara)
            self.cache[tam] = ImageTk.PhotoImage(lienzo)
        return "🖼", self.cache[tam], tam


class CelebracionTexto(VentanaFlotante):
    """Tarjeta centrada con el texto, fundido de entrada y salida."""

    def __init__(
        self, root, pantalla: Rect, segundos, al_terminar, texto: str, subtitulo: str, tema: str,
    ):
        super().__init__(root)
        self.al_terminar = al_terminar
        self._saliendo = False
        self._terminada = False
        t = TEMAS[tema]
        fuente1 = ("Segoe UI Semibold", 30)
        fuente2 = ("Segoe UI", 11)
        texto = texto.strip() or tx("fabrica.celebracion")
        w1, h1 = medir_texto(self.lienzo, texto, fuente1, 900)
        w2, h2 = medir_texto(self.lienzo, subtitulo, fuente2, 900)
        w = max(w1, w2) + 96
        h = h1 + h2 + 72
        self.lienzo.configure(width=w + 1, height=h + 1)
        rect_redondeado(self.lienzo, 0, 0, w, h, 22, fill=t["tarjeta"], outline=t["borde"])
        self.lienzo.create_text(
            w // 2, 28, text=texto, font=fuente1, fill=t["texto"],
            anchor="n", width=900, justify="center",
        )
        y_linea = 28 + h1 + 10
        self.lienzo.create_rectangle(
            w // 2 - 24, y_linea, w // 2 + 24, y_linea + 3, fill=t["acento"], width=0
        )
        self.lienzo.create_text(
            w // 2, y_linea + 13, text=subtitulo, font=fuente2, fill=t["texto_tenue"],
            anchor="n", width=900, justify="center",
        )
        izq, arriba, der, abajo = pantalla
        x = izq + (der - izq - w) // 2
        y = max(arriba, arriba + int((abajo - arriba) * 0.32) - h // 2)
        self.lienzo.configure(cursor="hand2")
        self.lienzo.bind("<Button-1>", lambda _e: self._fin())
        self.mostrar(f"{w + 1}x{h + 1}+{x}+{y}", alpha=0.0, clicable=True)
        self.fundido(0.0, 1.0, 400)
        root.after(int(max(1.0, segundos - 0.6) * 1000), self._salir)

    def _salir(self) -> None:
        if self._saliendo:
            return
        self._saliendo = True
        if self.existe():
            self.fundido(1.0, 0.0, 600, self._fin)
        else:
            self._fin()

    def _fin(self) -> None:
        """Cierre definitivo (al acabar el fundido o al hacer clic)."""
        if self._terminada:
            return
        self._terminada = True
        self.destruir()
        self.al_terminar()

    callar = _fin
