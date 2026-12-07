"""
Canal entre la barra y la ventana de ajustes, que va en otro proceso porque Tk y
WebView2 quieren los dos el hilo principal. Es una tubería con nombre y con
clave, y cada mensaje es un JSON con su "tipo". Sin Tk.
"""

import json
import os
import queue
import secrets
import threading
from multiprocessing import AuthenticationError
from multiprocessing.connection import Client, Connection, Listener

VARIABLE = "BARRAJ_CANAL"           # dirección y clave, para el otro proceso
ERRORES = (OSError, EOFError, ValueError)


def leer(conexion: Connection) -> dict:
    return json.loads(conexion.recv_bytes())


def escribir(conexion: Connection, mensaje: dict) -> None:
    conexion.send_bytes(json.dumps(mensaje, ensure_ascii=False).encode())


class Servidor:
    """El lado de la barra. Los mensajes llegan a `recibidos`; None es que se ha cortado."""

    def __init__(self, primero: dict) -> None:
        self.recibidos: queue.Queue[dict | None] = queue.Queue()
        self._clave = secrets.token_bytes(32)
        self._oyente = Listener(family="AF_PIPE", authkey=self._clave)
        self._conexion: Connection | None = None
        self._cerrado = False
        self._primero = primero
        threading.Thread(target=self._atender, daemon=True).start()

    def entorno(self) -> dict[str, str]:
        return {**os.environ, VARIABLE: f"{self._clave.hex()} {self._oyente.address}"}

    def _atender(self) -> None:
        try:
            while True:
                try:
                    conexion = self._oyente.accept()
                    break
                except AuthenticationError:
                    pass                    # alguien sin la clave: se sigue esperando a la ventana
            self._oyente.close()            # solo se atiende a una
            if self._cerrado:
                conexion.close()
                raise EOFError
            self._conexion = conexion
            escribir(conexion, self._primero)
            while True:
                self.recibidos.put(leer(conexion))
        except (*ERRORES, TypeError):       # TypeError: cerrada mientras leía
            self.recibidos.put(None)

    def enviar(self, mensaje: dict) -> None:
        try:
            if self._conexion:
                escribir(self._conexion, mensaje)
        except ERRORES:
            pass                            # el hilo que lee ya avisa del corte

    def cerrar(self) -> None:
        self._cerrado = True
        if self._conexion:
            self._conexion.close()
            return
        try:                                # nadie llegó a conectar: se libera el hilo
            Client(self._oyente.address, authkey=self._clave).close()
        except Exception:
            pass


def conectar() -> Connection:
    """El lado de la ventana."""
    clave, _, direccion = os.environ.pop(VARIABLE).partition(" ")
    return Client(direccion, authkey=bytes.fromhex(clave))
