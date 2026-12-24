"""Todo lo que se pide a Windows con ctypes y winreg."""

import ctypes
import os
import signal
import subprocess
import time
import winreg
from ctypes import wintypes
from datetime import datetime

from .desarrollo import nombre as nombre_propio
from .monitores import Monitor

user32 = ctypes.windll.user32
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
user32.SetWindowLongW.restype = ctypes.c_long
user32.GetWindowLongW.restype = ctypes.c_long
kernel32.CreateMutexW.restype = wintypes.HANDLE
kernel32.OpenMutexW.restype = wintypes.HANDLE
kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
kernel32.CreateEventW.restype = wintypes.HANDLE
kernel32.SetEvent.argtypes = [wintypes.HANDLE]
kernel32.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
kernel32.GetTickCount.restype = wintypes.DWORD
kernel32.GetTickCount64.restype = ctypes.c_ulonglong
kernel32.OpenProcess.restype = wintypes.HANDLE
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.QueryFullProcessImageNameW.argtypes = [
    wintypes.HANDLE, wintypes.DWORD, wintypes.LPWSTR, ctypes.POINTER(wintypes.DWORD)]
user32.GetForegroundWindow.restype = wintypes.HWND
user32.SetForegroundWindow.argtypes = [wintypes.HWND]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
user32.FindWindowExW.restype = wintypes.HWND
user32.MonitorFromPoint.restype = wintypes.HMONITOR
user32.FindWindowExW.argtypes = [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]

GWL_EXSTYLE = -20
WS_EX_TRANSPARENT = 0x00000020
WS_EX_TOOLWINDOW = 0x00000080
WS_EX_NOACTIVATE = 0x08000000
WS_EX_TOPMOST = 0x00000008

HWND_TOPMOST = -1
HWND_NOTOPMOST = -2
SWP_NOSIZE = 0x0001
SWP_NOMOVE = 0x0002
SWP_NOZORDER = 0x0004
SWP_NOACTIVATE = 0x0010
SWP_FRAMECHANGED = 0x0020
SWP_SHOWWINDOW = 0x0040
SW_SHOWNOACTIVATE = 4
SW_RESTORE = 9

SM_CXSCREEN = 0
SM_CYSCREEN = 1
SPI_GETWORKAREA = 0x0030
GA_ROOT = 2
ERROR_ALREADY_EXISTS = 183
SYNCHRONIZE = 0x00100000
MB_ICONWARNING = 0x30

# SHQueryUserNotificationState: 1 = bloqueado / salvapantallas,
# 2 = app a pantalla completa, 3 = Direct3D a pantalla completa,
# 4 = modo presentación.
ESTADOS_OCUPADO = (1, 2, 3, 4)

# Los clientes de Escritorio remoto: el de Windows y el de Azure y Microsoft 365
CLIENTES_REMOTOS = ("mstsc.exe", "msrdc.exe")
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000


class POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.UINT), ("dwTime", wintypes.DWORD)]


def hwnd_de(widget) -> int:
    hwnd = widget.winfo_id()
    raiz = user32.GetAncestor(hwnd, GA_ROOT)
    return raiz if raiz else hwnd


def aplicar_estilos(hwnd: int, click_through: bool) -> None:
    estilos = WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE | WS_EX_TOPMOST
    if click_through:
        estilos |= WS_EX_TRANSPARENT
    actual = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, actual | estilos)


CLASE_MENU = "#32768"                # clase de todos los menús contextuales clásicos
PANEL: int | None = None            # la ventana del panel de la bandeja, mientras está abierto


def menu_contextual_abierto() -> bool:
    """True si hay un menú contextual de Windows visible (bandeja, escritorio…) o el panel."""
    if PANEL:
        return True
    hwnd = None
    for _ in range(64):
        hwnd = user32.FindWindowExW(None, hwnd, CLASE_MENU, None)
        if not hwnd:
            return False
        if user32.IsWindowVisible(hwnd):
            return True
    return False


