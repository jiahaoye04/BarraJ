"""Motor de pintado: la barra entera es UNA imagen de Pillow. Sin Tk ni Windows."""

import math

from PIL import Image

from .color import color_contraste, hex_a_rgb, mezclar_lineal, mezclar_rgb

PERIODO_MOVIMIENTO = 8.0            # s que tarda el degradado en dar una vuelta

# Brillo de la punta
BRILLO_ANCHO = 56                   # px de estela detrás de la punta
ESTELA_SALTO = 1.6                  # la estela es más larga en preaviso y salto
BRILLO_HALO = 6                     # px de halo por delante de la punta


def _construir_tira(c1: str, c2: str, n: int, periodo: int | None) -> Image.Image:
    """
    Tira de 1 px de alto. Sin periodo: degradado c1 -> c2 a lo largo de n px.
    Con periodo: ida y vuelta c1 -> c2 -> c1 cada `periodo` px (cíclica).
    """
    a, b = hex_a_rgb(c1), hex_a_rgb(c2)
    datos = []
    for i in range(n):
        if periodo:
            p = (i % periodo) / periodo
            t = 0.5 - 0.5 * math.cos(2 * math.pi * p)
        else:
            t = i / (n - 1) if n > 1 else 0.0
        datos.append(mezclar_lineal(a, b, t))
    img = Image.new("RGB", (n, 1))
    img.putdata(datos)
    return img


def recortar_segmentos(segmentos: list, px: int) -> list:
    """Corta los segmentos en la punta visible (para el avance por saltos)."""
    return [(x0, min(x1, px), e) for x0, x1, e in segmentos if x0 < px]


class PintorBarra:
    """Genera la imagen de la barra a partir de segmentos ya calculados."""

    def __init__(self) -> None:
        self._cache: dict[tuple, Image.Image] = {}

    def limpiar(self) -> None:
        self._cache.clear()

    def _tira(self, estilo: dict, ancho: int, progreso: float) -> Image.Image:
        tipo, c1, c2 = estilo["tipo"], estilo["c1"], estilo["c2"]
        if tipo == "cambiante":
            color = mezclar_lineal(hex_a_rgb(c1), hex_a_rgb(c2), progreso)
            return Image.new("RGB", (ancho, 1), color)
        clave = (tipo, c1, c2, ancho)
        tira = self._cache.get(clave)
        if tira is None:
            if len(self._cache) > 24:
                self._cache.clear()
            if tipo == "degradado":
                tira = _construir_tira(c1, c2, ancho, None)
            elif tipo == "movimiento":
                tira = _construir_tira(c1, c2, ancho * 2, ancho)
            else:
                tira = Image.new("RGB", (ancho, 1), hex_a_rgb(c1))
            self._cache[clave] = tira
        return tira

    def pintar(
        self,
        ancho: int,
        alto: int,
        fondo: str,
        segmentos: list,
        progreso: float,
        t_anim: float,
        brillo: float,
        px_borde: int,
        marcas: list,
        estela: int = BRILLO_ANCHO,
    ) -> Image.Image:
        fila = Image.new("RGB", (ancho, 1), hex_a_rgb(fondo))
        desplazamiento = int((t_anim / PERIODO_MOVIMIENTO) % 1.0 * ancho)

        for x0, x1, estilo in segmentos:
            x0, x1 = max(0, x0), min(ancho, x1)
            if x1 <= x0:
                continue
            tira = self._tira(estilo, ancho, progreso)
            if estilo["tipo"] == "movimiento":
                o = ancho - desplazamiento
                trozo = tira.crop((o + x0, 0, o + x1, 1))
            else:
                trozo = tira.crop((x0, 0, x1, 1))
            fila.paste(trozo, (x0, 0))

        px = fila.load()
        if marcas:
            fondo_rgb = hex_a_rgb(fondo)
            contraste = hex_a_rgb(color_contraste(fondo))
            for xm in marcas:
                if 0 < xm < ancho:
                    if xm < px_borde:
                        px[xm, 0] = mezclar_rgb(px[xm, 0], fondo_rgb, 0.5)
                    else:
                        px[xm, 0] = mezclar_rgb(px[xm, 0], contraste, 0.22)

        if brillo > 0.01 and px_borde > 0:
            self._brillo(px, ancho, px_borde, brillo, estela)

        if alto != 1:
            fila = fila.resize((ancho, alto), Image.NEAREST)
        return fila

    @staticmethod
    def _brillo(px, ancho: int, borde: int, intensidad: float, estela: int) -> None:
        """Estela tipo cometa detrás de la punta y un halo suave por delante."""
        punta = min(borde, ancho) - 1
        if punta < 0:
            return
        blanco = (255, 255, 255)
        cabeza = mezclar_rgb(px[punta, 0], blanco, 0.7)
        for d in range(min(estela, punta + 1)):
            x = punta - d
            f = (1.0 - d / estela) ** 2.4                # curva no lineal
            px[x, 0] = mezclar_rgb(px[x, 0], blanco, intensidad * f * 0.92)
        for d in range(1, BRILLO_HALO + 1):
            x = punta + d
            if x >= ancho:
                break
            f = (1.0 - d / (BRILLO_HALO + 1)) ** 2
            px[x, 0] = mezclar_rgb(px[x, 0], cabeza, intensidad * f * 0.6)
