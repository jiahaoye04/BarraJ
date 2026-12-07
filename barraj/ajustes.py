"""Abre la ventana de ajustes en otro proceso y espera la respuesta sin parar la barra."""

import subprocess
import sys
import time
import tkinter as tk

from .canal import Servidor
from .inicio_windows import destino
from .winapi import ceder_primer_plano

ARGUMENTO = "--ventana"
ESPERA_MAX_S = 40                   # en un equipo lento, la primera vez tarda
INTERVALO_MS = 30


class ErrorVentana(Exception):
    """La ventana no ha llegado a abrirse."""


class VentanaAjustes:
    """
    `acciones` son las funciones de la barra que la ventana puede pedir, por
    tipo de mensaje. `esperar()` devuelve lo que se ha aceptado o None.
    """

    def __init__(self, root: tk.Tk, datos: dict, acciones: dict) -> None:
        self.root = root
        self.acciones = acciones
        self._canal = Servidor(datos)
        self._lista = False
        self._limite = time.monotonic() + ESPERA_MAX_S
        self._resultado: dict | None = None
        self._error: str | None = None
        self._fin = tk.BooleanVar(root, False)
        try:
            ceder_primer_plano()
            self._proceso = subprocess.Popen([*destino(), ARGUMENTO], env=self._canal.entorno())
        except OSError as error:
            self._canal.cerrar()
            raise ErrorVentana(str(error)) from error

    def esperar(self) -> dict | None:
        self._mirar()
        self.root.wait_variable(self._fin)
        self._canal.cerrar()
        if self._error is not None:
            raise ErrorVentana(self._error)
        return self._resultado

    def al_frente(self, pagina: str) -> None:
        ceder_primer_plano()
        self._canal.enviar({"tipo": "al_frente", "pagina": pagina})

    def _mirar(self) -> None:
        try:
            while not self._canal.recibidos.empty():
                if self._atender(self._canal.recibidos.get()):
                    self._fin.set(True)
                    return
            if not self._lista and (
                self._proceso.poll() is not None or time.monotonic() > self._limite
            ) and self._canal.recibidos.empty():
                self._error = self._error or ""
                self._fin.set(True)
                return
        except Exception:
            # Un fallo al previsualizar no puede dejar la ventana sin atender.
            self.root.report_callback_exception(*sys.exc_info())
        self.root.after(INTERVALO_MS, self._mirar)

    def _atender(self, mensaje: dict | None) -> bool:
        """True si la ventana ha terminado."""
        if mensaje is None:                 # cerrada con la X, o se ha caído
            if not self._lista:
                self._error = ""
            return True
        tipo = mensaje.get("tipo")
        if tipo == "lista":
            self._lista = True
        elif tipo == "fallo":
            self._error = str(mensaje.get("detalle", ""))
            return True
        elif tipo == "aceptar":
            self._resultado = mensaje
            return True
        elif tipo in self.acciones:
            self.acciones[tipo](mensaje)
        return False
