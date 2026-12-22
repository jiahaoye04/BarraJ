"""Estado de la jornada de hoy: tramos, descansos, hitos y su fichero. Sin Tk ni Windows."""

import copy
import os
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from . import rutas, tiempo
from .azar import leer_azar
from .config import PERMANENTES, entero, escribir_json, leer_json, normalizar_config
from .horario import DIA_MIN, duracion_propuesta
from .textos import tx
from .tiempo import curva_recomendada, formatear_corto, formatear_duracion


@dataclass
class Jornada:
    inicio: datetime | None = None
    duracion_min: int | None = None         # la de hoy, que puede no ser la del horario
    # Tramos: [(datetime_desde, modo), ...] en orden cronológico.
    tramos: list[tuple[datetime, str]] = field(default_factory=list)
    completada: bool = False
    cerrada: bool = False                   # ya celebrada: BarraJ espera al día siguiente
    hitos_disparados: set[str] = field(default_factory=set)
    descansos_avisados: set[str] = field(default_factory=set)
    silenciado: bool = False
    azar: dict | None = None                # colores al azar de hoy y su receta
    descanso_auto: dict | None = None       # {"desde": dt, "hasta": dt | None}

    # ------------------------------------------------------------- consultas
    @property
    def modo(self) -> str:
        return self.tramos[-1][1] if self.tramos else "trabajo"

    @property
    def descanso_auto_activo(self) -> bool:
        return self.descanso_auto is not None and self.descanso_auto["hasta"] is None

    def descanso(self, ahora: datetime) -> float:
        return tiempo.descanso_acumulado(self.tramos, ahora)

    def trabajado(self, ahora: datetime) -> float:
        return tiempo.trabajado(self.inicio, self.tramos, ahora)

    def datos(self, ahora: datetime, objetivo: float) -> dict[str, str]:
        """Valores de las variables que admiten los mensajes."""
        trabajado = self.trabajado(ahora)
        restante = objetivo - trabajado
        if self.modo == "descanso":
            descanso = (ahora - self.tramos[-1][0]).total_seconds()
        else:
            descanso = self.descanso(ahora)
        salida = ahora + timedelta(seconds=max(0.0, restante))
        porcentaje = int(max(0.0, min(100.0, 100 * trabajado / objetivo))) if objetivo else 0
        return {
            "restante": formatear_corto(max(0.0, restante)),
            "trabajado": formatear_corto(trabajado),
            "salida": salida.strftime("%H:%M"),
            "porcentaje": f"{porcentaje} %",
            "descanso": formatear_corto(descanso),
        }

    def texto_tooltip(self, ahora: datetime, objetivo: float) -> str:
        descanso = self.descanso(ahora)
        trabajado = self.trabajado(ahora)
        restante = objetivo - trabajado
        texto = tx(
            "tooltip.base", modo=tx(f"tooltip.{self.modo}"),
            trabajado=formatear_duracion(trabajado), objetivo=formatear_duracion(objetivo),
        )
        if descanso > 0:
            texto += tx("tooltip.con_descanso", descanso=formatear_duracion(descanso))
        if restante <= 0:
            return texto + tx("tooltip.de_mas", tiempo=formatear_duracion(-restante))
        salida = ahora + timedelta(seconds=restante)
        texto += tx(
            "tooltip.quedan", restante=formatear_duracion(restante), salida=salida.strftime("%H:%M")
        )
        if self.silenciado:
            texto += tx("tooltip.silencio")
        return texto

    def resumen(self, ahora: datetime) -> str:
        if self.inicio is None:
            return tx("resumen.completada")
        texto = tx("resumen.trabajado", trabajado=formatear_corto(self.trabajado(ahora)))
        descanso = self.descanso(ahora)
        if descanso > 0:
            texto += tx("resumen.descanso", descanso=formatear_corto(descanso))
        return texto

    # --------------------------------------------------------------- cambios
    def fijar_inicio(self, inicio: datetime) -> None:
        """Pone o corrige la hora de inicio sin perder los descansos."""
        self.inicio = inicio
        if not self.tramos:
            self.tramos = [(inicio, "trabajo")]
            return
        tramos = [(max(d, inicio), m) for d, m in self.tramos]
        tramos[0] = (inicio, tramos[0][1])
        self.tramos = tiempo.normalizar_tramos(tramos)

    def alternar_modo(self, ahora: datetime) -> None:
        if self.descanso_auto_activo:
            self.descanso_auto["hasta"] = ahora     # lo cierra el usuario a mano
        self.tramos.append((ahora, "descanso" if self.modo == "trabajo" else "trabajo"))

    def empezar_descanso_auto(self, ahora: datetime, inactivo: float) -> bool:
        """Marca descanso desde el último movimiento. False si no hay hueco."""
        desde = ahora - timedelta(seconds=inactivo)
        ultimo = self.tramos[-1][0]
        if desde <= ultimo:
            desde = ultimo + timedelta(seconds=1)
        if desde >= ahora:
            return False
        self.tramos.append((desde, "descanso"))
        self.descanso_auto = {"desde": desde, "hasta": None}
        return True

    def acabar_descanso_auto(self, ahora: datetime) -> float:
        """Vuelta al trabajo. Devuelve los segundos contados como descanso."""
        self.descanso_auto["hasta"] = ahora
        self.tramos.append((ahora, "trabajo"))
        return (ahora - self.descanso_auto["desde"]).total_seconds()

    def deshacer_descanso_auto(self) -> None:
        desde, hasta = self.descanso_auto["desde"], self.descanso_auto["hasta"]
        self.tramos = tiempo.normalizar_tramos([
            (t, m) for t, m in self.tramos
            if not (t == desde and m == "descanso")
            and not (hasta is not None and t == hasta and m == "trabajo")
        ])
        if not self.tramos:
            self.tramos = [(self.inicio, "trabajo")]
        self.descanso_auto = None

    # --------------------------------------------------------------- fichero
    def a_dict(self, cfg: dict) -> dict:
        auto = None
        if self.descanso_auto:
            hasta = self.descanso_auto["hasta"]
            auto = {
                "desde": self.descanso_auto["desde"].isoformat(),
                "hasta": hasta.isoformat() if hasta else None,
            }
        return {
            "version": 3,
            "inicio": self.inicio.isoformat(),
            "duracion_min": self.duracion_min,
            "tramos": [{"desde": d.isoformat(), "modo": m} for d, m in self.tramos],
            "config": cfg,
            "completada": self.completada,
            "cerrada": self.cerrada,
            "hitos_disparados": sorted(self.hitos_disparados),
            "descansos_avisados": sorted(self.descansos_avisados),
            "silenciado": self.silenciado,
            "azar": self.azar,
            "descanso_auto": auto,
        }


