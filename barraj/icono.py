"""El icono de la bandeja: el círculo del modo o el logo, y la marca de que está en silencio. Sin Tk ni Windows."""

import io

from PIL import Image, ImageDraw

from . import rutas

LADO = 64
FINO = 4                            # se dibuja a este tamaño y se reduce: bordes suaves
MARCA = "#d13438"
TAMANOS_LOGO = (16, 32, 64, 256)    # los que trae el .ico


class Ico:
    """
    Un .ico ya hecho. pystray guarda la imagen como .ico para dársela a Windows, y Pillow
    reharía cada tamaño suavizándolo.
    """

    def __init__(self, datos: bytes) -> None:
        self.datos = datos

    def save(self, fichero, format=None) -> None:
        fichero.write(self.datos)


def _marca(lado: int) -> tuple[Image.Image, Image.Image]:
    """
    (la marca, el hueco que la separa de lo que haya debajo), para un icono de ese lado: la
    señal de prohibido, abajo a la derecha. Ocupa algo más de la mitad: a 16 px son 9.
    """
    n = lado * FINO
    diametro, borde = n * 9 / 16, n / 16
    x = y = n - diametro
    marca = Image.new("RGBA", (n, n))
    d = ImageDraw.Draw(marca)
    d.ellipse((x, y, n - 1, n - 1), fill=MARCA)
    centro, largo, medio = n - diametro / 2, diametro * .28, n / 16
    d.rectangle((centro - largo, centro - medio, centro + largo - 1, centro + medio - 1), fill="#ffffff")
    hueco = Image.new("L", (n, n))
    ImageDraw.Draw(hueco).ellipse((x - borde, y - borde, n + borde, n + borde), fill=255)
    return tuple(i.resize((lado, lado), Image.Resampling.BOX) for i in (marca, hueco))


def con_marca(img: Image.Image) -> Image.Image:
    marca, hueco = _marca(img.width)
    limpia = Image.composite(Image.new("RGBA", img.size), img, hueco)
    return Image.alpha_composite(limpia, marca)


def circulo(colores: list[str], silencio: bool = False) -> Image.Image:
    """Un sector por color, desde abajo y en el sentido de las agujas."""
    img = Image.new("RGBA", (LADO, LADO), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((6, 6, 58, 58), fill=colores[0])
    giro = 360 / len(colores)
    for i, color in enumerate(colores[1:], 1):
        d.pieslice((6, 6, 58, 58), 90 + i * giro, 90 + (i + 1) * giro, fill=color)
    return con_marca(img) if silencio else img


def logo(silencio: bool = False) -> Ico:
    """El logo tal cual. En silencio, cada tamaño con la marca encima: el dibujo no se rehace."""
    with open(rutas.icono(), "rb") as f:
        datos = f.read()
    if not silencio:
        return Ico(datos)
    imagenes = []
    for lado in TAMANOS_LOGO:
        with Image.open(io.BytesIO(datos)) as ico:
            ico.size = (lado, lado)
            imagenes.append(con_marca(ico.convert("RGBA")))
    memoria = io.BytesIO()
    # Con `append_images`, Pillow usa cada una en su tamaño y no reduce la grande
    imagenes[-1].save(memoria, "ICO", sizes=[i.size for i in imagenes], append_images=imagenes[:-1])
    return Ico(memoria.getvalue())
