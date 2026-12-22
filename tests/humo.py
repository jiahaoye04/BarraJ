"""
Prueba de humo en Windows: abre BarraJ de verdad con datos temporales, mira que
arranca, guarda capturas y la cierra. No toca los datos ni la BarraJ de nadie.

    python tests/humo.py capturas                       # desde el código
    python tests/humo.py capturas dist/BarraJ/BarraJ.exe

No es de `unittest`: tarda y necesita un escritorio. La lanza el workflow «Pruebas».
"""

import base64
import ctypes
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from ctypes import wintypes
from unittest import mock

from PIL import Image, ImageGrab

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from tests.test_estado import coger     # noqa: E402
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

# El horario de fábrica de Mis gastos en la 4.0, que no es el de la barra
GASTOS = {"version": 1, "activo": True, "horario": [480] * 5 + [0, 0],
          "sueldo": {"tipo": "hora", "por_hora": 1000, "neto": 0}}

# Diario a las 12:10, con aviso 10 min antes: sale nada más arrancar
RECORDATORIOS = {"recordatorios": [
    {"id": "r", "nombre": "Reunión", "hora": "12:10", "antelaciones": [10], "repite": "diario"},
]}
RECORDATORIOS_ESTADO = {"mirado": "2026-03-11T11:59:00", "citas": {}}

# Otra app a pantalla completa, con el foco en un campo de texto
OTRA_APP = """
import tkinter as tk
v = tk.Tk(); v.title("Otra app"); v.configure(bg="#204060"); v.attributes("-fullscreen", True)
e = tk.Entry(v, font=("Segoe UI", 20)); e.pack(pady=200); e.insert(0, "escribiendo")
v.after(300, lambda: (v.lift(), v.focus_force(), e.focus_force()))
v.after(120000, v.destroy); v.mainloop()
"""

user32, gdi32 = ctypes.windll.user32, ctypes.windll.gdi32
user32.SendMessageW.restype = ctypes.c_ssize_t
user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
user32.GetDC.restype = wintypes.HDC
user32.DrawIconEx.argtypes = [
    wintypes.HDC, ctypes.c_int, ctypes.c_int, wintypes.HICON, ctypes.c_int, ctypes.c_int,
    wintypes.UINT, wintypes.HBRUSH, wintypes.UINT,
]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]
WM_CLOSE = 0x0010
WM_GETICON = 0x007F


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

    def __init__(self, orden: list[str], ficheros: dict, ocupado: str = "") -> None:
        self._tmp = tempfile.TemporaryDirectory(prefix="Año nuevo ", ignore_cleanup_errors=True)
        self.carpeta = os.path.join(self._tmp.name, "BarraJ")
        os.makedirs(self.carpeta)
        for nombre, datos in ficheros.items():
            with open(os.path.join(self.carpeta, nombre), "w", encoding="utf-8") as f:
                json.dump(datos, f)
        # Uno que otro programa tiene cogido al arrancar, hasta que se llame a `soltar`
        self.soltar = coger(os.path.join(self.carpeta, ocupado)) if ocupado else None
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
        if self.soltar:
            self.soltar()                   # si ya estaba suelto, no pasa nada
        texto = self.salida()
        if texto:
            print(texto)
        self._salida.close()
        self._tmp.cleanup()


def icono_de(hwnd: int, grande: bool) -> Image.Image:
    """El icono que la ventana le da a Windows, tal como se pinta sobre negro."""
    lado = 32 if grande else 16
    icono = user32.SendMessageW(hwnd, WM_GETICON, int(grande), 0)
    if not icono:
        raise Fallo("la ventana no tiene icono")
    cabecera = (ctypes.c_uint32 * 10)(40, lado, 2 ** 32 - lado, 1 | 32 << 16)     # 32 bits, de arriba abajo
    puntero = ctypes.c_void_p()
    dc = gdi32.CreateCompatibleDC(None)
    gdi32.SelectObject(dc, gdi32.CreateDIBSection(
        wintypes.HDC(dc), cabecera, 0, ctypes.byref(puntero), None, 0))
    user32.DrawIconEx(dc, 0, 0, icono, lado, lado, 0, None, 3)
    gdi32.GdiFlush()
    datos = ctypes.string_at(puntero, lado * lado * 4)
    return Image.frombytes("RGB", (lado, lado), datos, "raw", "BGRX")


def comprobar_logo(hwnd: int, capturas: str) -> None:
    """Píxel a píxel: ni el icono de Python ni una versión suavizada."""
    for grande, nombre in ((True, "logo_32.png"), (False, "logo_16.png")):
        img = icono_de(hwnd, grande)
        img.save(os.path.join(capturas, f"icono-{img.width}.png"))
        with Image.open(os.path.join(RAIZ, "barraj", "recursos", nombre)) as logo:
            esperado = Image.new("RGB", logo.size)
            esperado.paste(logo.convert("RGBA"), mask=logo.convert("RGBA").getchannel("A"))
        distintos = sum(max(abs(x - y) for x, y in zip(a, b)) > 2
                        for a, b in zip(pixeles(img), pixeles(esperado)))
        if distintos:
            raise Fallo(f"el icono de {img.width} px no es el logo: {distintos} píxeles distintos")