def forzar_topmost(hwnd: int) -> None:
    """Sube la ventana encima de todo, salvo que haya un menú contextual abierto."""
    if menu_contextual_abierto():
        return
    user32.ShowWindow(hwnd, SW_SHOWNOACTIVATE)
    user32.SetWindowPos(
        hwnd, HWND_TOPMOST, 0, 0, 0, 0,
        SWP_NOMOVE | SWP_NOSIZE | SWP_NOACTIVATE | SWP_SHOWWINDOW,
    )


def area_trabajo() -> wintypes.RECT:
    rect = wintypes.RECT()
    user32.SystemParametersInfoW(SPI_GETWORKAREA, 0, ctypes.byref(rect), 0)
    return rect


def posicion_cursor() -> tuple[int, int]:
    p = POINT()
    user32.GetCursorPos(ctypes.byref(p))
    return p.x, p.y


class MONITORINFO(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


MONITOR_DEFAULTTONEAREST = 2
MONITORINFOF_PRIMARY = 1


class MONITORINFOEX(ctypes.Structure):
    _fields_ = [*MONITORINFO._fields_, ("szDevice", wintypes.WCHAR * 32)]


_PROC_MONITOR = ctypes.WINFUNCTYPE(
    wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC, ctypes.POINTER(wintypes.RECT), wintypes.LPARAM
)


def _dpi_monitor(hmon: int) -> int:
    x, y = wintypes.UINT(96), wintypes.UINT(96)
    try:
        ctypes.windll.shcore.GetDpiForMonitor(
            wintypes.HMONITOR(hmon), 0, ctypes.byref(x), ctypes.byref(y))
    except (AttributeError, OSError):
        pass
    return x.value or 96


def _rect(r: wintypes.RECT) -> tuple[int, int, int, int]:
    return r.left, r.top, r.right, r.bottom


def monitores() -> list[Monitor]:
    """Los monitores conectados. Puede salir vacía un instante al suspender o al cambiarlos."""
    encontrados: list[Monitor] = []

    def uno(hmon, _hdc, _rect_, _dato) -> bool:
        info = MONITORINFOEX()
        info.cbSize = ctypes.sizeof(MONITORINFOEX)
        if user32.GetMonitorInfoW(wintypes.HMONITOR(hmon), ctypes.byref(info)):
            limites, trabajo = _rect(info.rcMonitor), _rect(info.rcWork)
            if trabajo[2] > trabajo[0] and trabajo[3] > trabajo[1]:
                encontrados.append(Monitor(
                    info.szDevice, limites, trabajo, _dpi_monitor(hmon),
                    bool(info.dwFlags & MONITORINFOF_PRIMARY),
                ))
        return True

    user32.EnumDisplayMonitors(None, None, _PROC_MONITOR(uno), 0)
    return encontrados


def area_monitor(x: int, y: int) -> tuple[int, int, int, int]:
    """Área de trabajo (izq, arriba, der, abajo) del monitor que contiene (x, y)."""
    info = MONITORINFO()
    info.cbSize = ctypes.sizeof(MONITORINFO)
    try:
        hmon = user32.MonitorFromPoint(POINT(x, y), MONITOR_DEFAULTTONEAREST)
        if hmon and user32.GetMonitorInfoW(hmon, ctypes.byref(info)):
            r = info.rcWork
            if r.right > r.left and r.bottom > r.top:
                return r.left, r.top, r.right, r.bottom
    except (AttributeError, OSError, ctypes.ArgumentError):
        pass
    r = area_trabajo()
    return r.left, r.top, r.right, r.bottom


def rect_ventana(hwnd: int) -> tuple[int, int, int, int] | None:
    """Rectángulo real de una ventana en pantalla, según Windows."""
    rect = wintypes.RECT()
    try:
        if user32.GetWindowRect(hwnd, ctypes.byref(rect)) and rect.right > rect.left:
            return rect.left, rect.top, rect.right, rect.bottom
    except (AttributeError, OSError, ctypes.ArgumentError):
        pass
    return None


MODO_DPI = "sin activar"


def activar_dpi_por_monitor() -> str:
    """
    Declara el proceso compatible con DPI por monitor (v2) ANTES de crear
    ventanas. Así Windows no reescala la barra a mapa de bits y todas las
    coordenadas (Tk, cursor, área de trabajo) son píxeles reales.
    """
    global MODO_DPI
    try:
        if user32.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            MODO_DPI = "por monitor v2"
            return MODO_DPI
    except (AttributeError, OSError):
        pass
    try:
        if ctypes.windll.shcore.SetProcessDpiAwareness(2) == 0:
            MODO_DPI = "por monitor"
            return MODO_DPI
    except (AttributeError, OSError):
        pass
    try:
        if user32.SetProcessDPIAware():
            MODO_DPI = "sistema"
    except (AttributeError, OSError):
        pass
    return MODO_DPI


def poner_identidad(identidad: str) -> None:
    """
    Botón propio en la barra de tareas: sin esto, Windows agrupa la ventana con
    las de Python. Tiene que ir antes de crear ninguna.
    """
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(identidad))
    except (AttributeError, OSError):
        pass


