"""Colores: validación, mezclas, atenuación y contraste. Sin Tk ni Windows."""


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


def estilo_para_tema(estilo: dict, tema_barra: str, atenuacion: int) -> dict:
    """En tema oscuro, los colores de la barra se atenúan un poco."""
    if tema_barra != "oscuro" or atenuacion <= 0:
        return estilo
    f = atenuacion / 100.0
    return {"tipo": estilo["tipo"], "c1": atenuar(estilo["c1"], f), "c2": atenuar(estilo["c2"], f)}