def desde_dict(datos, preferencias: dict, hoy) -> tuple[Jornada, dict] | None:
    """(jornada, configuración del día), o None si no hay una jornada de hoy."""
    if not isinstance(datos, dict):
        return None
    try:
        inicio = datetime.fromisoformat(datos["inicio"])
        tramos = [
            (datetime.fromisoformat(t["desde"]), t["modo"])
            for t in datos["tramos"]
            if t["modo"] in ("trabajo", "descanso")
        ]
    except (KeyError, ValueError, TypeError):
        return None
    if inicio.date() != hoy or not tramos:
        return None

    # La v1.x guardaba la configuración suelta, sin la clave "config". Hasta la 4.0,
    # la duración iba en ella: es la de hoy, no la de todos los días.
    propia = datos.get("config", datos)
    propia = dict(propia) if isinstance(propia, dict) else {}
    duracion = entero(propia.pop("duracion_min", 0), 0, DIA_MIN, 0)
    cfg = normalizar_config(propia, base=preferencias)
    # La 4.0 guardaba también aquí la curva ya calculada: si coincide, es la automática
    # (como en migracion.py) y tiene que seguir a las horas de hoy.
    if duracion and entero(datos.get("version"), 0, 99, 0) < 3 and cfg["curva"] == curva_recomendada(duracion):
        cfg["curva"] = None
    cfg.update({k: copy.deepcopy(preferencias[k]) for k in PERMANENTES})
    jornada = Jornada(
        inicio=inicio,
        duracion_min=entero(datos.get("duracion_min"), 0, DIA_MIN, 0) or duracion
        or duracion_propuesta(preferencias, inicio.date()),
        tramos=tiempo.normalizar_tramos(tramos),
        completada=bool(datos.get("completada", False)),
        cerrada=bool(datos.get("cerrada", False)),
        hitos_disparados=set(datos.get("hitos_disparados") or []),
        descansos_avisados=set(datos.get("descansos_avisados") or []),
        silenciado=bool(datos.get("silenciado", False)),
        azar=leer_azar(datos.get("azar")),
    )
    auto = datos.get("descanso_auto")
    if isinstance(auto, dict):
        try:
            jornada.descanso_auto = {
                "desde": datetime.fromisoformat(auto["desde"]),
                "hasta": datetime.fromisoformat(auto["hasta"]) if auto.get("hasta") else None,
            }
        except (KeyError, ValueError, TypeError):
            pass
    return jornada, cfg


def cargar(preferencias: dict, hoy) -> tuple[Jornada, dict] | None:
    return desde_dict(leer_json(rutas.estado()), preferencias, hoy)


def guardar(jornada: Jornada, cfg: dict) -> bool:
    return escribir_json(rutas.estado(), jornada.a_dict(cfg))


def borrar() -> None:
    try:
        os.remove(rutas.estado())
    except OSError:
        pass