def dpi_ventana(hwnd: int) -> int:
    try:
        return int(user32.GetDpiForWindow(hwnd)) or 96
    except (AttributeError, OSError):
        return 96


def monitor_de_reserva() -> Monitor:
    """El principal, para arrancar aunque Windows no dé la lista de monitores."""
    ancho, alto = user32.GetSystemMetrics(SM_CXSCREEN), user32.GetSystemMetrics(SM_CYSCREEN)
    return Monitor("", (0, 0, ancho, alto), _rect(area_trabajo()), principal=True)


def segundos_inactivo() -> float:
    """Segundos desde la última pulsación de teclado o movimiento de ratón."""
    info = LASTINPUTINFO()
    info.cbSize = ctypes.sizeof(LASTINPUTINFO)
    if not user32.GetLastInputInfo(ctypes.byref(info)):
        return 0.0
    ahora = kernel32.GetTickCount() & 0xFFFFFFFF
    return ((ahora - info.dwTime) & 0xFFFFFFFF) / 1000.0


_MUTEX: list[int] = []              # se sueltan solos al acabar el proceso


def es_unica_instancia(nombre: str = "") -> bool:
    """Crea un mutex con nombre; si ya existía, hay otra instancia abierta."""
    nombre = nombre or nombre_propio("Local\\BarraJ_instancia_unica")
    ctypes.set_last_error(0)
    _MUTEX.append(kernel32.CreateMutexW(None, False, nombre))
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


def _existe_mutex(nombre: str) -> bool:
    mutex = kernel32.OpenMutexW(SYNCHRONIZE, False, nombre)
    if mutex:
        kernel32.CloseHandle(mutex)
    return bool(mutex)


def _procesos_python(guion: str) -> list[int]:
    """PID de los procesos de Python que ejecutan `guion`."""
    orden = (
        "Get-CimInstance Win32_Process -Filter \"Name LIKE 'python%'\" | "
        f"Where-Object {{ $_.CommandLine -like '*{guion}*' }} | "
        "ForEach-Object { $_.ProcessId }"
    )
    try:
        salida = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", orden],
            capture_output=True, text=True, timeout=20, stdin=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    return [int(p) for p in salida.split() if p.isdigit() and int(p) != os.getpid()]


def cerrar_version_antigua(mutex: str, guion: str) -> bool:
    """
    Cierra la versión anterior si está abierta y se queda con su mutex, para
    que no se pueda abrir a la vez. False si sigue abierta.
    """
    if _existe_mutex(mutex):
        for pid in _procesos_python(guion):
            try:
                os.kill(pid, signal.SIGTERM)
            except OSError:
                pass
        limite = time.monotonic() + 5
        while _existe_mutex(mutex):
            if time.monotonic() > limite:
                return False
            time.sleep(0.1)
    return es_unica_instancia(mutex)


