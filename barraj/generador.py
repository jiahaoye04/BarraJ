"""
Genera todos los colores de un tema a partir de una base y un acento, con
contraste WCAG AA garantizado en cada texto. Sin Tk ni Windows.
"""

import random

from .azar import descanso_para
from .color import contraste, hex_a_oklch, luminancia, oklch_a_hex

AA = 4.5
AA_INTERFAZ = 3.0                   # líneas y controles, no texto

# Cada texto, con los fondos sobre los que se llega a escribir
PAREJAS = {
    "texto": ("fondo", "superficie", "tarjeta", "boton", "boton_activo"),
    "texto_tenue": ("fondo", "superficie", "tarjeta", "boton"),
    "error": ("fondo", "superficie", "tarjeta"),
    "acento_texto": ("acento",),
    "tooltip_texto": ("tooltip_fondo",),
    "burbuja_texto": ("burbuja_fondo",),
}

# Luminosidad OKLCH de cada superficie
_LUCES = {
    "oscuro": {
        "fondo": 0.235, "superficie": 0.285, "tarjeta": 0.26, "boton": 0.31, "boton_activo": 0.36,
        "borde": 0.40, "tooltip_fondo": 0.18, "barra_fondo": 0.22,
    },
    "claro": {
        "fondo": 0.965, "superficie": 0.995, "tarjeta": 0.985, "boton": 0.925, "boton_activo": 0.885,
        "borde": 0.82, "tooltip_fondo": 0.995, "barra_fondo": 0.86,
    },
}


def legible(color: str, fondos, minimo: float = AA) -> str:
    """El mismo tono, aclarado u oscurecido lo justo para leerse sobre `fondos`."""
    if all(contraste(color, f) >= minimo for f in fondos):
        return color
    l, c, h = hex_a_oklch(color)
    claro = sum(luminancia(f) for f in fondos) / len(fondos) < 0.18
    while 0.0 < l < 1.0:
        l += 0.01 if claro else -0.01
        candidato = oklch_a_hex(l, c, h)
        if all(contraste(candidato, f) >= minimo for f in fondos):
            return candidato
    return "#ffffff" if claro else "#000000"


def texto_sobre(fondo: str) -> str:
    """Blanco o negro, con un toque del tono del fondo si se sigue leyendo bien."""
    _, c, h = hex_a_oklch(fondo)
    blanco = contraste("#ffffff", fondo) >= contraste("#000000", fondo)
    extremo = "#ffffff" if blanco else "#000000"
    matiz = oklch_a_hex(0.97 if blanco else 0.2, min(c, 0.03), h)
    return matiz if contraste(matiz, fondo) >= AA else extremo


def colores_burbuja(fondo: str) -> dict[str, str]:
    """Texto y borde de una burbuja del color que se quiera."""
    l, c, h = hex_a_oklch(fondo)
    return {
        "burbuja_fondo": fondo,
        "burbuja_texto": texto_sobre(fondo),
        "burbuja_borde": oklch_a_hex(l - 0.08 if l > 0.3 else l + 0.12, c, h),
    }


def generar_tokens(semillas: dict) -> dict[str, str]:
    """`semillas`: base («claro» u «oscuro»), acento y, si se quiere, tinte del fondo."""
    base = semillas["base"]
    oscuro = base == "oscuro"
    _, c_acento, h_acento = hex_a_oklch(semillas["acento"])
    _, c_tinte, h_tinte = hex_a_oklch(semillas.get("tinte") or semillas["acento"])
    matiz = min(c_tinte * 0.16, 0.03)
    t = {k: oklch_a_hex(l, matiz, h_tinte) for k, l in _LUCES[base].items()}
    fondos = [t[k] for k in PAREJAS["texto"]]

    t["acento"] = legible(semillas["acento"], (t["fondo"], t["superficie"]), AA_INTERFAZ)
    t["acento_texto"] = texto_sobre(t["acento"])
    t["texto"] = legible(oklch_a_hex(0.93 if oscuro else 0.22, matiz, h_tinte), fondos)
    t["texto_tenue"] = legible(
        oklch_a_hex(0.62 if oscuro else 0.58, matiz, h_tinte), [t[k] for k in PAREJAS["texto_tenue"]]
    )
    t["error"] = legible(
        oklch_a_hex(0.72 if oscuro else 0.52, 0.17, 25), [t[k] for k in PAREJAS["error"]]
    )
    t["tooltip_texto"] = legible(t["texto"], (t["tooltip_fondo"],))
    t.update(colores_burbuja(
        oklch_a_hex(0.38 if oscuro else 0.93, min(c_acento * 0.6, 0.09 if oscuro else 0.05), h_acento)
    ))
    return t


def paleta_sugerida(semillas: dict, fondo_barra: str) -> dict[str, list[str]]:
    """Colores de la barra que pegan con el tema. Siempre los mismos para un tema."""
    l, c, h = hex_a_oklch(semillas["acento"])
    oscura = luminancia(fondo_barra) < 0.18
    l = max(0.62, min(0.8, l)) if oscura else max(0.45, min(0.6, l))
    trabajo = [oklch_a_hex(l, max(c, 0.05), h), oklch_a_hex(l, max(c, 0.05), h + 50)]
    return {
        "trabajo": trabajo,
        "descanso": descanso_para({"colores": trabajo}, random.Random(semillas["acento"]), fondo_barra),
    }


def semillas_de(acento: str, base: str) -> dict:
    return {"base": base, "acento": acento}


def semillas_al_azar(azar: random.Random | None = None) -> dict:
    azar = azar or random.Random()
    base = azar.choice(("claro", "oscuro"))
    tono = azar.randrange(360)
    luz = azar.uniform(0.68, 0.80) if base == "oscuro" else azar.uniform(0.45, 0.58)
    return {
        "base": base,
        "acento": oklch_a_hex(luz, azar.uniform(0.11, 0.18), tono),
        "tinte": oklch_a_hex(0.6, azar.uniform(0.04, 0.18), tono + azar.choice((0, 35, -35, 180))),
    }
