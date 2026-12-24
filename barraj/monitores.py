"""En qué monitores va la barra y qué parte de la jornada toca a cada uno. Sin Tk ni Windows."""

import math
from typing import NamedTuple

MODOS_MONITOR = ("fijo", "raton", "cadena")
ESPERA_RATON_S = 1.0                # en «siguiendo al ratón», lo que debe quedarse en la pantalla
Rect = tuple[int, int, int, int]    # izquierda, arriba, derecha, abajo, en píxeles físicos


class Monitor(NamedTuple):
    nombre: str                     # \\.\DISPLAY1
    limites: Rect
    trabajo: Rect                   # sin la barra de tareas
    dpi: int = 96
    principal: bool = False

    @property
    def ancho(self) -> int:
        return self.trabajo[2] - self.trabajo[0]

    @property
    def escala(self) -> float:
        return self.dpi / 96

    def contiene(self, x: int, y: int) -> bool:
        izq, arriba, der, abajo = self.limites
        return izq <= x < der and arriba <= y < abajo


def ficha(monitor: Monitor) -> dict:
    """Cómo se guarda un monitor: nombre de dispositivo y resolución."""
    izq, arriba, der, abajo = monitor.limites
    return {"nombre": monitor.nombre, "ancho": der - izq, "alto": abajo - arriba}


def ficha_valida(valor) -> dict | None:
    if not isinstance(valor, dict) or not isinstance(valor.get("nombre"), str):
        return None
    medidas = [valor.get("ancho"), valor.get("alto")]
    if not all(type(m) is int and m > 0 for m in medidas):
        return None
    return {"nombre": valor["nombre"], "ancho": medidas[0], "alto": medidas[1]}


def ordenados(monitores: list[Monitor]) -> list[Monitor]:
    """De izquierda a derecha; si están uno sobre otro, de arriba abajo."""
    return sorted(monitores, key=lambda m: m.limites[:2])


def principal(monitores: list[Monitor]) -> Monitor:
    return next((m for m in monitores if m.principal), monitores[0])


def buscar(monitores: list[Monitor], guardado: dict | None) -> Monitor | None:
    return next((m for m in monitores if ficha(m) == guardado), None)


def bajo_cursor(monitores: list[Monitor], x: int, y: int) -> Monitor | None:
    return next((m for m in monitores if m.contiene(x, y)), None)


def elegir(monitores: list[Monitor], cfg: dict, seguido: str | None = None) -> list[Monitor]:
    """
    Los monitores que llevan barra, en orden. Los elegidos que no estén
    conectados se saltan; si no queda ninguno, el principal. `seguido` es el
    nombre del monitor en el que está la barra cuando sigue al ratón.
    """
    modo = cfg["monitor_modo"]
    if modo == "raton":
        elegidos = [m for m in monitores if m.nombre == seguido]
    elif modo == "cadena":
        if not cfg["monitores_cadena"]:
            return ordenados(monitores)
        elegidos = [m for m in (buscar(monitores, f) for f in cfg["monitores_cadena"]) if m]
    else:
        elegidos = [m for m in [buscar(monitores, cfg["monitor_fijo"])] if m]
    return elegidos or [principal(monitores)]


def ancho_total(elegidos: list[Monitor]) -> int:
    """
    Ancho de la barra entera. A cada monitor le toca la misma parte aunque
    midan distinto, así que todos cuentan como el más ancho.
    """
    return len(elegidos) * max(m.ancho for m in elegidos)


def redondear(valor: float) -> int:
    return math.floor(valor + 0.5)


def alto_px(altura: float, monitor: Monitor) -> int:
    """Altura configurada (a 96 ppp) en los píxeles de ese monitor."""
    return redondear(altura * monitor.escala)


def donde_cae(punta: float, total: int, anchos: list[int]) -> tuple[int, float]:
    """(monitor, píxel dentro de él) del último píxel pintado de la barra entera."""
    parte = total / len(anchos)
    punta = max(0.0, min(total - 0.5, punta - 0.5))
    indice = min(len(anchos) - 1, int(punta // parte))
    return indice, (punta - indice * parte) * anchos[indice] / parte


def colocar_junto(ancla: Rect, tamano: tuple[int, int], trabajo: Rect, hueco: int, suelo: int = 0) -> tuple[int, int]:
    """
    Esquina de una ventana junto a un icono de la bandeja, sin salirse del área de trabajo,
    esté la barra de tareas en el lado que esté. `suelo` es lo que ocupa BarraJ abajo.
    """
    izq, arriba, der, abajo = trabajo
    abajo -= suelo
    a_izq, a_arriba, a_der, a_abajo = ancla
    ancho, alto = tamano
    cx, cy = (a_izq + a_der) / 2, (a_arriba + a_abajo) / 2
    x, y = cx - ancho / 2, cy - alto / 2
    if cx < izq:                            # barra de tareas a la izquierda
        x = izq + hueco
    elif cx >= der:                         # a la derecha
        x = der - ancho - hueco
    elif a_arriba - hueco - alto >= arriba or cy >= abajo:  # abajo, o en el desplegable
        y = a_arriba - hueco - alto
    else:                                   # arriba
        y = a_abajo + hueco
    x = max(izq + hueco, min(der - ancho - hueco, x))
    y = min(abajo - alto - hueco, max(arriba + hueco, y))   # si no cabe, que lo de abajo se vea
    return redondear(x), redondear(y)


class SeguidorRaton:
    """Decide cuándo pasa la barra a la pantalla del cursor: tras quedarse un rato en ella."""

    def __init__(self, espera: float = ESPERA_RATON_S) -> None:
        self.espera = espera
        self._candidato: str | None = None
        self._desde = 0.0

    def mirar(self, actual: str, cursor: str | None, ahora: float) -> str | None:
        """Nombre del monitor al que hay que pasar, o None."""
        if cursor is None or cursor == actual:
            self._candidato = None
            return None
        if cursor != self._candidato:
            self._candidato, self._desde = cursor, ahora
            return None
        if ahora - self._desde < self.espera:
            return None
        self._candidato = None
        return cursor
