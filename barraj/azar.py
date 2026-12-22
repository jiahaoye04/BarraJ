"""Degradados al azar, sin arcoíris y legibles, y sus recetas. Sin Tk ni Windows."""

import math
import random

from .color import (
    Degradado, color_valido, contraste, degradado_de, distancia, hex_a_oklab, hex_a_oklch,
    luminancia, oklch_a_hex, reparto_valido, rgb_a_hex,
)

# Cuánto se separa el segundo tono del de la receta, en grados y hacia cualquier lado:
#   tono    un solo color, de más oscuro a más claro
#   vecinos de un color al de al lado: azul -> violeta
#   acento  un color dominante y un toque de otro en un extremo
ESQUEMAS = {"tono": (8, 20), "vecinos": (35, 60), "acento": (110, 180)}
CROMA = (0.16, 0.23)
PRIMAVERA = (140, 200)              # verdes y turquesas: siempre el descanso

DISTANCIA_EXTREMOS = 0.13           # entre el primer color y el último
DISTANCIA_MODOS = 0.08              # entre el de trabajo y el de descanso
CONTRASTE_BARRA = 1.8               # con la parte vacía de la barra
CROMA_MINIMO = 0.085                # apagado: se pide más, pero hay tonos (cian oscuro) en los que no cabe
TONOS_MARRONES = (30, 118)          # naranjas y amarillos: con poca luz son marrones

# De dónde sale el tono de una receta: su color más oscuro nunca cae en los marrones. Con
# seis sextantes iguales, el de 60 a 120 solo daba el mismo oliva, uno de cada diez días.
TRAMOS_TONO = ((0, 30), (118, 150), (150, 205), (205, 255), (255, 305), (305, 360))

MUESTRAS = 13
MUESTRAS_MEZCLA = 41                # más, porque un cruce puede ser estrecho
INTENTOS = 40                       # con cada tramo de tono o cada favorito


def _oscuro(fondo: str) -> bool:
    return luminancia(fondo) < 0.18


def _rango_luz(fondo: str) -> tuple[float, float]:
    """La del descanso."""
    return (0.66, 0.80) if _oscuro(fondo) else (0.54, 0.66)


# ------------------------------------------------------------------- recetas
def nueva_receta(azar: random.Random, tramo: tuple[int, int] | None = None) -> dict:
    esquema = azar.choice(list(ESQUEMAS))
    return {
        "esquema": esquema,
        "tono": round(azar.uniform(*(tramo or azar.choice(TRAMOS_TONO))), 1),
        "giro": azar.choice((-1, 1)) * round(azar.uniform(*ESQUEMAS[esquema])),
        "croma": round(azar.uniform(*CROMA), 3),
    }


def _numero(v, minimo: float, maximo: float) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool) and minimo <= v <= maximo


def receta_valida(r) -> bool:
    if not isinstance(r, dict) or not isinstance(r.get("esquema"), str) or r["esquema"] not in ESQUEMAS:
        return False
    bajo, alto = ESQUEMAS[r["esquema"]]
    giro = r.get("giro")
    return (
        _numero(r.get("tono"), 0, 360) and _numero(r.get("croma"), *CROMA)
        and (_numero(giro, bajo, alto) or _numero(giro, -alto, -bajo))
    )


# Hasta la 4.0 -> esquema y giro que más se le parecen
_ESQUEMAS_4_0 = {"analogos": ("vecinos", 45), "triadico": ("acento", 120), "dividido": ("acento", 150)}


def leer_receta(r) -> dict | None:
    """
    Una receta guardada, ya en el formato de ahora, o None si no vale. Las de la 4.0 se
    convierten siempre igual y conservan su tono: así no se pierde ningún favorito.
    """
    if receta_valida(r):
        return dict(r)
    if not isinstance(r, dict) or not isinstance(r.get("esquema"), str) or r["esquema"] not in _ESQUEMAS_4_0:
        return None
    if not _numero(r.get("tono"), 0, 360):
        return None
    esquema, giro = _ESQUEMAS_4_0[r["esquema"]]
    croma = r.get("croma") if _numero(r.get("croma"), 0, 1) else CROMA[0]
    return {
        "esquema": esquema, "tono": r["tono"], "giro": giro,
        "croma": max(CROMA[0], min(CROMA[1], croma)),
    }


