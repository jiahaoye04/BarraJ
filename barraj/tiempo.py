"""Horas, tramos y progreso de la jornada. Sin Tk ni Windows."""

from datetime import datetime, timedelta

# Progreso: "real" = ritmo constante; "curva" = primeras horas lentas.
CURVAS = {"Lineal": 1.0, "Suave": 1.35, "Media": 1.7, "Fuerte": 2.3}
ORDEN_CURVAS = ["Lineal", "Suave", "Media", "Fuerte"]
CURVA_INTENSIDAD_DEF = 1.7


def parsear_hhmm(texto: str) -> tuple[int, int]:
    """Acepta '9', '9:30', '9.30' o '9,30'. Un número suelto son horas en punto."""
    limpio = texto.strip().replace(".", ":").replace(",", ":")
    if not limpio:
        raise ValueError("vacío")
    partes = limpio.split(":")
    if len(partes) == 1:
        return int(partes[0]), 0
    if len(partes) == 2:
        horas, minutos = partes
        return int(horas), int(minutos or 0)
    raise ValueError("formato no válido")


def minutos_hhmm(texto: str) -> int:
    h, m = parsear_hhmm(texto)
    if h < 0 or m < 0 or m >= 60:
        raise ValueError("fuera de rango")
    return h * 60 + m


def formatear_hhmm(minutos: int) -> str:
    return f"{minutos // 60}:{minutos % 60:02d}"


def formatear_duracion(segundos: float) -> str:
    segundos = max(0, int(segundos))
    horas, resto = divmod(segundos, 3600)
    return f"{horas}h {resto // 60:02d}m"


def formatear_corto(segundos: float) -> str:
    """'23 min' o '1 h 05 min', para mensajes legibles."""
    minutos = max(0, int(round(segundos / 60)))
    if minutos < 60:
        return f"{minutos} min"
    h, m = divmod(minutos, 60)
    return f"{h} h" if m == 0 else f"{h} h {m:02d} min"


def clave_hito(hito: dict) -> str:
    return f"{hito['tipo']}|{hito['valor'].strip()}"


def valor_hito_valido(tipo: str, valor: str) -> bool:
    try:
        if tipo == "porcentaje":
            v = float(valor.replace(",", ".").replace("%", "").strip())
            return 0 < v <= 100
        return minutos_hhmm(valor) > 0
    except ValueError:
        return False


def curva_recomendada(duracion_min: int) -> str:
    horas = duracion_min / 60.0
    if horas <= 6:
        return "Suave"
    if horas <= 9:
        return "Media"
    return "Fuerte"


def normalizar_tramos(tramos: list) -> list:
    """Ordena y fusiona tramos consecutivos del mismo modo."""
    resultado = []
    for desde, modo in sorted(tramos, key=lambda t: t[0]):
        if resultado and resultado[-1][1] == modo:
            continue
        resultado.append((desde, modo))
    return resultado


# --------------------------------------------------------------------------
# Progreso. Los tramos son [(desde, modo), ...] en orden cronológico; el
# descanso no consume jornada: alarga el total.
# --------------------------------------------------------------------------
def exponente(progreso: str, curva: str | None) -> float:
    if progreso != "curva":
        return 1.0
    return CURVAS.get(curva, CURVA_INTENSIDAD_DEF)


def descanso_acumulado(tramos: list, momento: datetime) -> float:
    total = 0.0
    for i, (desde, modo) in enumerate(tramos):
        if modo != "descanso":
            continue
        hasta = tramos[i + 1][0] if i + 1 < len(tramos) else momento
        total += max(0.0, (min(hasta, momento) - desde).total_seconds())
    return total


def trabajado(inicio: datetime, tramos: list, momento: datetime) -> float:
    return (momento - inicio).total_seconds() - descanso_acumulado(tramos, momento)


def posicion(inicio: datetime, momento: datetime, total: float, exp: float, ancho: int) -> int:
    """Píxel de la barra que corresponde a `momento`, con la curva aplicada."""
    f = 0.0
    if total > 0:
        f = max(0.0, min(1.0, (momento - inicio).total_seconds() / total))
    return int(round((f if exp == 1.0 else f ** exp) * ancho))