def pixeles(img: Image.Image) -> list[tuple]:
    return [img.getpixel((x, y)) for y in range(img.height) for x in range(img.width)]


def volcar(carpeta: str) -> None:
    """Las capturas, en pequeño, en el registro: se ven sin descargar el artefacto."""
    print("::group::Capturas en base64")
    for nombre in sorted(os.listdir(carpeta)):
        if nombre.endswith(".png"):
            with Image.open(os.path.join(carpeta, nombre)) as img:
                memoria = io.BytesIO()
                img.convert("RGB").save(memoria, "JPEG", quality=70)
            print(f"captura {nombre} {base64.b64encode(memoria.getvalue()).decode()}")
    print("::endgroup::")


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
        # Con datos de la 4.0: la duración pasa al horario y la jornada en curso no se mueve
        guardadas = b.leer("preferencias.json")
        if (guardadas["version"], guardadas.get("horario")) != (4, [450] * 5 + [0, 0]):
            raise Fallo(f"las preferencias no se han migrado: {guardadas}")


def los_ajustes_ocupados_no_se_pierden(orden: list[str], capturas: str) -> None:
    """
    Con preferencias.json cogido por otro programa se arranca con lo de fábrica; al soltarlo
    se lee, se migra y se aplica. Mis gastos tenía otro horario: es el caso que lo borraba.
    """
    ficheros = {"preferencias.json": PREFERENCIAS, "estado.json": ESTADO, "gastos.json": GASTOS}
    with Barra(orden, ficheros, ocupado="preferencias.json") as b:
        esperar(lambda: any(v["clase"].startswith("TkTopLevel") and v["rect"][3] - v["rect"][1] < 20
                            for v in ventanas() if v["pid"] == b.proceso.pid or len(orden) == 1),
                40, "la barra, con los ajustes ocupados", b.proceso)
        time.sleep(3)
        b.soltar()
        if b.leer("preferencias.json") != PREFERENCIAS:
            raise Fallo("se han tocado los ajustes sin haberlos leído")
        esperar(lambda: b.leer("preferencias.json")["version"] == 4, 10, "que se lean al soltarlos", b.proceso)
        time.sleep(2)
        guardadas = b.leer("preferencias.json")
        for clave, valor in {**PREFERENCIAS, "version": 4, "horario": [450] * 5 + [0, 0]}.items():
            if clave != "duracion_min" and guardadas[clave] != valor:
                raise Fallo(f"se ha perdido {clave}: {guardadas[clave]!r}, y era {valor!r}")
        if b.leer("preferencias.4.0.json") != PREFERENCIAS:
            raise Fallo("no ha quedado copia de los ajustes de la 4.0")
        if "Traceback" in b.salida():
            raise Fallo("BarraJ ha fallado")


def la_ventana_se_abre(orden: list[str], capturas: str) -> None:
    with Barra(orden, {"preferencias.json": PREFERENCIAS}) as b:
        ventana = esperar(
            lambda: next((v for v in ventanas() if v["titulo"].startswith("BarraJ · v")), None),
            90, "la ventana de ajustes", b.proceso,
        )
        time.sleep(4)
        capturar(capturas, "ajustes-escritorio")
        comprobar_logo(ventana["hwnd"], capturas)
        user32.PostMessageW(wintypes.HWND(ventana["hwnd"]), WM_CLOSE, 0, 0)
        try:                                # sin jornada, cancelar cierra BarraJ
            codigo = b.proceso.wait(30)
        except subprocess.TimeoutExpired:
            raise Fallo("BarraJ no se cierra al cancelar") from None
        if codigo or "Traceback" in b.salida():
            raise Fallo(f"BarraJ ha acabado con el código {codigo}")


class OtraApp:
    """Una ventana a pantalla completa y con el foco. `nombre` es el del ejecutable."""

    def __init__(self, nombre: str = "python.exe") -> None:
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        ejecutable = os.path.join(self._tmp.name, nombre)
        shutil.copy(getattr(sys, "_base_executable", sys.executable), ejecutable)
        self.proceso = subprocess.Popen(
            [ejecutable, "-c", OTRA_APP],
            env={**os.environ, "PYTHONHOME": sys.base_prefix,
                 "PATH": sys.base_prefix + os.pathsep + os.environ["PATH"]},
        )

    def __enter__(self) -> "OtraApp":
        self.hwnd = esperar(
            lambda: next((v["hwnd"] for v in ventanas() if v["titulo"] == "Otra app"
                          and user32.GetForegroundWindow() == v["hwnd"]), None),
            30, "la otra app, con el foco", self.proceso)
        time.sleep(1)
        return self

    def __exit__(self, *_error) -> None:
        self.proceso.kill()
        self.proceso.wait(10)
        self._tmp.cleanup()

    def tiene_el_foco(self) -> bool:
        return user32.GetForegroundWindow() == self.hwnd


