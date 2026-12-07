"""Texto con emojis a color, pintado con Pillow: Tk los dibuja en blanco y negro. Sin Tk ni Windows."""

from functools import lru_cache

from PIL import Image, ImageDraw, ImageFont

from .emojis import separar_emojis

RUTA_FUENTE = r"C:\Windows\Fonts\segoeui.ttf"
RUTA_FUENTE_EMOJI = r"C:\Windows\Fonts\seguiemj.ttf"

# Emojis antiguos que se ven a color sin selector de variación
_SUELTOS = frozenset(
    "⌚⌛⏩⏪⏫⏬⏰⏳◽◾☔☕♈♉♊♋♌♍♎♏♐♑♒♓♿⚓⚡⚪⚫⚽⚾⛄⛅⛎⛔⛪⛲⛳⛵⛺⛽✅✊✋✨❌❎❓❔❕❗➕➖➗➰➿⬛⬜⭐⭕"
)


def es_emoji(grupo: str) -> bool:
    return (
        ord(grupo[0]) >= 0x1F000 or grupo[0] in _SUELTOS
        or "\ufe0f" in grupo or "\u20e3" in grupo
    )


def tiene_emojis(texto: str) -> bool:
    return any(es_emoji(g) for g in separar_emojis(texto))


@lru_cache(maxsize=16)
def _fuentes(px: int):
    return ImageFont.truetype(RUTA_FUENTE, px), ImageFont.truetype(RUTA_FUENTE_EMOJI, px)


def _trozos(palabra: str) -> list[tuple[bool, str]]:
    """Una palabra, en tramos seguidos de letras o de emojis."""
    trozos: list[tuple[bool, str]] = []
    for grupo in separar_emojis(palabra):
        emoji = es_emoji(grupo)
        if trozos and trozos[-1][0] == emoji:
            trozos[-1] = (emoji, trozos[-1][1] + grupo)
        else:
            trozos.append((emoji, grupo))
    return trozos


def pintar_texto(texto: str, ancho: int, px: int, color: str, fondo: str) -> Image.Image | None:
    """Imagen con el texto ajustado a `ancho`, o None si faltan las fuentes."""
    try:
        letra, emoji = _fuentes(px)
    except OSError:
        return None

    def medir(trozos) -> float:
        return sum((emoji if e else letra).getlength(t) for e, t in trozos)

    espacio = letra.getlength(" ")
    lineas: list[tuple[float, list]] = []
    for parrafo in texto.split("\n"):
        x, linea = 0.0, []
        for palabra in parrafo.split():
            trozos = _trozos(palabra)
            w = medir(trozos)
            if linea and x + espacio + w > ancho:
                lineas.append((x, linea))
                x, linea = 0.0, []
            if linea:
                x += espacio
            linea.append((x, trozos))
            x += w
        lineas.append((x, linea))

    ascenso, descenso = letra.getmetrics()
    alto = ascenso + descenso
    img = Image.new("RGB", (max(1, int(max(w for w, _ in lineas)) + 2), alto * len(lineas)), fondo)
    d = ImageDraw.Draw(img)
    for i, (_, linea) in enumerate(lineas):
        base = i * alto + ascenso
        for x, trozos in linea:
            for e, t in trozos:
                d.text((x, base), t, font=emoji if e else letra, fill=color, anchor="ls", embedded_color=e)
                x += (emoji if e else letra).getlength(t)
    return img
