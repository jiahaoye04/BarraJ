"""
Prueba de humo en Windows: abre BarraJ de verdad con datos temporales, mira que
arranca, guarda capturas y la cierra. No toca los datos ni la BarraJ de nadie.

    python tests/humo.py capturas                       # desde el código
    python tests/humo.py capturas dist/BarraJ/BarraJ.exe

No es de `unittest`: tarda y necesita un escritorio. La lanza el workflow «Pruebas».
"""

import ctypes
import json
import os
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes

from PIL import Image, ImageGrab

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AHORA = "2026-03-11T12:00:00"       # un miércoles cualquiera
ROJO = "#ff0000"

PREFERENCIAS = {                    # como las deja la 4.0, con datos inventados
    "version": 3, "duracion_min": 450, "altura": 8, "atenuacion": 0, "tema_barra": "oscuro",
    "tema_app": "oscuro", "visibilidad": "siempre", "brillo": False,
    "estilo_trabajo": {"tipo": "plano", "colores": [ROJO, "#a371f7"]},
}
ESTADO = {
    "version": 2, "inicio": "2026-03-11T08:00:00", "completada": False,
    "tramos": [{"desde": "2026-03-11T08:00:00", "modo": "trabajo"}],
    "config": {**PREFERENCIAS, "duracion_min": 480},
}

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
user32.SendMessageW.restype = ctypes.c_ssize_t
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
WM_CLOSE = 0x0010


class Fallo(Exception):
    pass


# ------------------------------------------------------------------- ventanas
def ventanas() -> list[dict]:
    """Las ventanas visibles: título, clase, proceso y rectángulo."""
    lista = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(hwnd, _):
        if user32.IsWindowVisible(hwnd):
            titulo, clase = ctypes.create_unicode_buffer(256), ctypes.create_unicode_buffer(256)
            pid, r = wintypes.DWORD(), wintypes.RECT()
            user32.GetWindowTextW(hwnd, titulo, 256)
            user32.GetClassNameW(hwnd, clase, 256)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            lista.append({"hwnd": hwnd, "titulo": titulo.value, "clase": clase.value, "pid": pid.value,
                          "rect": (r.left, r.top, r.right, r.bottom)})
        return True

    user32.EnumWindows(una, 0)
    return lista


def esperar(condicion, segundos: float, que: str, proceso: subprocess.Popen):
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        encontrado = condicion()
        if encontrado:
            return encontrado
        if proceso.poll() is not None:
            raise Fallo(f"BarraJ se ha cerrado (código {proceso.returncode}) esperando: {que}")
        time.sleep(0.25)
    raise Fallo(f"no ha aparecido: {que}. Ventanas: {[v for v in ventanas() if v['titulo']]}")


# --------------------------------------------------------------------- BarraJ
class Barra:
    """BarraJ con su propio APPDATA, en una carpeta con espacios, tildes y eñes."""

    def __init__(self, orden: list[str], ficheros: dict) -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="Año nuevo ", ignore_cleanup_errors=True)
        self.carpeta = os.path.join(self._tmp.name, "BarraJ")
        os.makedirs(self.carpeta)
        for nombre, datos in ficheros.items():
            with open(os.path.join(self.carpeta, nombre), "w", encoding="utf-8") as f:
                json.dump(datos, f)
        self._salida = open(os.path.join(self._tmp.name, "salida.txt"), "w+", encoding="utf-8", errors="replace")
        self.proceso = subprocess.Popen(
            orden, stdout=self._salida, stderr=self._salida,
            env={**os.environ, "APPDATA": self._tmp.name, "BARRAJ_PRUEBA": f"humo{os.getpid()}",
                 "BARRAJ_AHORA": AHORA, "PYTHONIOENCODING": "utf-8"},
        )

    def leer(self, nombre: str) -> dict:
        with open(os.path.join(self.carpeta, nombre), encoding="utf-8") as f:
            return json.load(f)

    def salida(self) -> str:
        self._salida.flush()
        self._salida.seek(0)
        return self._salida.read()

    def __enter__(self) -> "Barra":
        return self

    def __exit__(self, *_error) -> None:
        if self.proceso.poll() is None:     # con la ventana de ajustes, si se ha quedado abierta
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.proceso.pid)], capture_output=True)
            self.proceso.wait(10)
        texto = self.salida()
        if texto:
            print(texto)
        self._salida.close()
        self._tmp.cleanup()


def capturar(carpeta: str, nombre: str, rect=None) -> Image.Image:
    img = ImageGrab.grab(all_screens=True) if rect is None else ImageGrab.grab(rect, all_screens=True)
    img.save(os.path.join(carpeta, nombre + ".png"))
    return img.convert("RGB")


# -------------------------------------------------------------------- pruebas
def la_barra_se_ve(orden: list[str], capturas: str) -> None:
    with Barra(orden, {"preferencias.json": PREFERENCIAS, "estado.json": ESTADO}) as b:
        trabajo = wintypes.RECT()
        user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(trabajo), 0)

        def franja():
            return next((v for v in ventanas() if v["clase"].startswith("TkTopLevel")
                         and v["rect"][3] == trabajo.bottom and v["rect"][2] - v["rect"][0] == trabajo.right), None)

        rect = esperar(franja, 40, "la barra sobre el área de trabajo", b.proceso)["rect"]
        time.sleep(3)
        capturar(capturas, "barra-escritorio")
        img = capturar(capturas, "barra", rect)
        y = img.height // 2
        colores = [img.getpixel((int(img.width * f), y)) for f in (.1, .45, .55, .9)]
        # De 8:00 a 12:00 con 8 horas: llena justo hasta la mitad
        if not (colores[0] == colores[1] == (255, 0, 0)) or (255, 0, 0) in colores[2:]:
            raise Fallo(f"la barra no está a la mitad: {colores}")
        if b.proceso.poll() is not None or "Traceback" in b.salida():
            raise Fallo("BarraJ ha fallado")


def la_ventana_se_abre(orden: list[str], capturas: str) -> None:
    with Barra(orden, {"preferencias.json": PREFERENCIAS}) as b:
        ventana = esperar(
            lambda: next((v for v in ventanas() if v["titulo"].startswith("BarraJ · v")), None),
            90, "la ventana de ajustes", b.proceso,
        )
        time.sleep(4)
        capturar(capturas, "ajustes-escritorio")
        user32.PostMessageW(wintypes.HWND(ventana["hwnd"]), WM_CLOSE, 0, 0)
        try:                                # sin jornada, cancelar cierra BarraJ
            codigo = b.proceso.wait(30)
        except subprocess.TimeoutExpired:
            raise Fallo("BarraJ no se cierra al cancelar") from None
        if codigo or "Traceback" in b.salida():
            raise Fallo(f"BarraJ ha acabado con el código {codigo}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    capturas = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "capturas")
    os.makedirs(capturas, exist_ok=True)
    orden = [os.path.abspath(sys.argv[2])] if len(sys.argv) > 2 else [
        sys.executable, os.path.join(RAIZ, "BarraJ.pyw")]
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    fallos = 0
    for prueba in (la_barra_se_ve, la_ventana_se_abre):
        try:
            prueba(orden, capturas)
            print(f"✔ {prueba.__name__}")
        except Exception as error:
            fallos += 1
            capturar(capturas, f"fallo-{prueba.__name__}")
            print(f"✘ {prueba.__name__}: {type(error).__name__}: {error}")
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