def el_recordatorio_avisa(orden: list[str], capturas: str) -> None:
    """Sale encima de una app a pantalla completa, no le quita el foco y se cierra con un clic."""
    ficheros = {"preferencias.json": PREFERENCIAS, "estado.json": ESTADO, "recordatorios.json": RECORDATORIOS,
                "recordatorios_estado.json": RECORDATORIOS_ESTADO}
    with OtraApp() as otra, Barra(orden, ficheros) as b:
        def aviso():
            for v in ventanas():
                izq, arriba, der, abajo = v["rect"]
                if v["clase"].startswith("TkTopLevel") and 60 < abajo - arriba < 200 and der - izq < 600:
                    return v
            return None

        v = esperar(aviso, 40, "el recordatorio", b.proceso)
        time.sleep(2)
        capturar(capturas, "recordatorio-escritorio")
        capturar(capturas, "recordatorio", v["rect"])
        if not otra.tiene_el_foco():
            raise Fallo("el recordatorio ha robado el foco")
        if not user32.GetWindowLongW(v["hwnd"], -20) & 0x08000000:
            raise Fallo("al recordatorio le falta WS_EX_NOACTIVATE")
        izq, arriba, der, abajo = v["rect"]
        with ImageGrab.grab(all_screens=True) as pantalla:
            if pantalla.convert("RGB").getpixel((5, abajo + 11)) != (255, 0, 0):
                raise Fallo("la barra no se ve por encima de una app a pantalla completa")
        if not os.environ.get("GITHUB_ACTIONS"):
            print("  sin probar el clic: aquí el ratón es de alguien")
            return
        user32.SetCursorPos(izq + (der - izq) // 4, abajo - 28)
        time.sleep(.5)
        user32.mouse_event(0x0002, 0, 0, 0, 0)
        time.sleep(.1)
        user32.mouse_event(0x0004, 0, 0, 0, 0)
        esperar(lambda: aviso() is None, 5, "que se cierre con Vale", b.proceso)
        if not otra.tiene_el_foco():
            raise Fallo("pulsar el botón ha quitado el foco a la otra app")
        if b.leer("recordatorios_estado.json")["citas"].get("r|2026-03-11T12:10", {}).get("avisada") != 10:
            raise Fallo("no se ha guardado que ya está avisado")
        if "Traceback" in b.salida():
            raise Fallo("BarraJ ha fallado")


def el_escritorio_remoto_es_trabajo(_orden: list[str], capturas: str) -> None:
    """El cliente de verdad se reconoce, y a pantalla completa no cuenta. Sin servidor, con un doble."""
    from barraj import winapi

    cliente = subprocess.Popen(["mstsc.exe"])
    try:
        ventana = esperar(lambda: next((v for v in ventanas() if v["pid"] == cliente.pid), None),
                          30, "la ventana de mstsc.exe", cliente)
        user32.SetForegroundWindow(wintypes.HWND(ventana["hwnd"]))
        time.sleep(1)
        capturar(capturas, "mstsc")
        if winapi.proceso_en_primer_plano() != "mstsc.exe":
            raise Fallo(f"mstsc.exe no se reconoce: {winapi.proceso_en_primer_plano()!r}")
    finally:
        cliente.kill()
    # El equipo de Actions está siempre en el periodo de calma de una sesión nueva y Windows no dice
    # nunca «pantalla completa»: eso se le da hecho, y se prueba lo demás.
    print("  estado que da Windows:", winapi._estado_notificaciones())
    for nombre, esperado in (("python.exe", True), ("mstsc.exe", False)):
        with OtraApp(nombre), mock.patch.object(winapi, "_estado_notificaciones", lambda: 2):
            leido = (winapi.proceso_en_primer_plano(), winapi.pantalla_ocupada(True), winapi.pantalla_ocupada(False))
        if leido != (nombre, esperado, True):
            raise Fallo(f"{nombre} a pantalla completa: {leido}")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    capturas = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "capturas")
    os.makedirs(capturas, exist_ok=True)
    orden = [os.path.abspath(sys.argv[2])] if len(sys.argv) > 2 else [
        sys.executable, os.path.join(RAIZ, "BarraJ.pyw")]
    user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
    fallos = 0
    pruebas = (la_barra_se_ve, los_ajustes_ocupados_no_se_pierden, la_ventana_se_abre, el_recordatorio_avisa,
               el_escritorio_remoto_es_trabajo)
    for prueba in pruebas:
        try:
            prueba(orden, capturas)
            print(f"✔ {prueba.__name__}")
        except Exception as error:
            fallos += 1
            capturar(capturas, f"fallo-{prueba.__name__}")
            print(f"✘ {prueba.__name__}: {type(error).__name__}: {error}")
    if os.environ.get("GITHUB_ACTIONS"):
        volcar(capturas)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    main()