def mensaje_error(titulo: str, texto: str) -> None:
    user32.MessageBoxW(None, texto, titulo, MB_ICONWARNING)


class Llamada:
    """
    Aviso entre procesos: abrir BarraJ por segunda vez llama a la que ya está
    abierta, que puede estar esperando en la bandeja sin nada a la vista.
    """

    def __init__(self) -> None:
        # Se rearma solo (bManualReset = False): cada llamada se ve una vez.
        self._evento = kernel32.CreateEventW(
            None, False, False, nombre_propio("Local\\BarraJ_llamada")
        )

    def llamar(self) -> None:
        kernel32.SetEvent(self._evento)

    def recibida(self) -> bool:
        return kernel32.WaitForSingleObject(self._evento, 0) == 0


class WTSINFO(ctypes.Structure):
    _fields_ = [
        ("State", wintypes.DWORD), ("SessionId", wintypes.DWORD),
        ("contadores", wintypes.DWORD * 6),
        ("WinStationName", wintypes.WCHAR * 32), ("Domain", wintypes.WCHAR * 17),
        ("UserName", wintypes.WCHAR * 21),
        ("ConnectTime", ctypes.c_int64), ("DisconnectTime", ctypes.c_int64),
        ("LastInputTime", ctypes.c_int64), ("LogonTime", ctypes.c_int64),
        ("CurrentTime", ctypes.c_int64),
    ]


WTS_SESION_ACTUAL = 0xFFFFFFFF
WTS_SESSION_INFO = 24


def hora_inicio_sesion() -> datetime | None:
    """
    Cuándo se inició la sesión de Windows. No se usa la hora de arranque del
    sistema: con el inicio rápido, apagar y encender no la cambia.
    """
    datos, tamano = ctypes.c_void_p(), wintypes.DWORD()
    try:
        wts = ctypes.WinDLL("wtsapi32")
        wts.WTSQuerySessionInformationW.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, ctypes.c_int,
            ctypes.POINTER(ctypes.c_void_p), ctypes.POINTER(wintypes.DWORD),
        ]
        wts.WTSFreeMemory.argtypes = [ctypes.c_void_p]
        if not wts.WTSQuerySessionInformationW(
            None, WTS_SESION_ACTUAL, WTS_SESSION_INFO, ctypes.byref(datos), ctypes.byref(tamano)
        ):
            return None
        try:
            if tamano.value < ctypes.sizeof(WTSINFO):
                return None
            filetime = ctypes.cast(datos, ctypes.POINTER(WTSINFO)).contents.LogonTime
        finally:
            wts.WTSFreeMemory(datos)
        if filetime <= 0:
            return None
        return datetime.fromtimestamp(filetime / 1e7 - 11644473600)     # de 1601 a 1970
    except (AttributeError, OSError, ValueError, OverflowError):
        return None


def _estado_notificaciones() -> int:
    estado = ctypes.c_int(0)
    try:
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(estado)) != 0:
            return 0
    except (AttributeError, OSError):
        return 0
    return estado.value


def sesion_bloqueada() -> bool:
    return _estado_notificaciones() == 1


def proceso_en_primer_plano() -> str:
    """Nombre del ejecutable de la ventana activa («mstsc.exe»), o "". No se lee su título."""
    pid = wintypes.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    proceso = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid.value) if pid.value else None
    if not proceso:
        return ""
    try:
        ruta, largo = ctypes.create_unicode_buffer(1024), wintypes.DWORD(1024)
        if not kernel32.QueryFullProcessImageNameW(proceso, 0, ruta, ctypes.byref(largo)):
            return ""
        return os.path.basename(ruta.value).lower()
    finally:
        kernel32.CloseHandle(proceso)


