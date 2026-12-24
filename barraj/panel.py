"""El panel de la bandeja: lo que más se usa, a un clic y con el tema de la app."""

import sys
import time
import tkinter as tk
from typing import TYPE_CHECKING, Callable, NamedTuple

from PIL import Image, ImageTk

from . import dibujo, winapi
from .color import mezclar
from .contenido import Contenido, contenido
from .monitores import Monitor, Rect, alto_px, bajo_cursor, colocar_junto, principal, redondear
from .recordatorios import NoEntendido
from .temas import TEMAS
from .textos import tx
from .ventanas import medir_texto

if TYPE_CHECKING:
    from .barra import BarraJ

# Medidas a 96 ppp: se multiplican por la escala del monitor en el que sale
ANCHO = 344
MARGEN = 14
HUECO = 8
SEPARACION = 12                     # con el icono y con los bordes de la pantalla
RADIO = 6
TESELA_ALTO = 72
BOTON_ALTO = 32
MINI_ALTO = 6
LETRA, LETRA_PEQUENA, LETRA_TITULO = 13, 12, 17

INTERVALO_VIGILAR_MS = 40           # si se ha pulsado fuera o ha perdido el foco
RECIEN_CERRADO_S = 0.3              # el clic derecho que lo acaba de cerrar no lo vuelve a abrir
ESPERA_CONFIRMAR_S = 0.4            # un doble clic en Terminar no lo confirma


class Zona(NamedTuple):
    """Algo que se pulsa. `imagenes` son su fondo en reposo, con el ratón encima y pulsado."""
    rect: Rect
    accion: Callable[[], None]
    item: int
    imagenes: tuple[ImageTk.PhotoImage, ImageTk.PhotoImage, ImageTk.PhotoImage]


