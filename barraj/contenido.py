"""
Qué enseña el panel de la bandeja según cómo esté BarraJ. Lo que no se puede hacer no sale,
en vez de salir en gris. Sin Tk ni Windows.
"""

from datetime import timedelta
from typing import TYPE_CHECKING, NamedTuple

from .horario import otra_duracion
from .silencio import texto_pendiente
from .textos import tx
from .tiempo import formatear_corto, formatear_hhmm

if TYPE_CHECKING:
    from .barra import BarraJ

PENDIENTES_MAX = 5                  # a la vez; al darlos por vistos salen los siguientes


class Contenido(NamedTuple):
    titulo: str
    detalle: str
    silencio: bool
    barra: bool = False                     # la mini barra
    empezar: bool = False
    colores: bool = False
    favorito: bool | None = None            # None: hoy no hay colores al azar que guardar
    duracion: str = ""                      # la de hoy; vacía si no se puede cambiar
    menos: int | None = None                # a cuánto se queda con cada botón
    mas: int | None = None
    deshacer: bool = False
    pendientes: tuple[tuple[str, str], ...] = ()    # (clave, texto)
    quedan: int = 0                         # pendientes que no caben


def contenido(app: "BarraJ", caben: int = PENDIENTES_MAX) -> Contenido:
    ahora, silencio = app.ahora(), app.silencio
    comun = {
        "silencio": app.silenciado,
        "pendientes": tuple(
            (p["clave"], texto_pendiente(p, ahora)) for p in silencio.pendientes[:caben]),
        "quedan": max(0, len(silencio.pendientes) - caben),
    }
    # Con Configurar abierto manda lo que haya en su ventana: aquí no se cambia lo mismo
    libre = not app.ajustes_abiertos
    if app.en_espera or app.jornada.inicio is None:
        return Contenido(tx("panel.sin_jornada"), tx("panel.en_espera"), empezar=libre, **comun)

    jornada, objetivo, actual = app.jornada, app.objetivo, app.duracion_min
    trabajado = jornada.trabajado(ahora)
    return Contenido(
        tx("panel.llevas", trabajado=formatear_corto(trabajado), objetivo=formatear_corto(objetivo)),
        _detalle(app, trabajado, objetivo),
        barra=True,
        colores=libre,
        favorito=_favorito(app) if libre else None,
        duracion=formatear_hhmm(actual) if libre else "",
        menos=otra_duracion(actual, -1, trabajado / 60) if libre else None,
        mas=otra_duracion(actual, 1, trabajado / 60) if libre else None,
        deshacer=jornada.descanso_auto is not None,
        **comun,
    )


def _detalle(app: "BarraJ", trabajado: float, objetivo: float) -> str:
    ahora, jornada = app.ahora(), app.jornada
    if jornada.completada or trabajado >= objetivo:
        return tx("panel.de_mas", tiempo=formatear_corto(trabajado - objetivo))
    salida = f"{ahora + timedelta(seconds=objetivo - trabajado):%H:%M}".removeprefix("0")
    if jornada.modo == "descanso":
        tiempo = formatear_corto((ahora - jornada.tramos[-1][0]).total_seconds())
        return tx("panel.descanso", tiempo=tiempo, salida=salida)
    return tx("panel.trabajo", salida=salida)


def _favorito(app: "BarraJ") -> bool | None:
    if not app.jornada.azar:
        return None
    return app.jornada.azar["receta"] in app.preferencias["favoritos"]