def _variar(r: dict, azar: random.Random) -> dict:
    """Otra receta de la misma familia: cada jornada, un favorito da colores distintos."""
    bajo, alto = ESQUEMAS[r["esquema"]]
    giro = max(bajo, min(alto, abs(r["giro"]) + azar.uniform(-6, 6)))
    return {
        **r,
        "tono": r["tono"] + azar.uniform(-18, 18),
        "giro": math.copysign(giro, r["giro"]),
        "croma": max(CROMA[0], min(CROMA[1], r["croma"] + azar.uniform(-0.015, 0.015))),
    }


# --------------------------------------------------------------- degradados
def _cocinar(r: dict, fondo: str, invertir: bool) -> dict:
    """Los colores de la receta sobre ese fondo, y el reparto con el que se mezclan."""
    bajo, alto = (0.60, 0.86) if _oscuro(fondo) else (0.42, 0.66)
    c, h, giro = r["croma"], r["tono"], r["giro"]
    if r["esquema"] == "tono":
        colores = [(bajo + 0.02, c, h), (alto - 0.02, c * 0.75, h + giro)]
        pesos, cruces = [1, 1], [0.8]
    elif r["esquema"] == "vecinos":
        colores = [(bajo + 0.03, c, h), (alto - 0.04, c * 0.9, h + giro)]
        pesos, cruces = [1, 1], [0.6]
    else:
        casi_igual = h + math.copysign(12, giro)
        colores = [(bajo + 0.05, c, h), (alto - 0.10, c * 0.9, casi_igual), (alto - 0.02, c, h + giro)]
        pesos, cruces = [1, 1, 0.9], [0.6, 0.11]
    if invertir:
        colores, pesos, cruces = colores[::-1], pesos[::-1], cruces[::-1]
    return {
        "colores": [oklch_a_hex(*x) for x in colores], "reparto": {"pesos": pesos, "cruces": cruces},
    }


def muestras(estilo: dict) -> list[str]:
    n = MUESTRAS_MEZCLA if estilo.get("reparto") else MUESTRAS
    degradados = [degradado_de(estilo)]
    if estilo.get("reparto") and len(estilo["colores"]) > 2:
        degradados.append(degradado_de(estilo, ciclico=True))   # «En movimiento» cruza del último al primero
    return [rgb_a_hex(d.en(i / (n - 1))) for d in degradados for i in range(n)]


def _apagado_o_marron(colores: list[str], fondo: str) -> bool:
    luz_minima = 0.72 if _oscuro(fondo) else 0.58
    for l, c, h in map(hex_a_oklch, colores):
        if c < CROMA_MINIMO or (TONOS_MARRONES[0] <= h <= TONOS_MARRONES[1] and l < luz_minima):
            return True
    return False


def _se_distingue(trabajo: dict, fondo: str) -> bool:
    colores = trabajo["colores"]
    return distancia(colores[0], colores[-1]) >= DISTANCIA_EXTREMOS and all(
        contraste(c, fondo) >= CONTRASTE_BARRA for c in muestras(trabajo)
    )


def separacion(a: dict, b: dict) -> float:
    """Lo cerca que llegan a estar dos degradados en cualquier punto."""
    return _separacion(_puntos(a), _puntos(b))


def _puntos(estilo: dict) -> list[tuple[float, float, float]]:
    return [hex_a_oklab(c) for c in dict.fromkeys(muestras(estilo))]


def _separacion(a: list, b: list) -> float:
    return min(math.dist(x, y) for x in a for y in b)


def descanso_para(trabajo: dict, azar: random.Random, fondo: str) -> list[str]:
    """
    Dos colores de la familia primavera, lejos del degradado de trabajo. Si el
    de trabajo también es verde, cambia de luminosidad y gira hasta separarse.
    """
    bajo, alto = _rango_luz(fondo)
    luz = azar.uniform(bajo + 0.04, alto)
    inicio, fin = PRIMAVERA
    tonos = list(range(inicio, fin - 29, 10))
    azar.shuffle(tonos)
    luces = sorted((l / 100 for l in range(36, 95, 3)), key=lambda l: abs(l - luz))
    puntos = _puntos(trabajo)
    mejor, lejos = None, -1.0
    for l in (luz, *luces):
        for h in tonos:
            colores = [oklch_a_hex(l, 0.14, h), oklch_a_hex(min(0.96, l + 0.03), 0.12, h + 30)]
            if any(contraste(c, fondo) < CONTRASTE_BARRA for c in muestras({"colores": colores})):
                continue
            d = _separacion(puntos, _puntos({"colores": colores}))
            if d >= DISTANCIA_MODOS:
                return colores
            if d > lejos:
                mejor, lejos = colores, d
    return mejor or [oklch_a_hex(0.9, 0.12, 150), oklch_a_hex(0.9, 0.1, 185)]