def instante_con_trabajo(tramos: list, segundos: float, ahora: datetime) -> datetime:
    """Instante en que el trabajo acumulado llega a `segundos`."""
    acumulado = 0.0
    for i, (desde, modo) in enumerate(tramos):
        ultimo = i + 1 >= len(tramos)
        if modo != "trabajo":
            continue
        if ultimo:
            return desde + timedelta(seconds=segundos - acumulado)
        duracion = (tramos[i + 1][0] - desde).total_seconds()
        if acumulado + duracion >= segundos:
            return desde + timedelta(seconds=segundos - acumulado)
        acumulado += duracion
    # Ahora mismo en descanso: el trabajo pendiente empezaría ya.
    return ahora + timedelta(seconds=segundos - acumulado)


def calcular_segmentos(
    inicio: datetime, tramos: list, objetivo: float, exp: float, ancho: int, ahora: datetime,
) -> tuple[list[tuple[int, int, str]], int]:
    """([(x0, x1, modo), ...], píxel de la punta) según el tiempo real."""
    total = objetivo + descanso_acumulado(tramos, ahora)
    punta = posicion(inicio, ahora, total, exp, ancho)
    segmentos = []
    for i, (desde, modo) in enumerate(tramos):
        hasta = tramos[i + 1][0] if i + 1 < len(tramos) else ahora
        x0 = min(posicion(inicio, desde, total, exp, ancho), punta)
        x1 = min(posicion(inicio, min(hasta, ahora), total, exp, ancho), punta)
        if x1 > x0:
            segmentos.append((x0, x1, modo))
    if segmentos and segmentos[-1][1] < punta:
        x0, _, modo = segmentos[-1]
        segmentos[-1] = (x0, punta, modo)
    return segmentos, punta


def calcular_marcas(
    inicio: datetime, tramos: list, objetivo: float, exp: float, ancho: int, ahora: datetime,
) -> list[int]:
    """Un píxel por cada hora de trabajo completada dentro de la jornada."""
    total = objetivo + descanso_acumulado(tramos, ahora)
    marcas = []
    for k in range(1, int(objetivo // 3600) + 1):
        if k * 3600 >= objetivo:
            break
        instante = instante_con_trabajo(tramos, k * 3600, ahora)
        marcas.append(posicion(inicio, instante, total, exp, ancho))
    return marcas


def en_recta_final(restante: float, minutos: int) -> bool:
    """Últimos minutos de la jornada: se avanza de forma continua."""
    return minutos > 0 and restante <= minutos * 60


def hito_cumplido(hito: dict, trabajado_s: float, objetivo: float) -> bool:
    try:
        if hito["tipo"] == "porcentaje":
            v = float(hito["valor"].replace(",", ".").replace("%", "").strip())
            return objetivo > 0 and trabajado_s / objetivo * 100 >= v
        v = minutos_hhmm(hito["valor"]) * 60
    except ValueError:
        return False
    if hito["tipo"] == "trabajado":
        return trabajado_s >= v
    return objetivo > v and objetivo - trabajado_s <= v         # restante


# --------------------------------------------------------------------------
# Día nuevo sin cerrar la aplicación (equipo suspendido por la noche)
# --------------------------------------------------------------------------
PAUSA_NOCHE = timedelta(hours=3)            # sin tocar el equipo: ha habido noche de por medio
HORA_MINIMA_AUTO = 5                        # antes de las 5:00 no se empieza un día sin pedirlo
MARGEN_SESION = timedelta(minutes=15)       # la hora de inicio de sesión vale si es reciente


def ha_pasado_la_noche(dia, ahora: datetime, ultima_actividad: datetime) -> bool:
    """
    True si ya es otro día y hubo una pausa larga. Sin la pausa, quien trabaja
    pasada la medianoche perdería su jornada a las 00:00.
    """
    return ahora.date() != dia and ahora - ultima_actividad >= PAUSA_NOCHE


def hora_de_empezar(ahora: datetime, sesion: datetime | None) -> datetime:
    """
    Hora de inicio propuesta: la de inicio de sesión si acaba de iniciarse; si
    no (al reanudar, o tras un reinicio nocturno por actualizaciones), ahora.
    """
    if sesion and timedelta(0) <= ahora - sesion <= MARGEN_SESION and sesion.date() == ahora.date():
        ahora = sesion
    return ahora.replace(second=0, microsecond=0)


def con_margen(hora: datetime, minutos: int) -> datetime:
    """La hora de fichar: un rato antes de estar en el PC, pero nunca el día anterior."""
    return max(hora - timedelta(minutes=minutos), hora.replace(hour=0, minute=0, second=0, microsecond=0))
