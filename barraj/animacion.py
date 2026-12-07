"""Curvas de las animaciones: brillo, preaviso, saltos y burbujas. Sin Tk ni Windows."""

import math

BRILLO_ATAQUE = 0.25                # s de encendido
BRILLO_MANTENER = 0.35              # s a plena intensidad
BRILLO_CAIDA = 1.6                  # s de apagado

# Avance por saltos: la duración crece con la raíz del tiempo acumulado, así
# un salto de 30 min dura más que uno de 5 min pero también corre más rápido.
SALTO_BASE_S = 0.6                  # duración de un salto de SALTO_REF_S
SALTO_REF_S = 300                   # 5 minutos acumulados
SALTO_MIN_S, SALTO_MAX_S = 0.25, 3.0
RESPIRACION_PERIODO = 0.9           # s por ciclo de "respiración" durante el preaviso
RESPIRACION_MINIMO = 0.65           # intensidad mínima de la respiración
AVISO_SEG_BASE = 4.0                # duración automática: base + por palabra
AVISO_SEG_PALABRA = 0.3
AVISO_SEG_MIN, AVISO_SEG_MAX = 5.0, 10.0


def envolvente_brillo(s: float, base: float = 0.0, mantener: float = BRILLO_MANTENER) -> float:
    """Intensidad de un pulso de brillo a los `s` segundos de dispararse."""
    if s < 0:
        return 0.0
    if s < BRILLO_ATAQUE:
        return base + (1.0 - base) * math.sin(math.pi / 2 * s / BRILLO_ATAQUE)
    s -= BRILLO_ATAQUE
    if s < mantener:
        return 1.0
    s -= mantener
    if s < BRILLO_CAIDA:
        return 0.5 * (1.0 + math.cos(math.pi * s / BRILLO_CAIDA))
    return 0.0


def respiracion(s: float, preaviso: float) -> float:
    """
    Factor que hace 'respirar' la cabeza blanca durante el preaviso, para que
    se note de reojo antes de que la barra salte. 1 fuera del preaviso.
    """
    if preaviso <= 0 or s <= BRILLO_ATAQUE or s >= preaviso:
        return 1.0
    fase = 2 * math.pi * (s - BRILLO_ATAQUE) / RESPIRACION_PERIODO
    medio = (1.0 + RESPIRACION_MINIMO) / 2
    return medio + (1.0 - medio) * math.cos(fase)


def duracion_aviso(texto: str, segundos_fijos: int = 0) -> float:
    """Automática: 4 s + 0,3 s por palabra, entre 5 y 10 s. O un valor fijo."""
    if segundos_fijos > 0:
        return float(segundos_fijos)
    palabras = len(texto.split())
    return max(AVISO_SEG_MIN, min(AVISO_SEG_MAX, AVISO_SEG_BASE + AVISO_SEG_PALABRA * palabras))


def escala_pop(t: float) -> float:
    """Escala de entrada con rebote: 0,8 -> 1,05 (al 60 %) -> 1,0."""
    if t >= 1.0:
        return 1.0
    if t <= 0.0:
        return 0.8
    if t < 0.6:
        return 0.8 + 0.25 * math.sin(math.pi / 2 * t / 0.6)
    return 1.05 - 0.05 * math.sin(math.pi / 2 * (t - 0.6) / 0.4)


def duracion_salto(acumulado_s: float) -> float:
    """Segundos que tarda la punta en soltar `acumulado_s` de avance retenido."""
    t = SALTO_BASE_S * math.sqrt(max(0.0, acumulado_s) / SALTO_REF_S)
    return max(SALTO_MIN_S, min(SALTO_MAX_S, t))


def suavizar_salida(u: float) -> float:
    """Ease-out cúbico: arranca rápido y frena al llegar."""
    u = max(0.0, min(1.0, u))
    return 1.0 - (1.0 - u) ** 3
