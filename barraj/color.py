"""Colores: validación, mezclas, atenuación y contraste. Sin Tk ni Windows."""

import math


def color_valido(valor, por_defecto: str) -> str:
    if isinstance(valor, str) and len(valor) == 7 and valor.startswith("#"):
        try:
            int(valor[1:], 16)
            return valor.lower()
        except ValueError:
            pass
    return por_defecto


def hex_a_rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def rgb_a_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, int(v))) for v in rgb))


def mezclar_rgb(a, b, t: float) -> tuple[int, int, int]:
    t = max(0.0, min(1.0, t))
    return tuple(int(round(x + (y - x) * t)) for x, y in zip(a, b))


def mezclar(c1: str, c2: str, t: float) -> str:
    return rgb_a_hex(mezclar_rgb(hex_a_rgb(c1), hex_a_rgb(c2), t))


def _a_lineal(v: int) -> float:
    return (v / 255.0) ** 2.2


def _a_srgb(v: float) -> int:
    return int(round(255.0 * max(0.0, min(1.0, v)) ** (1 / 2.2)))


def mezclar_lineal(a, b, t: float) -> tuple[int, int, int]:
    """Mezcla en luz lineal: degradados sin la 'banda sucia' del centro."""
    t = max(0.0, min(1.0, t))
    return tuple(
        _a_srgb(_a_lineal(x) + (_a_lineal(y) - _a_lineal(x)) * t) for x, y in zip(a, b)
    )


def atenuar(color: str, intensidad: float) -> str:
    """Baja brillo y algo de saturación (intensidad 0..1)."""
    if intensidad <= 0:
        return color
    r, g, b = hex_a_rgb(color)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    s = intensidad * 0.6
    r, g, b = (v + (lum - v) * s for v in (r, g, b))
    k = 1.0 - intensidad
    return rgb_a_hex((r * k, g * k, b * k))


def color_contraste(color: str) -> str:
    r, g, b = hex_a_rgb(color)
    return "#000000" if (0.299 * r + 0.587 * g + 0.114 * b) > 150 else "#ffffff"


def estilo_para_tema(estilo: dict, base: str, atenuacion: int) -> dict:
    """Sobre una barra oscura, los colores se atenúan un poco."""
    if base != "oscuro" or atenuacion <= 0:
        return estilo
    f = atenuacion / 100.0
    return {**estilo, "colores": [atenuar(c, f) for c in estilo["colores"]]}


# --------------------------------------------------------------------------
# OKLab y OKLCH (https://bottosson.github.io/posts/oklab/): en este espacio, la
# misma distancia se ve como la misma diferencia, y girar el tono no cambia la
# luminosidad. L va de 0 a 1; C, de 0 a ~0,32; H, en grados.
# --------------------------------------------------------------------------
def _lineal(v: float) -> float:
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _gamma(v: float) -> float:
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def hex_a_oklab(c: str) -> tuple[float, float, float]:
    r, g, b = (_lineal(v / 255) for v in hex_a_rgb(c))
    lms = (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b,
    )
    l, m, s = (v ** (1 / 3) for v in lms)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def hex_a_oklch(c: str) -> tuple[float, float, float]:
    l, a, b = hex_a_oklab(c)
    return l, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _oklch_a_lineal(l: float, c: float, h: float) -> tuple[float, float, float]:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def oklch_a_rgb(l: float, c: float, h: float) -> tuple[int, int, int]:
    """Si el color no existe en sRGB, baja el croma: conserva tono y luminosidad."""
    l = max(0.0, min(1.0, l))

    def cabe(rgb) -> bool:
        return all(-0.0005 <= v <= 1.0005 for v in rgb)

    rgb = _oklch_a_lineal(l, c, h)
    if not cabe(rgb):
        bajo, alto = 0.0, c
        for _ in range(12):
            medio = (bajo + alto) / 2
            if cabe(_oklch_a_lineal(l, medio, h)):
                bajo = medio
            else:
                alto = medio
        rgb = _oklch_a_lineal(l, bajo, h)
    return tuple(math.floor(255 * _gamma(max(0.0, min(1.0, v))) + 0.5) for v in rgb)


def oklab_a_rgb(l: float, a: float, b: float) -> tuple[int, int, int]:
    return oklch_a_rgb(l, math.hypot(a, b), math.degrees(math.atan2(b, a)))


def oklch_a_hex(l: float, c: float, h: float) -> str:
    return rgb_a_hex(oklch_a_rgb(l, c, h))


def distancia(a: str, b: str) -> float:
    """Diferencia percibida (ΔE en OKLab). Por debajo de ~0,02 parecen iguales."""
    return math.dist(hex_a_oklab(a), hex_a_oklab(b))


