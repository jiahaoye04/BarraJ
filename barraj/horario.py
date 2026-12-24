"""
Cuánto se trabaja cada día: el horario semanal, las fechas que se salen de él y lo que
propone la jornada de hoy. Sin Tk ni Windows.

`cfg["horario"]` son los minutos de lunes a domingo; 0 es que no se trabaja.
`cfg["excepciones"]` son fechas sueltas: {"2026-12-24": 300}; con 0, un festivo.
"""

from datetime import date, timedelta

from .tiempo import minutos_hhmm

DIA_MIN = 24 * 60
DURACION_DE_RESERVA = 510           # 8:30, si no hay ni un día con horas del que copiar
HORARIO_DEF = [DURACION_DE_RESERVA] * 5 + [0, 0]
EXCEPCIONES_MAX = 200
CADUCAN = timedelta(days=60)        # las excepciones ya pasadas se borran solas
MIRAR_ATRAS = 60                    # días en los que se busca el último con horas


def entre_semana(minutos: int) -> list[int]:
    return [minutos] * 5 + [0, 0]


def _minutos(valor) -> int | None:
    """Un número de minutos que valga, o None."""
    return valor if type(valor) is int and 0 <= valor <= DIA_MIN else None


def horario_valido(valor) -> list[int] | None:
    if not isinstance(valor, list) or len(valor) != 7:
        return None
    minutos = [_minutos(m) for m in valor]
    return None if None in minutos else minutos


def _fecha_del_fichero(texto: str) -> date:
    """«2026-12-24» o, si se ha escrito a mano como en la página, «24/12/2026»."""
    if texto.count("/") == 2:
        return leer_fecha(texto, date.min)      # con año, el día de hoy da igual
    return date.fromisoformat(texto)


def excepciones_validas(valor) -> dict[str, int] | None:
    """Las que se entienden, por orden de fecha. None si ni siquiera es un diccionario."""
    if not isinstance(valor, dict):
        return None
    validas = {}
    for fecha, minutos in valor.items():
        try:
            fecha = _fecha_del_fichero(fecha).isoformat()
            minutos = leer_horas(minutos) if isinstance(minutos, str) else minutos
        except (TypeError, ValueError):
            continue
        if _minutos(minutos) is not None:
            validas[fecha] = minutos
    return dict(sorted(validas.items())[-EXCEPCIONES_MAX:])


def sin_caducadas(excepciones: dict[str, int], hoy: date) -> dict[str, int]:
    limite = (hoy - CADUCAN).isoformat()
    return {f: m for f, m in excepciones.items() if f >= limite}


# ------------------------------------------------------------------ consultas
def minutos_de(cfg: dict, dia: date) -> int:
    """Lo que toca trabajar ese día. 0 = no se trabaja."""
    return cfg["excepciones"].get(dia.isoformat(), cfg["horario"][dia.weekday()])


def duracion_propuesta(cfg: dict, dia: date) -> int:
    """La de su día o, si no tiene horas, la del último día que las tuvo."""
    for atras in range(MIRAR_ATRAS):
        minutos = minutos_de(cfg, dia - timedelta(days=atras))
        if minutos:
            return minutos
    return DURACION_DE_RESERVA


def duraciones_para_hoy(cfg: dict, actual: int) -> list[int]:
    """Las que ofrece la bandeja: unas redondas, las del horario y la que hay puesta."""
    return sorted({*range(4 * 60, 9 * 60, 60), *filter(None, cfg["horario"]), actual})


PASO_MIN = 30                       # de «Hoy trabajo» en el panel


def otra_duracion(actual: int, sentido: int, trabajado: float) -> int | None:
    """
    La media hora siguiente (sentido 1) o la anterior (-1). None si no la hay: bajar de lo ya
    trabajado acabaría la jornada de golpe, y para eso está Terminar.
    """
    if sentido > 0:
        nueva = (actual // PASO_MIN + 1) * PASO_MIN
        return nueva if nueva <= DIA_MIN else None
    nueva = (-(-actual // PASO_MIN) - 1) * PASO_MIN
    return nueva if nueva > max(0, trabajado) else None


# --------------------------------------------------------------------- textos
def leer_horas(texto: str) -> int:
    """Minutos de «8:30»; vacío es 0. ValueError si no vale."""
    if not texto.strip():
        return 0
    minutos = minutos_hhmm(texto)
    if minutos > DIA_MIN:
        raise ValueError("más de un día")
    return minutos


def leer_fecha(texto: str, hoy: date, atras: timedelta = CADUCAN) -> date:
    """
    «24/12» o «24/12/2026». Sin año, la próxima vez que caiga, o la última si no hace
    más de `atras` (lo que tardan en borrarse). ValueError si no es una fecha.
    """
    partes = [int(p) for p in texto.strip().replace("-", "/").replace(".", "/").split("/")]
    if len(partes) == 3:
        dia, mes, anio = partes
        try:
            return date(anio + 2000 if 0 <= anio < 100 else anio, mes, dia)
        except OverflowError:               # un número enorme no es un ValueError
            raise ValueError("fuera de rango") from None
    dia, mes = partes
    for anio in range(hoy.year - 1, hoy.year + 9):      # el 29 de febrero puede tardar
        try:
            fecha = date(anio, mes, dia)
        except (ValueError, OverflowError):
            continue
        if fecha >= hoy - atras:
            return fecha
    raise ValueError("no existe")


def formatear_fecha(fecha: date, hoy: date, atras: timedelta = CADUCAN) -> str:
    """Sin año si al leerla otra vez sale la misma y no queda lejos."""
    corta = f"{fecha.day}/{fecha.month}"
    if leer_fecha(corta, hoy, atras) == fecha and fecha - hoy < timedelta(days=365):
        return corta
    return f"{corta}/{fecha.year}"
