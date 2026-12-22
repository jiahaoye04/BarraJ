"""Motor de pintado: la barra entera es UNA imagen de Pillow. Sin Tk ni Windows."""

from PIL import Image

from .color import color_contraste, degradado_de, hex_a_rgb, mezclar_rgb

PERIODO_MOVIMIENTO = 8.0            # s que tarda el degradado en dar una vuelta

# Brillo de la punta
BRILLO_ANCHO = 56                   # px de estela detrás de la punta
ESTELA_SALTO = 1.6                  # la estela es más larga en preaviso y salto
BRILLO_HALO = 6                     # px de halo por delante de la punta


# Marca de un recordatorio, a 96 ppp
AVISO_MEDIO = 1                   # px a cada lado del centro
AVISO_CORTE = 2                     # px de fondo que la separan del color de la barra

PASOS_DEGRADADO = 512               # se calculan estos colores y se estiran al ancho


def _construir_tira(estilo: dict, n: int, ciclica: bool) -> Image.Image:
    """Tira de 1 px de alto: los colores a lo largo de n px, o dos vueltas cíclicas."""
    degradado = degradado_de(estilo, ciclica)
    pasos = min(PASOS_DEGRADADO, max(2, n))
    img = Image.new("RGB", (pasos, 1))
    img.putdata([degradado.en(i / (pasos if ciclica else pasos - 1)) for i in range(pasos)])
    img = img.resize((n, 1), Image.Resampling.BILINEAR)
    if not ciclica:
        return img
    doble = Image.new("RGB", (2 * n, 1))
    doble.paste(img, (0, 0))
    doble.paste(img, (n, 0))
    return doble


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
        tipo, colores, reparto = estilo["tipo"], estilo["colores"], estilo.get("reparto")
        if tipo == "plano":
            return Image.new("RGB", (ancho, 1), hex_a_rgb(colores[0]))
        if tipo == "cambiante":
            return Image.new("RGB", (ancho, 1), degradado_de(estilo).en(progreso))
        clave = (tipo, tuple(colores), ancho, reparto and (*reparto["pesos"], *reparto["cruces"]))
        tira = self._cache.get(clave)
        if tira is None:
            if len(self._cache) > 24:
                self._cache.clear()
            tira = self._cache[clave] = _construir_tira(estilo, ancho, tipo == "movimiento")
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
        recorte: tuple[int, int] | None = None,
        avisos: list = (),
        escala: float = 1.0,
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

        for xa in avisos:
            self._aviso(px, ancho, xa, hex_a_rgb(fondo), hex_a_rgb(color_contraste(fondo)), escala)

        if brillo > 0.01 and px_borde > 0:
            self._brillo(px, ancho, px_borde, brillo, estela)

        if recorte:
            fila = fila.crop((recorte[0], 0, recorte[1], 1))
        if alto != 1:
            fila = fila.resize((fila.width, alto), Image.NEAREST)
        return fila

    @staticmethod
    def _aviso(px, ancho: int, x: int, fondo, color, escala: float) -> None:
        """
        La marca de un recordatorio: un trazo macizo con un corte a cada lado. Las de las
        horas son una línea tenue, y los descansos, un tramo de otro color.
        """
        medio, corte = max(1, int(AVISO_MEDIO * escala + 0.5)), max(1, int(AVISO_CORTE * escala + 0.5))
        x = max(medio, min(ancho - 1 - medio, x))
        for d in range(-medio - corte, medio + corte + 1):
            if 0 <= x + d < ancho:
                px[x + d, 0] = color if abs(d) <= medio else fondo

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
