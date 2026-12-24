"""Piezas del panel con Pillow: iconos de trazo y rectángulos redondeados, con bordes suaves. Sin Tk ni Windows."""

import math
from functools import lru_cache

from PIL import Image, ImageDraw

from .color import hex_a_rgb

FINO = 4                            # se dibuja a este tamaño y se reduce
REJILLA = 24                        # los iconos están pensados en un cuadro de 24 × 24
TRAZO = 1.7


class _Pluma:
    """Trazos con los extremos redondos, en coordenadas de la rejilla."""

    def __init__(self, lado: int, color: str) -> None:
        self.k = lado * FINO / REJILLA
        # Todo del mismo color y solo cambia la opacidad: así el borde no se ensucia al reducir
        self.mascara = Image.new("L", (lado * FINO, lado * FINO))
        self.d = ImageDraw.Draw(self.mascara)
        self.color, self.lado = color, lado

    def linea(self, *puntos, ancho: float = TRAZO, tinta: int = 255) -> None:
        px = [(x * self.k, y * self.k) for x, y in puntos]
        r = ancho * self.k / 2
        for a, b in zip(px, px[1:]):
            self.d.line((a, b), fill=tinta, width=max(1, round(2 * r)))
        for x, y in px:
            self.d.ellipse((x - r, y - r, x + r, y + r), fill=tinta)

    def arco(self, cx, cy, radio, desde: float, hasta: float, **k) -> None:
        """En grados, en el sentido de las agujas y desde la derecha."""
        pasos = max(8, int(abs(hasta - desde) / 8))
        angulos = (math.radians(desde + (hasta - desde) * i / pasos) for i in range(pasos + 1))
        self.linea(*((cx + radio * math.cos(a), cy + radio * math.sin(a)) for a in angulos), **k)

    def punto(self, x, y, radio) -> None:
        self.d.ellipse([v * self.k for v in (x - radio, y - radio, x + radio, y + radio)], fill=255)

    def caja(self, x1, y1, x2, y2, radio) -> None:
        self.d.rounded_rectangle(
            [v * self.k for v in (x1, y1, x2, y2)], radio * self.k, outline=255, width=round(TRAZO * self.k))

    def relleno(self, *puntos) -> None:
        self.d.polygon([(x * self.k, y * self.k) for x, y in puntos], fill=255)

    def imagen(self) -> Image.Image:
        img = Image.new("RGBA", (self.lado, self.lado), (*hex_a_rgb(self.color), 0))
        img.putalpha(self.mascara.resize((self.lado, self.lado), Image.Resampling.BOX))
        return img


def _dado(p: _Pluma) -> None:
    p.caja(4, 4, 20, 20, 4)
    for x, y in ((8.6, 8.6), (15.4, 8.6), (12, 12), (8.6, 15.4), (15.4, 15.4)):
        p.punto(x, y, 1.35)


def _campana(p: _Pluma) -> None:
    p.linea((5, 16.8), (6.8, 14), (6.8, 10))
    p.arco(12, 10, 5.2, 180, 360)
    p.linea((17.2, 10), (17.2, 14), (19, 16.8), (5, 16.8))
    p.arco(12, 18.2, 2, 20, 160)


def _silencio(p: _Pluma) -> None:
    _campana(p)
    p.linea((4.2, 4.2), (19.8, 20.8), ancho=TRAZO * 3, tinta=0)     # un hueco para que se lea la raya
    p.linea((4.2, 4.2), (19.8, 20.8))


def _ajustes(p: _Pluma) -> None:
    puntos = []
    for i in range(8):
        for giro, radio in ((-15, 6.4), (-9, 8.8), (9, 8.8), (15, 6.4)):
            a = math.radians(i * 45 + giro)
            puntos.append((12 + radio * math.cos(a), 12 + radio * math.sin(a)))
    p.linea(*puntos, puntos[0])
    p.arco(12, 12, 2.8, 0, 360)


