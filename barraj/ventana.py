"""La ventana de ajustes: HTML y CSS con pywebview, en su propio proceso."""

import json
import os
import threading
from datetime import date

from . import config, desarrollo, rutas, winapi
from .azar import generar
from .canal import ERRORES, conectar, escribir, leer
from .formulario import (
    NoValido, aspecto, calcular_gastos, duracion_de_hoy, leer_cfg, muestras_temas, opciones,
    proximos_avisos, validar, visual,
)
from .generador import semillas_al_azar, semillas_de
from .monitores import bajo_cursor, principal
from .temas import base_tema, fondo_barra, paleta_tema, tema_efectivo_app, tema_efectivo_barra
from .textos import tx
from .version import NOMBRE_APP, VERSION

CARPETA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
ANCHO, ALTO = 1000, 740             # a 96 ppp
ANCHO_MIN, ALTO_MIN = 720, 480


def _archivo(nombre: str) -> str:
    with open(os.path.join(CARPETA_WEB, nombre), encoding="utf-8") as f:
        return f.read()


def pagina(datos: dict) -> str:
    """
    Todo en un solo HTML: así no hace falta servidor, y nada de lo que hay en
    Mis gastos pasa por un puerto del equipo.
    """
    incrustado = json.dumps(datos, ensure_ascii=False).replace("<", "\\u003c")
    html = _archivo("index.html")
    for marca, contenido in (
        ("/*ESTILO*/", _archivo("estilo.css")),
        ("/*CODIGO*/", _archivo("pagina.js")),
        ("/*DATOS*/", incrustado),          # el último: lleva textos del usuario
    ):
        html = html.replace(marca, contenido, 1)
    return html


