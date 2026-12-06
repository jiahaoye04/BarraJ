"""
Temas y paletas como datos. Sin Tk ni Windows.

Cada tema es un JSON de `temas/` con sus colores por nombre de token. Los usa
tkinter ahora y servirán tal cual como variables CSS más adelante.
"""

import json
import os

from .color import color_valido

TOKENS = (
    "fondo", "superficie", "tarjeta", "texto", "texto_tenue", "borde",
    "boton", "boton_activo", "acento", "acento_texto", "error",
    "tooltip_fondo", "tooltip_texto",
    "burbuja_fondo", "burbuja_texto", "burbuja_borde",
    "barra_fondo",
)

INTERVALO_TEMA_S = 3.0              # sondeo del tema de Windows

_AQUI = os.path.dirname(os.path.abspath(__file__))
CARPETA_TEMAS = os.path.join(_AQUI, "temas")
RUTA_PALETAS = os.path.join(_AQUI, "paletas.json")


def leer_tema(ruta: str) -> dict[str, str]:
    """Tokens de un tema. Lanza ValueError si falta alguno o no es un color."""
    with open(ruta, encoding="utf-8") as f:
        tokens = json.load(f)["tokens"]
    malos = [t for t in TOKENS if not color_valido(tokens.get(t), "")]
    if malos:
        raise ValueError(f"{os.path.basename(ruta)}: tokens que faltan o no valen: {', '.join(malos)}")
    return {t: tokens[t].lower() for t in TOKENS}


def _cargar_temas() -> dict[str, dict[str, str]]:
    return {
        nombre[:-5]: leer_tema(os.path.join(CARPETA_TEMAS, nombre))
        for nombre in sorted(os.listdir(CARPETA_TEMAS)) if nombre.endswith(".json")
    }


def _cargar_paletas() -> dict[str, tuple[str, ...]]:
    with open(RUTA_PALETAS, encoding="utf-8") as f:
        return {p["id"]: tuple(p["colores"]) for p in json.load(f)["paletas"]}


TEMAS = _cargar_temas()
PALETAS = _cargar_paletas()                 # id -> (color 1, color 2)


def fondo_barra(tema: str) -> str:
    """Fondo de la parte vacía de la barra. «ninguno» usa el del tema oscuro."""
    return TEMAS["oscuro" if tema == "ninguno" else tema]["barra_fondo"]


def tema_efectivo_app(cfg: dict) -> str:
    tema = cfg["tema_app"]
    if tema == "sistema":
        from .winapi import tema_sistema_apps
        return tema_sistema_apps()
    return tema


def tema_efectivo_barra(cfg: dict) -> str:
    tema = cfg["tema_barra"]
    if tema == "app":
        return tema_efectivo_app(cfg)
    if tema == "sistema":
        from .winapi import tema_sistema_barra_tareas
        return tema_sistema_barra_tareas()
    return tema                     # claro / oscuro / ninguno