def luminancia(c: str) -> float:
    r, g, b = (_lineal(v / 255) for v in hex_a_rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    """Relación de contraste WCAG, de 1 a 21."""
    x, y = sorted((luminancia(a), luminancia(b)))
    return (y + 0.05) / (x + 0.05)


# --------------------------------------------------------------------------
# Degradados de varios colores
# --------------------------------------------------------------------------
CROMA_GRIS = 0.02                   # por debajo, el tono no significa nada


class Degradado:
    """
    Recorre una lista de colores en OKLCH, por el camino de tono más corto.

    Entre paradas usa una curva cúbica monótona (Fritsch-Carlson): no hace
    esquinas en cada color ni se pasa de largo. `ciclico` vuelve al primero.
    """

    def __init__(self, colores, ciclico: bool = False) -> None:
        puntos = [list(hex_a_oklch(c)) for c in colores]
        tonos = [p[2] for p in puntos if p[1] >= CROMA_GRIS]
        for i, p in enumerate(puntos):      # un gris toma el tono de un vecino
            if p[1] < CROMA_GRIS and tonos:
                vecinos = sorted(range(len(puntos)), key=lambda j: abs(j - i))
                p[2] = next(puntos[j][2] for j in vecinos if puntos[j][1] >= CROMA_GRIS)
        if ciclico:
            puntos.append(list(puntos[0]))
        for antes, p in zip(puntos, puntos[1:]):
            p[2] = antes[2] + (p[2] - antes[2] + 180) % 360 - 180
        self._puntos = puntos
        self._pendientes = self._calcular_pendientes(ciclico)

    def _calcular_pendientes(self, ciclico: bool) -> list[list[float]]:
        p = self._puntos
        tramos = [[b[k] - a[k] for k in range(3)] for a, b in zip(p, p[1:])]

        def media(x: float, y: float) -> float:
            return 2 * x * y / (x + y) if x * y > 0 else 0.0

        borde = [media(tramos[-1][k], tramos[0][k]) for k in range(3)] if ciclico else None
        medio = [[media(a[k], b[k]) for k in range(3)] for a, b in zip(tramos, tramos[1:])]
        return [borde or tramos[0], *medio, borde or tramos[-1]]

    def en(self, t: float) -> tuple[int, int, int]:
        n = len(self._puntos) - 1
        x = max(0.0, min(1.0, t)) * n
        i = min(int(x), n - 1)
        u = x - i
        a, b = self._puntos[i], self._puntos[i + 1]
        da, db = self._pendientes[i], self._pendientes[i + 1]
        h00, h10 = (1 + 2 * u) * (1 - u) ** 2, u * (1 - u) ** 2
        h01, h11 = u * u * (3 - 2 * u), u * u * (u - 1)
        return oklch_a_rgb(*(
            h00 * a[k] + h10 * da[k] + h01 * b[k] + h11 * db[k] for k in range(3)
        ))


class Mezcla:
    """
    Los colores al azar: pasa de uno a otro en OKLab directa, sin girar el tono. Entre dos
    opuestos no aparecen todos los de en medio, que es lo que haría un arcoíris.

    `pesos` es la parte de la barra de cada color y `cruces`, el ancho de cada paso, en
    tanto por uno. `ciclico` vuelve al primero con el cruce más estrecho.
    """

    def __init__(self, colores, pesos, cruces, ciclico: bool = False) -> None:
        self._lab = [hex_a_oklab(c) for c in colores]
        total = sum(pesos)
        partes = [p / total for p in pesos]
        cruces = list(cruces)
        inicio = 0.0
        if ciclico:
            # Empieza y acaba en el centro del primer color. Ningún cruce pasa del centro
            # de los colores que une: así el último ha terminado justo en la vuelta.
            self._lab.append(self._lab[0])
            partes.append(partes[0])
            cruces = [min(c, a, b) for c, a, b in zip([*cruces, min(cruces)], partes, partes[1:])]
            inicio = -partes[0] / 2
        self._cortes = []
        for parte, cruce in zip(partes, cruces):
            inicio += parte
            self._cortes.append((inicio, cruce))

    def en(self, t: float) -> tuple[int, int, int]:
        t = max(0.0, min(1.0, t))
        color = self._lab[0]
        for siguiente, (corte, cruce) in zip(self._lab[1:], self._cortes):
            u = max(0.0, min(1.0, (t - corte) / cruce + 0.5))
            u = u * u * (3 - 2 * u)
            color = tuple(x + (y - x) * u for x, y in zip(color, siguiente))
        return oklab_a_rgb(*color)


def reparto_valido(reparto, n: int) -> bool:
    """¿Son los pesos y los cruces de una `Mezcla` de n colores?"""
    def numeros(clave: str, cuantos: int) -> bool:
        v = reparto.get(clave)
        return isinstance(v, list) and len(v) == cuantos and all(
            isinstance(x, (int, float)) and not isinstance(x, bool) and 0.01 <= x <= 1 for x in v
        )

    return isinstance(reparto, dict) and numeros("pesos", n) and numeros("cruces", n - 1)


def degradado_de(estilo: dict, ciclico: bool = False) -> Degradado | Mezcla:
    """Con lo que se pinta un estilo. Solo los colores al azar llevan `reparto`."""
    reparto = estilo.get("reparto")
    if reparto:
        return Mezcla(estilo["colores"], reparto["pesos"], reparto["cruces"], ciclico)
    return Degradado(estilo["colores"], ciclico)
