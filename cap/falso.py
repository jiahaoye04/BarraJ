"""
Imitaciones de Windows para probar BarraJ en Linux (contenedor sin Windows).
`import falso; falso.instalar()` ANTES de importar nada de barraj.

- winreg, pystray y barraj.winapi son de mentira. falso.W guarda lo que «dice» Windows
  (cursor, inactivo, monitores, ocupado…): se cambia desde la prueba.
- Tk ignora -transparentcolor, que en X11 no existe.
"""
import sys, types, tkinter as tk
from datetime import datetime

class W:
    cursor = (5, 5); inactivo = 0.0; sesion = None; bloqueada = False
    completa = False; ocupada = False; remoto = False; micro = False; tema = "oscuro"
    pantalla = (1280, 720); barra_tareas = 40; mensajes = []

def instalar():
    reg = types.ModuleType("winreg")
    reg.HKEY_CURRENT_USER = 1; reg.KEY_SET_VALUE = 2; reg.REG_SZ = 1
    def nada(*a, **k): raise FileNotFoundError
    reg.OpenKey = reg.CreateKey = reg.QueryValueEx = nada
    sys.modules["winreg"] = reg

    from barraj.monitores import Monitor
    w = types.ModuleType("barraj.winapi")
    def mon():
        a, h = W.pantalla
        return [Monitor(r"\\.\DISPLAY1", (0, 0, a, h), (0, 0, a, h - W.barra_tareas), 96, True)]
    class Llamada:
        def llamar(self): pass
        def recibida(self): return False
    w.__dict__.update(
        MODO_DPI="falso", Llamada=Llamada, monitores=mon, monitor_de_reserva=lambda: mon()[0],
        posicion_cursor=lambda: W.cursor, segundos_inactivo=lambda: W.inactivo,
        hora_inicio_sesion=lambda: W.sesion, sesion_bloqueada=lambda: W.bloqueada,
        pantalla_completa=lambda remoto=False: W.completa and not (remoto and W.remoto),
        pantalla_ocupada=lambda remoto=False: W.ocupada and not (remoto and W.remoto),
        micro_o_camara_en_uso=lambda: W.micro, menu_contextual_abierto=lambda: False,
        hwnd_de=lambda v: v.winfo_id(), aplicar_estilos=lambda *a, **k: None,
        forzar_topmost=lambda *a: None, rect_ventana=lambda h: None, dpi_ventana=lambda h: 96,
        tema_sistema_apps=lambda: W.tema, tema_sistema_barra_tareas=lambda: W.tema,
        color_acento=lambda: "#0078d4", ceder_primer_plano=lambda: None,
        traer_al_frente=lambda h: None, mover_ventana=lambda *a: None,
        barra_titulo_oscura=lambda *a: None, poner_identidad=lambda i: None,
        activar_dpi_por_monitor=lambda: None, es_unica_instancia=lambda n="": True,
        cerrar_version_antigua=lambda *a: True, mensaje_error=lambda t, x: W.mensajes.append(x),
        area_monitor=lambda x, y: mon()[0].trabajo,
    )
    sys.modules["barraj.winapi"] = w
    import barraj; barraj.winapi = w

    ps = types.ModuleType("pystray")
    class MenuItem:
        def __init__(self, text, action, checked=None, radio=False, default=False, visible=True, enabled=True):
            self.text, self.action, self._checked, self._enabled = text, action, checked, enabled
        checked = property(lambda s: s._checked(s) if callable(s._checked) else s._checked)
        enabled = property(lambda s: s._enabled(s) if callable(s._enabled) else s._enabled)
    class Menu:
        SEPARATOR = MenuItem("-", None)
        def __init__(self, *i): self._i = i
        @property
        def items(self):
            return tuple(self._i[0]()) if len(self._i) == 1 and not isinstance(self._i[0], MenuItem) else self._i
    class Icon:
        def __init__(self, n, icon, title, menu): self.icon, self.title, self.menu = icon, title, menu
        def run(self): pass
        def update_menu(self): pass
        def stop(self): pass
    ps.Menu, ps.MenuItem, ps.Icon = Menu, MenuItem, Icon
    sys.modules["pystray"] = ps

    original = tk.Wm.wm_attributes
    def attributes(self, *a, **k):
        if a and a[0] in ("-transparentcolor",): return ""
        return original(self, *a, **k)
    tk.Wm.attributes = tk.Wm.wm_attributes = attributes
