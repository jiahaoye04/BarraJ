"""
Silenciar: hasta cuándo dura y lo que ha quedado por ver mientras tanto. Sin Tk ni Windows.

Va en su propio fichero, `silencio.json`, porque vale también en espera, sin jornada. Hasta la
4.1 era un sí o no dentro de `estado.json`.
"""

import os
from datetime import date, datetime, timedelta

from . import config, rutas
from .recordatorios import Cita, hora_corta, texto_dia
from .textos import tx
from .tiempo import HORA_MINIMA_AUTO

UN_DIA = timedelta(days=1)


def dia_de(ahora: datetime) -> date:
    """El día en curso para quien sigue despierto: cambia a la hora en que puede empezar otro."""
    return (ahora - timedelta(hours=HORA_MINIMA_AUTO)).date()


def _pendiente(valor) -> dict | None:
    if not isinstance(valor, dict) or not all(isinstance(valor.get(k), str) for k in ("clave", "texto")):
        return None
    try:
        inicio = datetime.fromisoformat(valor["inicio"]).replace(tzinfo=None) if valor.get("inicio") else None
    except (TypeError, ValueError):
        return None
    return {"clave": valor["clave"], "texto": valor["texto"], "inicio": inicio}


class Silencio:
    def __init__(self, datos=None) -> None:
        datos = datos if isinstance(datos, dict) else {}
        try:
            self.dia = date.fromisoformat(datos.get("dia"))         # None = no está puesto
        except (TypeError, ValueError):
            self.dia = None
        # Recordatorios (con su hora) y fallos (sin ella), hasta que se dan por vistos
        lista = datos.get("pendientes")
        self.pendientes = [p for p in map(_pendiente, lista if isinstance(lista, list) else []) if p]

    def a_json(self) -> dict:
        return {
            "version": 1, "dia": self.dia.isoformat() if self.dia else None,
            "pendientes": [
                {**p, "inicio": p["inicio"].isoformat() if p["inicio"] else None} for p in self.pendientes
            ],
        }

    # ------------------------------------------------------------ hasta cuándo
    def vale(self, ahora: datetime, jornada: date | None) -> bool:
        """
        Hasta mañana. Una jornada que pasa de medianoche sigue siendo la del día en que
        empezó. Con el reloj mal puesto no se queda para siempre: como mucho, un día más.
        """
        if self.dia is None:
            return False
        return self.dia == jornada or timedelta(0) <= self.dia - dia_de(ahora) <= UN_DIA

    def poner(self, ahora: datetime, jornada: date | None) -> None:
        self.dia = jornada or dia_de(ahora)

    def quitar(self) -> None:
        self.dia = None

    # ------------------------------------------------------- lo que queda por ver
    def _apuntar(self, clave: str, texto: str, inicio: datetime | None) -> bool:
        """False si ya estaba: un recordatorio con varias antelaciones es uno solo."""
        if any(p["clave"] == clave for p in self.pendientes):
            return False
        self.pendientes.append({"clave": clave, "texto": texto, "inicio": inicio})
        return True

    def apuntar_cita(self, cita: Cita) -> bool:
        return self._apuntar(cita.clave, cita.nombre, cita.inicio)

    def apuntar_fallo(self, texto: str) -> bool:
        return self._apuntar(texto, texto, None)

    def dar_por_vistos(self, claves) -> bool:
        quedan = [p for p in self.pendientes if p["clave"] not in claves]
        cambia = len(quedan) != len(self.pendientes)
        self.pendientes = quedan
        return cambia

    def mezclar(self, otro: "Silencio") -> None:
        """Lo que había en un fichero que al arrancar no se dejó leer."""
        self.dia = self.dia or otro.dia
        propias = {p["clave"] for p in self.pendientes}
        self.pendientes = [p for p in otro.pendientes if p["clave"] not in propias] + self.pendientes


def texto_pendiente(pendiente: dict, ahora: datetime) -> str:
    """«13:00 Reunión», «ayer, 13:00 Reunión» o, si es un fallo, lo que pasó."""
    inicio = pendiente["inicio"]
    if inicio is None:
        return pendiente["texto"]
    cuando = hora_corta(inicio)
    if inicio.date() != ahora.date():
        cuando = f"{texto_dia(inicio.date(), ahora.date())}, {cuando}"
    return tx("silencio.pendiente", cuando=cuando, nombre=pendiente["texto"])


# ------------------------------------------------------------------- ficheros
class SilencioGuardado(Silencio):
    def __init__(self) -> None:
        self.sin_guardar = False            # lo de memoria no está en el fichero
        existe = os.path.exists(rutas.silencio())
        super().__init__(config.leer_o_apartar(rutas.silencio()))
        if not existe and _de_la_41(self):
            self.guardar()                  # antes de que estado.json se escriba sin ello

    def leer_si_estaba_ocupado(self) -> bool:
        """True si al arrancar lo tenía cogido otro programa y ahora se ha podido leer."""
        ruta = rutas.silencio()
        if not config.sin_leer(ruta) or not config.se_deja_leer(ruta):
            return False
        self.mezclar(Silencio(config.leer_json(ruta)))
        return True

    def guardar(self, intentos: int = 5) -> bool:
        self.leer_si_estaba_ocupado()
        self.sin_guardar = not config.escribir_json(rutas.silencio(), self.a_json(), intentos)
        return not self.sin_guardar


def _de_la_41(silencio: Silencio) -> bool:
    """El `silenciado` de estado.json, con la fecha de su jornada."""
    datos = config.leer_json(rutas.estado())
    if not isinstance(datos, dict) or datos.get("silenciado") is not True:
        return False
    try:
        silencio.dia = datetime.fromisoformat(datos["inicio"]).date()
    except (KeyError, TypeError, ValueError):
        return False
    return True