def _es_escritorio_remoto() -> bool:
    """
    ¿Lo que hay a pantalla completa es el cliente de Escritorio remoto? El modo
    presentación y la sesión bloqueada son de este equipo y cuentan igual.
    """
    return _estado_notificaciones() in (2, 3) and proceso_en_primer_plano() in CLIENTES_REMOTOS


def pantalla_completa(remoto_es_trabajo: bool = False) -> bool:
    """True con una app a pantalla completa o en modo presentación (no si está bloqueado)."""
    if _estado_notificaciones() not in (2, 3, 4):
        return False
    return not (remoto_es_trabajo and _es_escritorio_remoto())


CLAVE_PERMISOS = r"Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore"


def _en_uso(ruta: str, desde: int) -> bool:
    """
    ¿Hay alguna app usando ahora ese permiso? Windows apunta cuándo empezó y
    cuándo acabó cada una; mientras lo usa, el final es 0. Se descartan las que
    empezaron antes de `desde`: son de una app que murió sin apuntar el final.
    """
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ruta) as clave:
            apps = [winreg.EnumKey(clave, i) for i in range(winreg.QueryInfoKey(clave)[0])]
    except OSError:
        return False
    for app in apps:
        if app == "NonPackaged":            # las de escritorio, un nivel más abajo
            if _en_uso(rf"{ruta}\{app}", desde):
                return True
            continue
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{ruta}\{app}") as clave:
                if winreg.QueryValueEx(clave, "LastUsedTimeStop")[0] == 0 and (
                    winreg.QueryValueEx(clave, "LastUsedTimeStart")[0] >= desde
                ):
                    return True
        except OSError:
            continue
    return False


def micro_o_camara_en_uso() -> bool:
    encendido = time.time() - kernel32.GetTickCount64() / 1000
    desde = int((encendido + 11644473600) * 1e7)        # FILETIME: desde 1601, en 100 ns
    return any(_en_uso(rf"{CLAVE_PERMISOS}\{p}", desde) for p in ("microphone", "webcam"))


def pantalla_ocupada(remoto_es_trabajo: bool = False) -> bool:
    """True si hay una app a pantalla completa, presentación o sesión bloqueada."""
    if _estado_notificaciones() not in ESTADOS_OCUPADO:
        return False
    return not (remoto_es_trabajo and _es_escritorio_remoto())


ASFW_ANY = 0xFFFFFFFF


def ceder_primer_plano() -> None:
    """Deja que la ventana de ajustes, que es otro proceso, se ponga delante."""
    user32.AllowSetForegroundWindow(wintypes.DWORD(ASFW_ANY))


def traer_al_frente(hwnd: int) -> None:
    """Delante de todo y, si Windows lo permite, con el foco. No se queda siempre encima."""
    if user32.IsIconic(wintypes.HWND(hwnd)):
        user32.ShowWindow(wintypes.HWND(hwnd), SW_RESTORE)
    for orden in (HWND_TOPMOST, HWND_NOTOPMOST):
        user32.SetWindowPos(
            wintypes.HWND(hwnd), wintypes.HWND(orden), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW
        )
    user32.SetForegroundWindow(wintypes.HWND(hwnd))


def mover_ventana(hwnd: int, x: int, y: int, ancho: int, alto: int) -> None:
    user32.SetWindowPos(
        wintypes.HWND(hwnd), None, x, y, ancho, alto, SWP_NOZORDER | SWP_NOACTIVATE
    )


def barra_titulo_oscura(hwnd: int, oscura: bool) -> None:
    """
    Pide a Windows la barra de título oscura (o clara) para una ventana y fuerza
    el repintado del marco; sin eso, el cambio no se ve hasta perder el foco.
    """
    valor = ctypes.c_int(1 if oscura else 0)
    try:
        dwm = ctypes.windll.dwmapi
        for atributo in (20, 19):   # 19 en compilaciones antiguas de Windows 10
            if dwm.DwmSetWindowAttribute(
                hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor)
            ) == 0:
                break
        user32.SetWindowPos(
            hwnd, 0, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED,
        )
    except (AttributeError, OSError):
        pass


