"""Degradados al azar, armónicos y legibles, y sus recetas. Sin Tk ni Windows."""

import math
import random

from .color import (
    Degradado, color_valido, contraste, distancia, hex_a_oklab, luminancia, oklch_a_hex, rgb_a_hex,
)

# Giro de cada color respecto al tono de la receta
ESQUEMAS = {
    "analogos": {2: (0, 45), 3: (0, 40, 80), 4: (0, 38, 76, 114)},
    "triadico": {2: (0, 120), 3: (0, 120, 240)},
    "dividido": {3: (150, 0, 210), 4: (150, 180, 0, 210)},
}
PRIMAVERA = (140, 200)              # verdes y turquesas: siempre el descanso

DISTANCIA_COLORES = 0.06            # entre los colores de un mismo degradado
DISTANCIA_MODOS = 0.08              # entre el de trabajo y el de descanso
CONTRASTE_BARRA = 1.8               # con la parte vacía de la barra

MUESTRAS = 13


def _rango_luz(fondo: str) -> tuple[float, float]:
    return (0.66, 0.80) if luminancia(fondo) < 0.18 else (0.54, 0.66)


def nueva_receta(azar: random.Random) -> dict:
    esquema = azar.choice(list(ESQUEMAS))
    return {
        "esquema": esquema,
        "tono": azar.randrange(360),
        "n": azar.choice(list(ESQUEMAS[esquema])),
        "luz": round(azar.random(), 2),             # 0..1 dentro de lo legible
        "croma": round(azar.uniform(0.11, 0.18), 3),
    }


def receta_valida(r) -> bool:
    def numero(clave, minimo, maximo) -> bool:
        v = r.get(clave)
        return isinstance(v, (int, float)) and not isinstance(v, bool) and minimo <= v <= maximo

    return (
        isinstance(r, dict) and isinstance(r.get("esquema"), str) and r["esquema"] in ESQUEMAS
        and isinstance(r.get("n"), int) and r["n"] in ESQUEMAS[r["esquema"]]
        and numero("tono", 0, 360) and numero("luz", 0, 1) and numero("croma", 0.02, 0.35)
    )


def muestras(colores) -> list[str]:
    degradado = Degradado(colores)
    return [rgb_a_hex(degradado.en(i / (MUESTRAS - 1))) for i in range(MUESTRAS)]


def _cocinar(r: dict, azar: random.Random, fondo: str, soltura: float) -> list[str]:
    """Un degradado nuevo del estilo de la receta. Con más soltura, más distinto."""
    bajo, alto = _rango_luz(fondo)
    tono = r["tono"] + azar.uniform(-18, 18) * soltura
    luz = bajo + (alto - bajo) * r["luz"]
    colores = []
    for giro in ESQUEMAS[r["esquema"]][r["n"]]:
        l = max(bajo, min(alto, luz + azar.uniform(-0.04, 0.04)))
        c = r["croma"] + azar.uniform(-0.015, 0.015)
        colores.append(oklch_a_hex(l, c, tono + giro + azar.uniform(-6, 6)))
    if azar.random() < 0.5:
        colores.reverse()
    return colores


def _sirve(colores: list[str], fondo: str) -> bool:
    return (
        all(distancia(a, b) >= DISTANCIA_COLORES
            for i, a in enumerate(colores) for b in colores[i + 1:])
        and all(contraste(c, fondo) >= CONTRASTE_BARRA for c in muestras(colores))
    )


def separacion(a: list[str], b: list[str]) -> float:
    """Lo cerca que llegan a estar dos degradados en cualquier punto."""
    en_b = [hex_a_oklab(c) for c in muestras(b)]
    return min(math.dist(x, y) for x in map(hex_a_oklab, muestras(a)) for y in en_b)


def descanso_para(trabajo: list[str], azar: random.Random, fondo: str) -> list[str]:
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
    mejor, lejos = None, -1.0
    for l in (luz, *luces):
        for h in tonos:
            colores = [oklch_a_hex(l, 0.14, h), oklch_a_hex(min(0.96, l + 0.03), 0.12, h + 30)]
            if any(contraste(c, fondo) < CONTRASTE_BARRA for c in muestras(colores)):
                continue
            d = separacion(trabajo, colores)
            if d >= DISTANCIA_MODOS:
                return colores
            if d > lejos:
                mejor, lejos = colores, d
    return mejor or [oklch_a_hex(0.9, 0.12, 150), oklch_a_hex(0.9, 0.1, 185)]


def azar_valido(a) -> bool:
    return (
        isinstance(a, dict) and receta_valida(a.get("receta"))
        and all(
            isinstance(a.get(m), list) and 2 <= len(a[m]) <= 5 and all(color_valido(c, "") for c in a[m])
            for m in ("trabajo", "descanso")
        )
    )


def estilo_del_dia(estilo: dict, azar: dict | None, modo: str) -> dict:
    """El estilo configurado, con los colores al azar de hoy si los hay."""
    if not azar:
        return estilo
    tipo = "degradado" if estilo["tipo"] == "plano" else estilo["tipo"]
    return {"tipo": tipo, "colores": azar[modo]}


def generar(fondo: str, favoritos=(), azar: random.Random | None = None) -> dict:
    """
    Colores de trabajo y de descanso para una jornada. Con favoritos, parte de
    una de esas recetas; si no, de una nueva.
    """
    azar = azar or random.Random()
    for _ in range(200):
        receta = dict(azar.choice(favoritos)) if favoritos else nueva_receta(azar)
        trabajo = _cocinar(receta, azar, fondo, 1.0 if favoritos else 0.0)
        if not _sirve(trabajo, fondo):
            continue
        descanso = descanso_para(trabajo, azar, fondo)
        if separacion(trabajo, descanso) >= DISTANCIA_MODOS:
            return {"trabajo": trabajo, "descanso": descanso, "receta": receta}
    if favoritos:                           # recetas imposibles: editadas a mano
        return generar(fondo, (), azar)
    trabajo = [oklch_a_hex(0.6, 0.16, 260), oklch_a_hex(0.6, 0.16, 310)]
    return {
        "trabajo": trabajo, "descanso": descanso_para(trabajo, azar, fondo),
        "receta": {"esquema": "analogos", "tono": 260, "n": 2, "luz": 0.5, "croma": 0.16},
    }