def _puntas(radio: float) -> list[tuple[float, float]]:
    return [
        (12 + r * math.sin(math.radians(i * 36)), 12.6 - r * math.cos(math.radians(i * 36)))
        for i in range(10) for r in (radio if i % 2 == 0 else radio * .45,)
    ]


def _estrella(p: _Pluma) -> None:
    puntas = _puntas(8.6)
    p.linea(*puntas, puntas[0])


def _estrella_llena(p: _Pluma) -> None:
    _estrella(p)
    p.relleno(*_puntas(8.6))


def _gastos(p: _Pluma) -> None:
    p.caja(3.4, 6, 20.6, 19, 2.6)
    p.linea((20, 10.6), (15, 10.6), (15, 14.4), (20, 14.4))


def _reloj(p: _Pluma) -> None:
    p.arco(12, 12, 8.2, 0, 360)
    p.linea((12, 7.2), (12, 12), (15.4, 13.8))


def _apagar(p: _Pluma) -> None:
    p.arco(12, 12.8, 7.4, -55, 235)
    p.linea((12, 3.8), (12, 11.4))


def _empezar(p: _Pluma) -> None:
    p.linea((8, 5.5), (18.5, 12), (8, 18.5), (8, 5.5))
    p.relleno((8, 5.5), (18.5, 12), (8, 18.5))


def _deshacer(p: _Pluma) -> None:
    p.linea((8.4, 4.6), (4.6, 8.4), (8.4, 12.2))
    p.linea((4.6, 8.4), (13.6, 8.4))
    p.arco(13.6, 13.4, 5, -90, 90)
    p.linea((13.6, 18.4), (8, 18.4))


def _menos(p: _Pluma) -> None:
    p.linea((6, 12), (18, 12))


def _mas(p: _Pluma) -> None:
    _menos(p)
    p.linea((12, 6), (12, 18))


ICONOS = {
    "dado": _dado, "campana": _campana, "silencio": _silencio, "ajustes": _ajustes, "estrella": _estrella,
    "estrella_llena": _estrella_llena, "gastos": _gastos, "reloj": _reloj, "apagar": _apagar,
    "empezar": _empezar, "deshacer": _deshacer, "menos": _menos, "mas": _mas,
}


@lru_cache(maxsize=256)
def icono(nombre: str, lado: int, color: str) -> Image.Image:
    pluma = _Pluma(lado, color)
    ICONOS[nombre](pluma)
    return pluma.imagen()


def _mascara(ancho: int, alto: int, radio: float) -> Image.Image:
    img = Image.new("L", (ancho * FINO, alto * FINO))
    ImageDraw.Draw(img).rounded_rectangle((0, 0, ancho * FINO - 1, alto * FINO - 1), radio * FINO, fill=255)
    return img.resize((ancho, alto), Image.Resampling.BOX)


@lru_cache(maxsize=256)
def caja(ancho: int, alto: int, radio: float, fondo: str | None, borde: str | None, grosor: int = 1) -> Image.Image:
    """Un rectángulo redondeado. Sin fondo, solo el borde; sin borde, solo el fondo."""
    img = Image.new("RGBA", (ancho, alto), (*hex_a_rgb(borde or fondo), 0))
    fuera = _mascara(ancho, alto, radio)
    if borde is None:
        img.putalpha(fuera)
        return img
    dentro = Image.new("L", (ancho, alto))
    dentro.paste(_mascara(ancho - 2 * grosor, alto - 2 * grosor, max(0, radio - grosor)), (grosor, grosor))
    if fondo is None:
        img.putalpha(Image.composite(Image.new("L", (ancho, alto)), fuera, dentro))
        return img
    img.putalpha(fuera)
    return Image.composite(Image.new("RGBA", (ancho, alto), (*hex_a_rgb(fondo), 255)), img, dentro)


def redondear_tira(tira: Image.Image, fondo: str) -> Image.Image:
    """La mini barra, con los extremos redondos sobre el fondo del panel."""
    return Image.composite(
        tira, Image.new("RGB", tira.size, fondo), _mascara(*tira.size, tira.height / 2))
