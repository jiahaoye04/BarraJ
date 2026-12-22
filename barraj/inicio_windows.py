"""Casilla «Iniciar con Windows»: entrada en el registro del usuario, sin permisos de administrador."""

import os
import sys
import winreg

from .desarrollo import prueba
from .version import NOMBRE_APP

CLAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
# Lo que se desactiva en el Administrador de tareas → Aplicaciones de arranque
CLAVE_APROBADOS = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
ARGUMENTO = "--con-windows"

_en_prueba = False                  # una instancia de prueba lo recuerda aquí, no en el registro


def destino() -> list[str]:
    if getattr(sys, "frozen", False):           # BarraJ.exe
        return [sys.executable]
    pythonw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe")
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return [pythonw if os.path.exists(pythonw) else sys.executable, os.path.join(raiz, "BarraJ.pyw")]


def orden() -> str:
    return " ".join([f'"{parte}"' for parte in destino()] + [ARGUMENTO])


def _leer(clave: str):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as k:
            return winreg.QueryValueEx(k, NOMBRE_APP)[0]
    except OSError:
        return None


def _borrar(clave: str) -> None:
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave, 0, winreg.KEY_SET_VALUE) as k:
            winreg.DeleteValue(k, NOMBRE_APP)
    except FileNotFoundError:
        pass


def activado() -> bool:
    if prueba():
        return _en_prueba
    if not _leer(CLAVE_RUN):
        return False
    aprobado = _leer(CLAVE_APROBADOS)           # primer byte impar = desactivado
    return not (isinstance(aprobado, bytes) and aprobado and aprobado[0] & 1)


def fijar(activo: bool) -> bool:
    """Activa o desactiva el inicio con Windows. False si no se ha podido."""
    global _en_prueba
    if prueba():
        _en_prueba = activo
        return True
    try:
        if activo:
            with winreg.CreateKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN) as k:
                winreg.SetValueEx(k, NOMBRE_APP, 0, winreg.REG_SZ, orden())
        else:
            _borrar(CLAVE_RUN)
        _borrar(CLAVE_APROBADOS)
        return True
    except OSError:
        return False


def reparar() -> None:
    """Si la carpeta de BarraJ se ha movido, la entrada pasa a apuntar a la actual."""
    if prueba():
        return
    actual = _leer(CLAVE_RUN)
    if not isinstance(actual, str) or actual == orden():
        return
    rutas = [parte for parte in actual.split('"') if os.path.isabs(parte)]
    if not all(os.path.exists(r) for r in rutas):
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CLAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, NOMBRE_APP, 0, winreg.REG_SZ, orden())
        except OSError:
            pass