# ------------------------------------------------------- panel de la bandeja
class GUID(ctypes.Structure):
    _fields_ = [("datos", ctypes.c_ubyte * 16)]


class NOTIFYICONIDENTIFIER(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("hWnd", wintypes.HWND), ("uID", wintypes.UINT), ("guidItem", GUID)]


def rect_icono(hwnd: int, uid: int) -> tuple[int, int, int, int] | None:
    """Dónde está un icono de la bandeja, o None si Windows no lo sabe."""
    icono, rect = NOTIFYICONIDENTIFIER(hWnd=hwnd, uID=uid), wintypes.RECT()
    icono.cbSize = ctypes.sizeof(icono)
    try:
        if ctypes.windll.shell32.Shell_NotifyIconGetRect(ctypes.byref(icono), ctypes.byref(rect)) != 0:
            return None
    except (AttributeError, OSError):
        return None
    return _rect(rect) if rect.right > rect.left and rect.bottom > rect.top else None


DWMWA_WINDOW_CORNER_PREFERENCE = 33
DWMWA_BORDER_COLOR = 34
DWMWCP_ROUND = 2


def esquinas_redondeadas(hwnd: int, borde: str) -> None:
    """Las esquinas y la sombra de Windows 11, con el borde de ese color («#rrggbb»)."""
    bgr = int(borde[5:7] + borde[3:5] + borde[1:3], 16)
    try:
        for atributo, numero in ((DWMWA_WINDOW_CORNER_PREFERENCE, DWMWCP_ROUND), (DWMWA_BORDER_COLOR, bgr)):
            valor = wintypes.DWORD(numero)
            ctypes.windll.dwmapi.DwmSetWindowAttribute(
                wintypes.HWND(hwnd), atributo, ctypes.byref(valor), ctypes.sizeof(valor))
    except (AttributeError, OSError):
        pass                                # Windows 10: esquinas rectas


def poner_delante(hwnd: int) -> None:
    """
    Encima de todo y con el foco. Windows lo permite porque el último clic, el del icono, ha
    sido para este proceso.
    """
    user32.SetWindowPos(
        wintypes.HWND(hwnd), wintypes.HWND(HWND_TOPMOST), 0, 0, 0, 0, SWP_NOMOVE | SWP_NOSIZE | SWP_SHOWWINDOW)
    user32.SetForegroundWindow(hwnd)


def en_primer_plano(hwnd: int) -> bool:
    return user32.GetForegroundWindow() == hwnd


def boton_pulsado() -> bool:
    """¿Hay ahora mismo algún botón del ratón apretado, sea donde sea?"""
    return any(user32.GetAsyncKeyState(boton) < 0 for boton in (1, 2, 4))


def _leer_tema_registro(nombre: str) -> bool | None:
    """True = claro, False = oscuro, None = no se pudo leer."""
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
        ) as clave:
            valor, _ = winreg.QueryValueEx(clave, nombre)
            return bool(valor)
    except OSError:
        return None


def color_acento() -> str | None:
    """Color de acento elegido en Windows, o None si no se puede leer."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\DWM") as clave:
            abgr, _ = winreg.QueryValueEx(clave, "AccentColor")
    except OSError:
        return None
    return "#{:02x}{:02x}{:02x}".format(abgr & 255, abgr >> 8 & 255, abgr >> 16 & 255)


def tema_sistema_apps() -> str:
    claro = _leer_tema_registro("AppsUseLightTheme")
    return "oscuro" if claro is False else "claro"


def tema_sistema_barra_tareas() -> str:
    claro = _leer_tema_registro("SystemUsesLightTheme")
    return "claro" if claro else "oscuro"