class Puente:
    """Lo que la página puede pedir. pywebview solo enseña lo que no empieza por «_»."""

    def __init__(self, conexion, datos: dict) -> None:
        self._conexion = conexion
        self._cerrojo = threading.Lock()
        self._datos = datos
        self._base = config.normalizar_config(datos["formulario"]["cfg"])
        self._hoy = date.fromisoformat(datos["hoy"])
        self._calendario = date.fromisoformat(datos["calendario"])
        self._recordatorios = datos["recordatorios"]        # los que había al abrir
        self._reloj = desarrollo.reloj()
        self._ultima_visual = visual(self._base, datos["formulario"]["azar"])
        self._oscura: bool | None = None
        self._ventana = None
        self._hwnd = 0

    # ------------------------------------------------------------ con la barra
    def _enviar(self, tipo: str, **datos) -> None:
        try:
            with self._cerrojo:
                escribir(self._conexion, {"tipo": tipo, **datos})
        except ERRORES:
            self._ventana.destroy()         # la barra se ha cerrado

    def _escuchar(self) -> None:
        try:
            while True:
                mensaje = leer(self._conexion)
                if mensaje.get("tipo") == "al_frente":
                    winapi.traer_al_frente(self._hwnd)
                    self._ventana.evaluate_js(f"irA({json.dumps(mensaje.get('pagina'))})")
        except (*ERRORES, TypeError):
            self._ventana.destroy()

    def _comprobar_motor(self) -> None:
        """Sin WebView2, pywebview abre Internet Explorer, y ahí la página no funciona."""
        import webview
        if webview.renderer != "edgechromium":
            self._enviar("fallo", detalle="WebView2")
            self._ventana.destroy()

    def _titulo(self, tema: str) -> None:
        oscura = base_tema(tema) == "oscuro"
        if self._hwnd and oscura != self._oscura:
            self._oscura = oscura
            winapi.barra_titulo_oscura(self._hwnd, oscura)

    def _poner_icono(self) -> None:
        """El logo en la ventana. El `icon=` de pywebview no está pensado para Windows."""
        try:
            from System import Action
            from System.Drawing import Icon
            forma = self._ventana.native
            forma.Invoke(Action(lambda: setattr(forma, "Icon", Icon(rutas.icono()))))
        except Exception:
            pass                            # se queda el del ejecutable: no es para no abrirla

    def _colocar(self) -> None:
        """Centrada en la pantalla del cursor y con el tamaño de su escala."""
        monitores = winapi.monitores() or [winapi.monitor_de_reserva()]
        m = bajo_cursor(monitores, *winapi.posicion_cursor()) or principal(monitores)
        izq, arriba, der, abajo = m.trabajo
        ancho = min(int(ANCHO * m.escala), der - izq)
        alto = min(int(ALTO * m.escala), abajo - arriba)
        winapi.mover_ventana(
            self._hwnd, izq + (der - izq - ancho) // 2, arriba + (abajo - arriba - alto) // 2, ancho, alto
        )

    # --------------------------------------------------------------- la página
    def lista(self) -> None:
        """La página ya se ha pintado: se enseña la ventana, sin destello en blanco."""
        self._hwnd = self._ventana.native.Handle.ToInt64()
        self._titulo(tema_efectivo_app(self._base))
        self._poner_icono()
        self._colocar()
        self._ventana.show()
        self._colocar()                     # al enseñarla puede cambiar de escala
        winapi.traer_al_frente(self._hwnd)
        self._enviar("lista")

    def _leer(self, formulario: dict) -> dict:
        return leer_cfg(formulario, self._base, self._hoy)

    def cambiar(self, formulario: dict) -> dict:
        cfg, azar = self._leer(formulario), formulario.get("azar")
        nueva = visual(cfg, azar)
        if nueva != self._ultima_visual:
            self._ultima_visual = nueva
            self._enviar("previsualizar", visual=nueva)
        a = aspecto(cfg, azar)
        self._titulo(a["tema"])
        return {**a, "duracion_hoy": duracion_de_hoy(cfg, self._hoy)}

    def dado(self, formulario: dict) -> dict:
        cfg = self._leer(formulario)
        favoritos = cfg["favoritos"] if cfg["origen_color"] == "favoritos" else ()
        return generar(fondo_barra(tema_efectivo_barra(cfg)), favoritos)

    def crear_tema(self, formulario: dict, desde: str, color: str = "") -> dict | None:
        """Semillas de «Mi tema»: desde un color, desde el acento de Windows o al azar."""
        if desde == "azar":
            semillas = semillas_al_azar()
        elif desde == "windows":
            acento = winapi.color_acento()
            if not acento:
                return None
            semillas = semillas_de(acento, winapi.tema_sistema_apps())
        else:
            base = base_tema(tema_efectivo_app(self._leer(formulario)))
            semillas = semillas_de(color, base)
        return {"tinte": semillas["acento"], **semillas}

    def temas(self, formulario: dict) -> dict:
        return muestras_temas(self._leer(formulario))

    def colores_tema(self, formulario: dict) -> dict:
        return paleta_tema(tema_efectivo_app(self._leer(formulario)))

    def elegir_imagen(self) -> str | None:
        import webview
        elegidas = self._ventana.create_file_dialog(
            webview.FileDialog.OPEN,
            file_types=(f"{tx('celebracion.tipo_imagenes')} (*.png;*.webp;*.gif;*.jpg;*.jpeg)",
                        f"{tx('celebracion.tipo_todos')} (*.*)"),
        )
        return elegidas[0] if elegidas else None

    def probar(self, formulario: dict, que: str) -> None:
        if que in ("aviso", "celebracion"):
            self._enviar(f"probar_{que}", cfg=self._leer(formulario))

    def calcular(self, gastos: dict, horario: list) -> dict:
        return calcular_gastos(gastos, horario, self._datos["gastos_estado"], self._hoy)

    def proximos(self, agenda: dict) -> dict:
        return proximos_avisos(agenda, self._reloj(), self._recordatorios)

    def guardar(self, formulario: dict) -> dict:
        try:
            resultado = validar(
                formulario, self._base, self._hoy, self._calendario, self._recordatorios)
        except NoValido as e:
            return {"mensaje": e.mensaje, "pagina": e.pagina, "campo": e.campo}
        resultado.pop("tipo")
        self._enviar("aceptar", **resultado)
        self._ventana.destroy()
        return {}

    def cancelar(self) -> None:
        self._ventana.destroy()


def main() -> None:
    conexion = conectar()
    try:
        datos = leer(conexion)
        winapi.activar_dpi_por_monitor()
        import webview
        puente = Puente(conexion, datos)
        inicial = {
            **aspecto(puente._base, datos["formulario"]["azar"]),
            "duracion_hoy": duracion_de_hoy(puente._base, puente._hoy),
        }
        puente._ventana = webview.create_window(
            tx("app.titulo_configurar", nombre=NOMBRE_APP, version=VERSION),
            html=pagina({
                **{k: v for k, v in datos.items() if k != "gastos_estado"},
                "opciones": opciones(), "aspecto": inicial, "temas": muestras_temas(puente._base),
            }),
            js_api=puente, width=ANCHO, height=ALTO, min_size=(ANCHO_MIN, ALTO_MIN), hidden=True,
            background_color=inicial["tokens"]["fondo"], text_select=True,
        )
        threading.Thread(target=puente._escuchar, daemon=True).start()
        webview.start(puente._comprobar_motor, gui="edgechromium", private_mode=True)
    except Exception as error:
        try:
            escribir(conexion, {"tipo": "fallo", "detalle": f"{type(error).__name__}: {error}"})
        except ERRORES:
            pass
    finally:
        conexion.close()
        os._exit(0)                         # los hilos de .NET a veces no acaban solos