class Panel:
    """
    Se dibuja entero cada vez que cambia lo que enseña: `contenido` dice qué toca, y las
    piezas ya están hechas de antes. La ventana se reutiliza, para que salga al momento.
    """

    def __init__(self, app: "BarraJ") -> None:
        self.app = app
        self.abierto = False
        self.fallido = False                # si algo falla, desde entonces sale el menú de Windows
        self._cerrado_por_fuera = -1.0
        self._no_abrir = False
        self._ancla: Rect = (0, 0, 0, 0)
        self._monitor: Monitor | None = None
        self._pintado: tuple | None = None
        self._zonas: dict[str, Zona] = {}
        self._fotos: dict[tuple, ImageTk.PhotoImage] = {}
        self._encima: str | None = None     # zona con el ratón
        self._pulsada: str | None = None
        self._foco: str | None = None       # zona con el foco del teclado; «rapido» es el campo
        self._con_teclado = False           # el foco solo se dibuja si se está usando
        self._confirmar_desde: float | None = None
        self._mensaje = ("", False)         # del recordatorio rápido: (texto, es un error)
        self._turno = 0
        self._tuvo_foco = False

        self.ventana = tk.Toplevel(app.root)
        self.ventana.withdraw()
        self.ventana.overrideredirect(True)
        self.ventana.attributes("-topmost", True)
        self.lienzo = tk.Canvas(self.ventana, highlightthickness=0, bd=0, takefocus=0)
        self.lienzo.pack(fill="both", expand=True)
        self.texto = tk.StringVar(app.root)
        self.campo = tk.Entry(self.lienzo, textvariable=self.texto, relief="flat", bd=0, highlightthickness=0)
        self._item_campo = self.lienzo.create_window(0, 0, window=self.campo, anchor="w")
        self._enlazar()

    # ----------------------------------------------------------- abrir y cerrar
    def clic_abajo(self) -> None:
        """El botón derecho ha bajado sobre el icono: si estaba abierto, ese clic lo cierra."""
        self._no_abrir = self.abierto or time.monotonic() - self._cerrado_por_fuera < RECIEN_CERRADO_S
        self.cerrar()

    def alternar(self) -> bool:
        """Al soltar el botón derecho sobre el icono. False si hay que sacar el menú de Windows."""
        if self.fallido:
            return False
        if self._no_abrir or self.abierto:
            self._no_abrir = False
            self.cerrar()
            return True
        try:
            self.abrir()
        except Exception:
            self._fallo()
            return False
        return True

    def abrir(self) -> None:
        x, y = winapi.posicion_cursor()
        icono = self.app.bandeja.rect_icono() if self.app.bandeja else None
        self._ancla = icono or (x, y, x + 1, y + 1)
        monitores = self.app.monitores
        self._monitor = bajo_cursor(monitores, (self._ancla[0] + self._ancla[2]) // 2,
                                    (self._ancla[1] + self._ancla[3]) // 2) or principal(monitores)
        self._encima = self._pulsada = self._foco = None
        self._con_teclado, self._confirmar_desde, self._mensaje = False, None, ("", False)
        self._pintado = None
        self._dibujar()
        self.ventana.deiconify()
        self.ventana.update_idletasks()
        self.hwnd = winapi.hwnd_de(self.ventana)
        winapi.esquinas_redondeadas(self.hwnd, self._t["borde"])
        self.ventana.lift()
        self.ventana.focus_force()
        winapi.poner_delante(self.hwnd)
        self.abierto, self._tuvo_foco = True, False
        winapi.PANEL = self.hwnd            # desde aquí, la barra no se le pone encima
        self._turno += 1
        self._vigilar(self._turno)
        self.app.diagnostico_panel(self)

    def cerrar(self) -> None:
        if not self.abierto:
            return
        self.abierto = False
        winapi.PANEL = None
        self.ventana.withdraw()

    def _vigilar(self, turno: int) -> None:
        """Se cierra al pulsar fuera y al pasar a otra ventana, también con Alt+Tab."""
        if not self.abierto or turno != self._turno:
            return
        delante = winapi.en_primer_plano(self.hwnd)
        self._tuvo_foco = self._tuvo_foco or delante
        fuera = winapi.boton_pulsado() and not self._contiene(*winapi.posicion_cursor())
        if fuera or (self._tuvo_foco and not delante):
            self._cerrado_por_fuera = time.monotonic()
            self.cerrar()
            return
        self.app.root.after(INTERVALO_VIGILAR_MS, self._vigilar, turno)

    def _contiene(self, x: int, y: int) -> bool:
        izq, arriba, der, abajo = self.rect
        return izq <= x < der and arriba <= y < abajo

    def _fallo(self) -> None:
        """Que un error del panel no deje a nadie sin poder cerrar BarraJ."""
        self.fallido = True
        self.cerrar()
        try:
            self.ventana.withdraw()         # por si ha fallado a medio abrir
        except tk.TclError:
            pass
        self.app.root.report_callback_exception(*sys.exc_info())

    def preparar(self) -> None:
        """Deja hechas las piezas al arrancar: la primera vez se abre tan rápido como las demás."""
        try:
            self._monitor = principal(self.app.monitores)
            self._dibujar()
        except Exception:
            self._fallo()

    # ------------------------------------------------------------------ dibujo
    def refrescar(self) -> None:
        """Cada segundo y tras cada cambio. Si nada es distinto, no hace nada."""
        if not self.abierto:
            return
        try:
            self._dibujar()
        except Exception:
            self._fallo()

    def _px(self, valor: float) -> int:
        return redondear(valor * self._monitor.escala)

    def _foto(self, clave: tuple, crear) -> ImageTk.PhotoImage:
        foto = self._fotos.get(clave)
        if foto is None:
            if len(self._fotos) > 400:
                self._fotos.clear()
            foto = self._fotos[clave] = ImageTk.PhotoImage(crear())
        return foto

    def _caja(self, x, y, ancho, alto, fondo, borde=None, radio=RADIO) -> int:
        return self.lienzo.create_image(x, y, anchor="nw", tags="p", image=self._foto_caja(ancho, alto, fondo, borde, radio))

    def _foto_caja(self, ancho, alto, fondo, borde, radio=RADIO, grosor=1) -> ImageTk.PhotoImage:
        datos = (ancho, alto, self._px(radio), fondo, borde, grosor)
        return self._foto(("caja", *datos), lambda: dibujo.caja(*datos))

    def _icono(self, nombre: str, cx, cy, lado: int, color: str) -> None:
        lado = self._px(lado)
        self.lienzo.create_image(
            cx - lado // 2, cy - lado // 2, anchor="nw", tags="p",
            image=self._foto((nombre, lado, color), lambda: dibujo.icono(nombre, lado, color)))

    def _fuente(self, tamano: int, negrita: bool = False) -> tuple:
        return ("Segoe UI Semibold" if negrita else "Segoe UI", -self._px(tamano))

    def _letrero(self, x, y, texto: str, color: str, tamano=LETRA, negrita=False, ancho=None, anchor="nw") -> int:
        """Escribe y devuelve el alto que ocupa."""
        kw = {"width": ancho} if ancho else {}
        fuente = self._fuente(tamano, negrita)
        self.lienzo.create_text(x, y, text=texto, fill=color, font=fuente, anchor=anchor, tags="p", **kw)
        return medir_texto(self.lienzo, texto, fuente, ancho)[1]

    def _zona(self, nombre: str, x, y, ancho, alto, accion, fondo=None, borde=None, encima=None, pulsada=None) -> None:
        """Registra algo que se pulsa y pinta su fondo. `fondo` None: solo se nota con el ratón encima."""
        t = self._t
        reposo, encima, pulsada = fondo or t["fondo"], encima or t["boton_activo"], pulsada or t["boton"]
        borde_reposo = borde or (None if fondo is None else t["borde"])
        imagenes = tuple(self._foto_caja(ancho, alto, f, borde_reposo) for f in (reposo, encima, pulsada))
        item = self.lienzo.create_image(x, y, anchor="nw", tags="p", image=imagenes[self._estado(nombre)])
        self._zonas[nombre] = Zona((x, y, x + ancho, y + alto), accion, item, imagenes)

    def _boton(self, nombre: str, x, y, ancho, texto: str, accion, icono=None, destacado=False, alto=BOTON_ALTO) -> None:
        t, alto = self._t, self._px(alto)
        letra = t["texto"]
        if destacado:
            letra = t["acento_texto"]
            self._zona(nombre, x, y, ancho, alto, accion, t["acento"], t["acento"], *self._acentos())
        else:
            self._zona(nombre, x, y, ancho, alto, accion, t["boton"])
        cx = x + ancho // 2
        if icono:
            ancho_texto = medir_texto(self.lienzo, texto, self._fuente(LETRA))[0]
            entero = self._px(18 + 7) + ancho_texto
            self._icono(icono, cx - entero // 2 + self._px(9), y + alto // 2, 18, letra)
            self._letrero(cx - entero // 2 + self._px(25), y + alto // 2, texto, letra, anchor="w")
        else:
            self._letrero(cx, y + alto // 2, texto, letra, anchor="center")

    def _acentos(self) -> tuple[str, str]:
        """El acento con el ratón encima y pulsado: alejándose de su letra, para no perder contraste."""
        acento, letra = self._t["acento"], self._t["acento_texto"]
        lejos = "#ffffff" if sum(bytes.fromhex(letra[1:])) < 384 else "#000000"
        return mezclar(acento, lejos, .1), mezclar(acento, lejos, .2)

    def _estado(self, nombre: str) -> int:
        if nombre != self._encima:
            return 0
        return 2 if nombre == self._pulsada else 1

    def _dibujar(self) -> None:
        c = contenido(self.app)
        tira = self._mini_barra() if c.barra else None
        t = TEMAS[self.app.tema_ui]
        ahora = (c, tuple(t.items()), self._monitor, self._ancla, self._mensaje, self._foco, self._con_teclado,
                 self._confirmar_desde, tira and tira.tobytes())
        if ahora == self._pintado:
            return
        self._pintado, self._t = ahora, t
        self.ventana.configure(bg=t["fondo"])
        self.lienzo.configure(bg=t["fondo"])
        suelo = 0 if self.app.en_espera else alto_px(self.app.altura, self._monitor)
        libre = self._monitor.trabajo[3] - self._monitor.trabajo[1] - suelo - 2 * self._px(SEPARACION)
        alto = self._contenido(c, tira)
        # En una pantalla baja, Terminar no se queda fuera: antes se quita lo que menos falta hace
        while alto > libre and len(c.pendientes) > 1:
            c = contenido(self.app, len(c.pendientes) - 1)
            alto = self._contenido(c, tira)
        if alto > libre:
            alto = self._contenido(c, tira, pista=False)
        if alto > libre and self._confirmar_desde is not None:
            alto = self._contenido(c, tira, solo_pregunta=True)
        ancho = self._px(ANCHO)
        x, y = colocar_junto(self._ancla, (ancho, alto), self._monitor.trabajo, self._px(SEPARACION), suelo)
        self.rect = (x, y, x + ancho, y + alto)
        self.ventana.geometry(f"{ancho}x{alto}+{x}+{y}")
        if self._foco not in self._zonas:   # lo que tenía el foco ya no está
            self._foco = None
        self._anillo()
        if self.abierto:
            self.app.diagnostico_panel(self)

    def _contenido(self, c: Contenido, tira: Image.Image | None, pista=True, solo_pregunta=False) -> int:
        """Pinta todo de arriba abajo y devuelve el alto."""
        self._zonas = {}
        self.lienzo.delete("p")
        px, t, app = self._px, self._t, self.app
        x, ancho = px(MARGEN), px(ANCHO) - 2 * px(MARGEN)
        y = px(MARGEN) - px(2)
        y += self._letrero(x, y, c.titulo, t["texto"], LETRA_TITULO, True, ancho) + px(1)
        y += self._letrero(x, y, c.detalle, t["texto_tenue"], ancho=ancho) + px(9)
        if tira:
            foto = self._tira = ImageTk.PhotoImage(dibujo.redondear_tira(tira, t["fondo"]))
            self.lienzo.create_image(x, y, anchor="nw", tags="p", image=foto)
            y += tira.height + px(13)
        if solo_pregunta:
            return self._terminar(c, x, y, ancho)
        if c.deshacer:
            self._boton("deshacer", x, y, ancho, tx("panel.deshacer"), app.deshacer_descanso_auto, "deshacer")
            y += px(BOTON_ALTO + HUECO)
        if c.pendientes:
            y = self._pendientes(c, x, y, ancho)
        if c.empezar:
            self._boton("empezar", x, y, ancho, tx("panel.empezar"), app.empezar_ahora, "empezar", True, 38)
            y += px(38 + HUECO)
        y = self._teselas(c, x, y, ancho, pista)
        y = self._raya(x, y, ancho)
        if c.duracion:
            y = self._hoy_trabajo(c, x, y, ancho)
        y = self._rapido(x, y, ancho)
        medio = (ancho - px(HUECO)) // 2
        for i, (nombre, icono) in enumerate((("gastos", "gastos"), ("recordatorios", "reloj"))):
            self._boton(nombre, x + i * (medio + px(HUECO)), y, medio, tx(f"panel.{nombre}"),
                        lambda n=nombre: self._configurar(n), icono)
        y = self._raya(x, y + px(BOTON_ALTO + 12), ancho)
        return self._terminar(c, x, y, ancho)

    def _raya(self, x, y, ancho) -> int:
        self.lienzo.create_line(x, y, x + ancho, y, fill=self._t["borde"], tags="p")
        return y + self._px(12)

    def _teselas(self, c: Contenido, x, y, ancho, con_pista: bool) -> int:
        """Lo que más se usa, en grande."""
        px, t = self._px, self._t
        teselas = [
            ("silenciar", "silencio" if c.silencio else "campana",
             tx("panel.en_silencio" if c.silencio else "panel.silenciar"), self.app.alternar_silencio),
            ("configurar", "ajustes", tx("panel.configurar"), self._configurar),
        ]
        if c.colores:
            teselas.insert(0, ("colores", "dado", tx("panel.colores"), self.app.tirar_dado))
        lado, alto = (ancho - px(HUECO) * (len(teselas) - 1)) // len(teselas), px(TESELA_ALTO)
        for i, (nombre, icono, texto, accion) in enumerate(teselas):
            tx1 = x + i * (lado + px(HUECO))
            activa = nombre == "silenciar" and c.silencio
            letra = t["acento_texto"] if activa else t["texto"]
            if activa:
                self._zona(nombre, tx1, y, lado, alto, accion, t["acento"], t["acento"], *self._acentos())
            else:
                self._zona(nombre, tx1, y, lado, alto, accion, t["boton"])
            self._icono(icono, tx1 + lado // 2, y + px(26), 26, letra)
            self._letrero(tx1 + lado // 2, y + px(54), texto, letra, LETRA_PEQUENA, anchor="center")
            if nombre == "colores" and c.favorito is not None:
                # Después que su tesela: al pulsar, manda la que está encima
                lado_e = px(26)
                self._zona("favorito", tx1 + lado - lado_e - px(3), y + px(3), lado_e, lado_e,
                           self.app.guardar_favorito, t["boton"], t["boton"], t["borde"])
                self._icono("estrella_llena" if c.favorito else "estrella",
                            tx1 + lado - lado_e // 2 - px(3), y + px(3) + lado_e // 2, 18, t["texto"])
        if not con_pista:
            return y + alto + px(10)
        y += alto + px(7)
        pista = tx("panel.pista_en_silencio" if c.silencio else "panel.pista_silenciar")
        return y + self._letrero(x, y, pista, t["texto_tenue"], LETRA_PEQUENA, ancho=ancho) + px(10)

    def _pendientes(self, c: Contenido, x, y, ancho) -> int:
        """Lo que venció en silencio. Se queda hasta que se da por visto."""
        px, t = self._px, self._t
        dentro, hueco = ancho - 2 * px(11), px(3)
        lineas = [texto for _, texto in c.pendientes]
        if c.quedan:
            lineas.append(tx("panel.y_mas", n=c.quedan))
        altos = [medir_texto(self.lienzo, s, self._fuente(LETRA), dentro)[1] for s in lineas]
        titulo = medir_texto(self.lienzo, tx("panel.mientras"), self._fuente(LETRA_PEQUENA), dentro)[1]
        alto = px(9) + titulo + sum(altos) + hueco * len(altos) + px(8 + 28 + 10)
        self._caja(x, y, ancho, alto, t["superficie"], t["acento"])
        yy = y + px(9)
        self._letrero(x + px(11), yy, tx("panel.mientras"), t["texto_tenue"], LETRA_PEQUENA, ancho=dentro)
        yy += titulo + hueco
        for texto, h in zip(lineas, altos):
            self._letrero(x + px(11), yy, texto, t["texto"], ancho=dentro)
            yy += h + hueco
        claves = [clave for clave, _ in c.pendientes]
        self._boton("visto", x + px(11), yy + px(5), px(84), tx("panel.visto"),
                    lambda: self.app.dar_por_vistos(claves), alto=28)
        return y + alto + px(10)

    def _hoy_trabajo(self, c: Contenido, x, y, ancho) -> int:
        px, t = self._px, self._t
        alto, lado = px(BOTON_ALTO), px(BOTON_ALTO)
        medio = y + alto // 2
        self._letrero(x, medio, tx("panel.hoy_trabajo"), t["texto"], anchor="w")
        otra = px(58)
        derecha = x + ancho - otra - px(6)
        for nombre, minutos, izq in (("menos", c.menos, derecha - 2 * lado - px(52)), ("mas", c.mas, derecha - lado)):
            if minutos is not None:
                self._zona(nombre, izq, y, lado, alto, lambda m=minutos: self.app.cambiar_duracion(m), t["boton"])
                self._icono(nombre, izq + lado // 2, medio, 16, t["texto"])
        self._letrero(derecha - lado - px(26), medio, c.duracion, t["texto"], LETRA + 1, True, anchor="center")
        self._zona("otra", x + ancho - otra, y, otra, alto, lambda: self._configurar("general"))
        self._letrero(x + ancho - otra // 2, medio, tx("panel.otra"), t["texto"], anchor="center")
        return y + alto + px(HUECO)

    def _rapido(self, x, y, ancho) -> int:
        """Un recordatorio en una línea. El campo es siempre el mismo: solo se recoloca."""
        px, t = self._px, self._t
        alto, boton = px(BOTON_ALTO), px(BOTON_ALTO)
        largo = ancho - boton - px(6)
        self._zona("rapido", x, y, largo, alto, self.campo.focus_set, t["superficie"], t["texto_tenue"],
                   t["superficie"], t["superficie"])
        vacio = not self.texto.get() and self._foco != "rapido"
        self.campo.configure(
            font=self._fuente(LETRA), bg=t["superficie"], fg=t["texto"], insertbackground=t["texto"],
            selectbackground=t["acento"], selectforeground=t["acento_texto"])
        self.lienzo.itemconfigure(
            self._item_campo, width=largo - 2 * px(9), height=alto - px(8), state="hidden" if vacio else "normal")
        self.lienzo.coords(self._item_campo, x + px(9), y + alto // 2)
        if vacio:
            self._letrero(x + px(10), y + alto // 2, tx("panel.rapido"), t["texto_tenue"], anchor="w")
        self._zona("anadir", x + ancho - boton, y, boton, alto, self._anadir, t["boton"])
        self._icono("mas", x + ancho - boton // 2, y + alto // 2, 16, t["texto"])
        y += alto + px(HUECO)
        texto, mal = self._mensaje
        if texto:
            y += self._letrero(x, y - px(3), texto, t["error"] if mal else t["texto"], LETRA_PEQUENA, ancho=ancho) + px(5)
        return y

    def _terminar(self, c: Contenido, x, y, ancho) -> int:
        px, t = self._px, self._t
        y -= px(5)
        if self._confirmar_desde is None:
            texto = tx("panel.terminar")
            largo = px(18 + 7 + 20) + medir_texto(self.lienzo, texto, self._fuente(LETRA))[0]
            self._zona("terminar", x - px(8), y, largo, px(BOTON_ALTO), self._preguntar)
            self._icono("apagar", x + px(9), y + px(BOTON_ALTO) // 2, 18, t["texto"])
            self._letrero(x + px(25), y + px(BOTON_ALTO) // 2, texto, t["texto"], anchor="w")
            return y + px(BOTON_ALTO) + px(7)
        pregunta = tx("panel.terminar_jornada" if c.barra else "panel.terminar_espera")
        y += self._letrero(x, y + px(4), pregunta, t["texto"], ancho=ancho) + px(4 + 8)
        medio = (ancho - px(HUECO)) // 2
        # Cancelar queda donde estaba Terminar: pulsar dos veces seguidas no cierra nada
        self._boton("cancelar", x, y, medio, tx("comun.cancelar"), self._no_terminar)
        self._boton("confirmar", x + medio + px(HUECO), y, medio, tx("panel.terminar"), self._si_terminar, destacado=True)
        return y + px(BOTON_ALTO) + px(MARGEN)

    def _mini_barra(self) -> Image.Image:
        """La barra en pequeño, con los colores de hoy."""
        app, ancho = self.app, self._px(ANCHO) - 2 * self._px(MARGEN)
        k = ancho / app.ancho
        segmentos = [(redondear(a * k), redondear(b * k), e) for a, b, e in app.segmentos_a_la_vista()]
        return app.pintor.pintar(
            ancho, max(4, self._px(MINI_ALTO)), TEMAS[app.tema_ui]["boton_activo"], segmentos,
            app.progreso_real, 0.0, 0.0, redondear(app.px_borde * k), [])

    # ---------------------------------------------------------------- acciones
    def _configurar(self, pagina: str = "") -> None:
        self.cerrar()                       # y luego, porque se queda esperando a la ventana
        self.app.root.after(1, lambda: self.app.pedir_configuracion(pagina=pagina))

    def _anadir(self) -> None:
        try:
            self._mensaje = (self.app.avisador.anadir(self.texto.get()), False)
        except NoEntendido as error:        # lo escrito se queda, para corregirlo
            self._mensaje = (str(error), True)
            self._enfocar("rapido")
            return
        self.texto.set("")

    def _preguntar(self) -> None:
        self._confirmar_desde = time.monotonic()
        self._enfocar("cancelar", dibujar=False)

    def _no_terminar(self) -> None:
        self._confirmar_desde = None
        self._enfocar("terminar", dibujar=False)

    def _si_terminar(self) -> None:
        if time.monotonic() - self._confirmar_desde >= ESPERA_CONFIRMAR_S:
            self.cerrar()
            self.app.terminar()

    def pulsar(self, nombre: str) -> None:
        zona = self._zonas.get(nombre)
        if zona is None:
            return
        try:
            zona.accion()
        except Exception:
            self._fallo()
            return
        self.refrescar()

    # --------------------------------------------------------- ratón y teclado
    def _enlazar(self) -> None:
        self.lienzo.bind("<Motion>", lambda e: self._raton(self._en(e.x, e.y)))
        self.lienzo.bind("<Leave>", lambda _e: self._raton(None))
        self.lienzo.bind("<ButtonPress-1>", self._bajar)
        self.lienzo.bind("<ButtonRelease-1>", self._soltar)
        self.ventana.bind("<Escape>", lambda _e: self.cerrar())
        for tecla, paso in (("<Tab>", 1), ("<Shift-Tab>", -1), ("<Down>", 1), ("<Up>", -1)):
            self.ventana.bind(tecla, lambda _e, p=paso: self._mover_foco(p))
        for tecla, paso in (("<Right>", 1), ("<Left>", -1)):    # en el campo son para el texto
            self.ventana.bind(tecla, lambda _e, p=paso: None if self._foco == "rapido" else self._mover_foco(p))
        self.ventana.bind("<Return>", lambda _e: self._entrar())
        self.ventana.bind("<KP_Enter>", lambda _e: self._entrar())
        self.ventana.bind("<space>", lambda _e: None if self._foco == "rapido" else self._entrar())
        self.campo.bind("<FocusIn>", lambda _e: self._campo_enfocado())
        self.campo.bind("<Key>", lambda _e: self._al_escribir())
        try:
            self.ventana.bind("<ISO_Left_Tab>", lambda _e: self._mover_foco(-1))
        except tk.TclError:
            pass                            # Mayús+Tab en Linux, para las pruebas

    def _en(self, x: int, y: int) -> str | None:
        for nombre, zona in reversed(self._zonas.items()):
            izq, arriba, der, abajo = zona.rect
            if izq <= x < der and arriba <= y < abajo:
                return nombre
        return None

    def _raton(self, nombre: str | None) -> None:
        if nombre == self._encima:
            return
        antes, self._encima = self._encima, nombre
        self.lienzo.configure(cursor="xterm" if nombre == "rapido" else "")
        for n in (antes, nombre):
            self._repintar(n)

    def _repintar(self, nombre: str | None) -> None:
        zona = self._zonas.get(nombre)
        if zona:
            self.lienzo.itemconfigure(zona.item, image=zona.imagenes[self._estado(nombre)])

    def _bajar(self, e) -> None:
        self._con_teclado = False
        self._pulsada = self._encima = self._en(e.x, e.y)
        self._repintar(self._pulsada)

    def _soltar(self, e) -> None:
        """Como cualquier botón: solo cuenta si se suelta donde se pulsó."""
        pulsada, self._pulsada = self._pulsada, None
        self._repintar(pulsada)
        if pulsada and self._en(e.x, e.y) == pulsada:
            self._enfocar(pulsada, dibujar=False)
            self.pulsar(pulsada)
            self._raton(self._en(e.x, e.y))

    def _enfocar(self, nombre: str | None, dibujar: bool = True) -> None:
        self._foco = nombre
        if nombre == "rapido":
            self.lienzo.itemconfigure(self._item_campo, state="normal")
            self.campo.focus_set()
        else:
            self.lienzo.focus_set()
        if dibujar:
            self.refrescar()

    def _mover_foco(self, paso: int) -> str:
        nombres = list(self._zonas)
        if self._foco in nombres:
            i = (nombres.index(self._foco) + paso) % len(nombres)
        else:
            i = 0 if paso > 0 else -1
        self._con_teclado = True
        self._enfocar(nombres[i])
        return "break"

    def _entrar(self) -> str:
        self._con_teclado = True
        if self._foco == "rapido":
            self.pulsar("anadir")
        elif self._foco:
            self.pulsar(self._foco)
        return "break"

    def _campo_enfocado(self) -> None:
        if self._foco != "rapido":
            self._foco = "rapido"
            self.refrescar()

    def _al_escribir(self) -> None:
        if self._mensaje[0]:                # el error ya se ha leído
            self._mensaje = ("", False)
            self.app.root.after_idle(self.refrescar)

    def _anillo(self) -> None:
        """El foco del teclado: dos trazos, para que se vea sobre cualquier fondo."""
        zona = self._zonas.get(self._foco) if self._con_teclado or self._foco == "rapido" else None
        if zona is None:
            return
        izq, arriba, der, abajo = zona.rect
        if self._foco == "rapido":
            fuera, grosor = 0, max(1, self._px(1.5))
        else:
            fuera, grosor = self._px(3), self._px(2)
        foto = self._foto_caja(der - izq + 2 * fuera, abajo - arriba + 2 * fuera, None, self._t["acento"],
                               RADIO + 2, grosor)
        self.lienzo.create_image(izq - fuera, arriba - fuera, anchor="nw", tags="p", image=foto)

    # ------------------------------------------------------------ diagnóstico
    def datos(self) -> dict:
        """Dónde ha salido cada cosa, para diagnostico.log y las pruebas."""
        izq, arriba = self.rect[:2]
        return {
            "rect": list(self.rect), "ancla": list(self._ancla), "monitor": self._monitor._asdict(),
            "zonas": {n: [z.rect[0] + izq, z.rect[1] + arriba, z.rect[2] + izq, z.rect[3] + arriba]
                      for n, z in self._zonas.items()},
        }