# -------------------------------------------------------------- los de hoy
def leer_azar(a) -> dict | None:
    """
    Los colores de hoy guardados, o None si no valen. Los de la 4.0 no llevan reparto: se
    quedan como están y se siguen pintando igual hasta que se cambien.
    """
    if not isinstance(a, dict):
        return None
    receta = leer_receta(a.get("receta"))
    for modo in ("trabajo", "descanso"):
        colores = a.get(modo)
        if not (isinstance(colores, list) and 2 <= len(colores) <= 5
                and all(color_valido(c, "") for c in colores)):
            return None
    if receta is None or ("reparto" in a and not reparto_valido(a["reparto"], len(a["trabajo"]))):
        return None
    return {**a, "receta": receta}


def estilo_del_dia(estilo: dict, azar: dict | None, modo: str) -> dict:
    """El estilo configurado, con los colores al azar de hoy si los hay."""
    if not azar:
        return estilo
    del_dia = {"tipo": "degradado" if estilo["tipo"] == "plano" else estilo["tipo"], "colores": azar[modo]}
    if modo == "trabajo" and azar.get("reparto"):
        del_dia["reparto"] = azar["reparto"]
    return del_dia


def _probar(receta: dict, guardar: dict, fondo: str, azar: random.Random, exigente: bool) -> dict | None:
    trabajo = _cocinar(receta, fondo, azar.random() < 0.5)
    if exigente and _apagado_o_marron(trabajo["colores"], fondo):
        return None
    if not _se_distingue(trabajo, fondo):
        return None
    descanso = descanso_para(trabajo, azar, fondo)
    if separacion(trabajo, {"colores": descanso}) < DISTANCIA_MODOS:
        return None
    return {
        "trabajo": trabajo["colores"], "descanso": descanso, "reparto": trabajo["reparto"],
        "receta": guardar,
    }


def _de_favoritos(fondo: str, favoritos, azar: random.Random) -> dict | None:
    """
    Se elige uno y se insiste en él: si se sortease en cada intento, los difíciles no
    saldrían nunca. Si sobre este fondo solo da marrones, se acepta: es el que se guardó.
    """
    for favorito in azar.sample(list(favoritos), len(favoritos)):
        for i in range(2 * INTENTOS):
            hoy = _probar(_variar(favorito, azar), dict(favorito), fondo, azar, exigente=i < INTENTOS)
            if hoy:
                return hoy
    return None


def _nuevos(fondo: str, azar: random.Random) -> dict | None:
    """Se sortea un tramo de tono y se insiste en él: si no, ganarían los tonos fáciles."""
    for tramo in azar.sample(TRAMOS_TONO, len(TRAMOS_TONO)):
        for _ in range(INTENTOS):
            receta = nueva_receta(azar, tramo)
            hoy = _probar(receta, receta, fondo, azar, exigente=True)
            if hoy:
                return hoy
    return None


def generar(fondo: str, favoritos=(), azar: random.Random | None = None) -> dict:
    """
    Colores de trabajo y de descanso para una jornada. Con favoritos, parte de
    una de esas recetas; si no, de una nueva.
    """
    azar = azar or random.Random()
    hoy = _de_favoritos(fondo, favoritos, azar) or _nuevos(fondo, azar)
    if hoy:
        return hoy
    receta = {"esquema": "vecinos", "tono": 260, "giro": 50, "croma": 0.16}
    trabajo = _cocinar(receta, fondo, False)
    return {
        "trabajo": trabajo["colores"], "descanso": descanso_para(trabajo, azar, fondo),
        "reparto": trabajo["reparto"], "receta": receta,
    }
