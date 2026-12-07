"""
Temas y paletas como datos. Sin Tk ni Windows.

Cada tema es un JSON de `temas/`: unas semillas de las que se generan todos sus
colores, los colores por nombre de token, o las dos cosas. Los usa tkinter ahora
y servirán tal cual como variables CSS más adelante.
"""

import json
import os

from .color import color_valido, estilo_para_tema
from .generador import colores_burbuja, generar_tokens, paleta_sugerida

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


def leer_tema(ruta: str) -> dict:
    """
    {"base", "tokens", "paleta"} de un tema. Los colores salen de sus semillas
    y los que traiga escritos mandan. ValueError si falta alguno o no vale.
    """
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    tokens = {}
    if "semillas" in datos:
        datos["semillas"]["base"] = datos["base"]
        tokens = generar_tokens(datos["semillas"])
    tokens.update(datos.get("tokens", {}))
    malos = [t for t in TOKENS if not color_valido(tokens.get(t), "")]
    if malos:
        raise ValueError(f"{os.path.basename(ruta)}: tokens que faltan o no valen: {', '.join(malos)}")
    tokens = {t: tokens[t].lower() for t in TOKENS}
    return {
        "base": datos["base"], "tokens": tokens,
        "paleta": datos.get("paleta") or paleta_sugerida(datos["semillas"], tokens["barra_fondo"]),
    }


def _cargar_temas() -> dict[str, dict]:
    return {
        nombre[:-5]: leer_tema(os.path.join(CARPETA_TEMAS, nombre))
        for nombre in sorted(os.listdir(CARPETA_TEMAS)) if nombre.endswith(".json")
    }


def _cargar_paletas() -> dict[str, tuple[str, ...]]:
    with open(RUTA_PALETAS, encoding="utf-8") as f:
        return {p["id"]: tuple(p["colores"]) for p in json.load(f)["paletas"]}


_DATOS = _cargar_temas()
TEMAS = {nombre: d["tokens"] for nombre, d in _DATOS.items()}      # id -> tokens
PALETAS = _cargar_paletas()                                        # id -> colores


def usar_tema_propio(semillas: dict) -> None:
    """Genera «propio» a partir de sus semillas, si han cambiado."""
    if _DATOS.get("propio", {}).get("semillas") == semillas:
        return
    tokens = generar_tokens(semillas)
    _DATOS["propio"] = {
        "base": semillas["base"], "tokens": tokens, "semillas": dict(semillas),
        "paleta": paleta_sugerida(semillas, tokens["barra_fondo"]),
    }
    TEMAS["propio"] = tokens


def base_tema(tema: str) -> str:
    """«claro» u «oscuro». La barra «sin tema» no es ni una cosa ni la otra."""
    return tema if tema == "ninguno" else _DATOS[tema]["base"]


def paleta_tema(tema: str) -> dict[str, list[str]]:
    return _DATOS[tema]["paleta"]


def estilo_en_tema(estilo: dict, tema: str, atenuacion: int) -> dict:
    return estilo_para_tema(estilo, base_tema(tema), atenuacion)


def fondo_barra(tema: str) -> str:
    """Fondo de la parte vacía de la barra. «ninguno» usa el del tema oscuro."""
    return TEMAS["oscuro" if tema == "ninguno" else tema]["barra_fondo"]


def tema_efectivo_app(cfg: dict) -> str:
    tema = cfg["tema_app"]
    if tema == "propio":
        usar_tema_propio(cfg["tema_propio"])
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


def tokens_burbuja(cfg: dict, tema: str, color_modo: str) -> dict[str, str]:
    """Colores de la burbuja: los del tema, los del modo actual o uno elegido."""
    if cfg["burbuja_color"] == "modo":
        return colores_burbuja(color_modo)
    if cfg["burbuja_color"] == "propio":
        return colores_burbuja(cfg["burbuja_fondo"])
    return TEMAS[tema]
