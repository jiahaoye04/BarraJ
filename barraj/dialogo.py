"""Ventana de configuración en tkinter: pestañas, tema claro u oscuro y vista previa."""

import copy
import os
import time
import tkinter as tk
from tkinter import colorchooser, filedialog

from PIL import ImageTk

from .animacion import (
    BRILLO_ATAQUE, BRILLO_CAIDA, SALTO_BASE_S, envolvente_brillo, respiracion, suavizar_salida,
)
from .azar import estilo_del_dia
from .color import color_contraste
from .config import (
    ALTURA_MAX, ALTURA_MIN, COLORES_BURBUJA, COLORES_MAX, COLORES_MIN, ESTILOS_COLOR, FAVORITOS_MAX,
    HITOS_DEF, ORIGENES_COLOR, TEMAS_APP, TEMAS_BARRA, TIPOS_HITO,
    config_por_defecto, entero, normalizar_config,
)
from .emojis import separar_emojis
from .generador import semillas_al_azar, semillas_de
from .monitores import Monitor, buscar, ficha, ordenados
from .pintor import BRILLO_ANCHO, ESTELA_SALTO, PintorBarra, recortar_segmentos
from .temas import (
    INTERVALO_TEMA_S, PALETAS, TEMAS, base_tema, estilo_en_tema, fondo_barra, paleta_tema,
    tema_efectivo_app, tema_efectivo_barra, usar_tema_propio,
)
from .textos import tx
from .tiempo import (
    ORDEN_CURVAS, curva_recomendada, formatear_hhmm, minutos_hhmm, parsear_hhmm, valor_hito_valido,
)
from .ventanas import FUENTE, FUENTE_NEGRITA
from .version import NOMBRE_APP, VERSION
from .winapi import barra_titulo_oscura, color_acento, hwnd_de, tema_sistema_apps

CLAVES_VISUALES = (
    "estilo_trabajo", "estilo_descanso", "color_extra", "altura", "marcas_hora",
    "tema_barra", "tema_app", "atenuacion", "brillo", "brillo_modo", "saltos",
    "preaviso_s", "tema_propio", "burbuja_color", "burbuja_fondo",
    "monitor_modo", "monitor_fijo", "monitores_cadena",
)


class DialogoConfiguracion(tk.Toplevel):
    PESTANAS = ["general", "barra", "monitores", "avisos", "celebracion", "apariencia"]

    def __init__(
        self,
        padre: tk.Tk,
        inicio: str,
        cfg: dict,
        al_previsualizar=None,
        al_probar_celebracion=None,
        al_probar_aviso=None,
        con_windows: bool = False,
        azar: dict | None = None,
        al_tirar_dado=None,
        monitores: list[Monitor] = (),
    ):
        super().__init__(padre)
        self.withdraw()
        self.resultado = None
        self.con_windows = con_windows
        self.azar = azar                    # colores al azar de hoy, o None
        self.al_tirar_dado = al_tirar_dado
        self.monitores = ordenados(list(monitores))
        self.cfg = copy.deepcopy(cfg)
        self.al_previsualizar = al_previsualizar
        self.al_probar_celebracion = al_probar_celebracion
        self.al_probar_aviso = al_probar_aviso
        self.nombre_tema = tema_efectivo_app(cfg)
        self.t = TEMAS[self.nombre_tema]
        self.estilos = {
            "trabajo": copy.deepcopy(cfg["estilo_trabajo"]),
            "descanso": copy.deepcopy(cfg["estilo_descanso"]),
        }
        self.favoritos = copy.deepcopy(cfg["favoritos"])
        self.tema_propio = dict(cfg["tema_propio"])
        self.burbuja_fondo = cfg["burbuja_fondo"]
        self.color_extra = cfg["color_extra"]
        self.pintor = PintorBarra()
        self._ultima_visual = None
        self._foto_previa = None
        self._id_vista = None
        self.filas_hitos: list[dict] = []
        self._widgets: list[tuple] = []
        self.pestana_actual = "general"
        self._tema_sistema: str | None = None
        self._t_tema_sistema = 0.0

        self.title(tx("app.titulo_configurar", nombre=NOMBRE_APP, version=VERSION))
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.configure(bg=self.t["fondo"], padx=16, pady=12)

        self._construir_pestanas()
        self._pagina_general(self.paginas["general"], inicio)
        self._pagina_barra(self.paginas["barra"])
        self._pagina_monitores(self.paginas["monitores"])
        self._pagina_avisos(self.paginas["avisos"])
        self._pagina_celebracion(self.paginas["celebracion"])
        self._pagina_apariencia(self.paginas["apariencia"])
        self._construir_pie()
        self._mostrar_pestana("general")
        self._pintar_colores()
        self._actualizar_etiqueta_curva()
        self._actualizar_etiqueta_atenuacion()
        self._refrescar_estados()

        self.bind("<Escape>", lambda _e: self._cancelar())
        self.protocol("WM_DELETE_WINDOW", self._cancelar)
        self.bind_all("<MouseWheel>", self._rueda)

        self.update_idletasks()
        barra_titulo_oscura(hwnd_de(self), base_tema(self.nombre_tema) == "oscuro")
        x = (self.winfo_screenwidth() - self.winfo_reqwidth()) // 2
        y = (self.winfo_screenheight() - self.winfo_reqheight()) // 5
        self.geometry(f"+{x}+{max(0, y)}")
        self.deiconify()
        self.entrada_inicio.focus_set()
        self.entrada_inicio.select_range(0, tk.END)
        self.grab_set()
        self._bucle_vista()

    # ------------------------------------------------------- widgets con tema
    def _tema(self, w, rol: str):
        """Registra un widget con su papel y le aplica los colores del tema."""
        self._widgets.append((w, rol))
        self._colorear(w, rol)
        return w

    def _colorear(self, w, rol: str) -> None:
        t = self.t
        try:
            if rol == "marco" or rol == "lienzo":
                w.configure(bg=t["fondo"])
            elif rol == "linea":
                w.configure(bg=t["borde"])
            elif rol == "lbl":
                w.configure(bg=t["fondo"], fg=t["texto"])
            elif rol == "tenue":
                w.configure(bg=t["fondo"], fg=t["texto_tenue"])
            elif rol == "aviso":
                w.configure(bg=t["fondo"], fg=t["error"])
            elif rol == "entry":
                w.configure(
                    bg=t["superficie"], fg=t["texto"], insertbackground=t["texto"],
                    highlightbackground=t["borde"], highlightcolor=t["acento"],
                    disabledbackground=t["fondo"], disabledforeground=t["texto_tenue"],
                    selectbackground=t["acento"], selectforeground=t["acento_texto"],
                )
            elif rol == "opcion":                       # check y radio
                w.configure(
                    bg=t["fondo"], fg=t["texto"], activebackground=t["fondo"],
                    activeforeground=t["texto"], selectcolor=t["superficie"],
                    disabledforeground=t["texto_tenue"],
                )
            elif rol == "boton":
                w.configure(
                    bg=t["boton"], fg=t["texto"], activebackground=t["boton_activo"],
                    activeforeground=t["texto"], disabledforeground=t["texto_tenue"],
                )
            elif rol == "principal":
                w.configure(
                    bg=t["acento"], fg=t["acento_texto"], activebackground=t["acento"],
                    activeforeground=t["acento_texto"],
                )
            elif rol == "spin":
                w.configure(
                    bg=t["superficie"], fg=t["texto"], buttonbackground=t["boton"],
                    insertbackground=t["texto"], highlightbackground=t["borde"],
                    highlightcolor=t["acento"], disabledbackground=t["fondo"],
                    disabledforeground=t["texto_tenue"],
                )
            elif rol == "desplegable":
                w.configure(
                    bg=t["boton"], fg=t["texto"], activebackground=t["boton_activo"],
                    activeforeground=t["texto"],
                )
                w["menu"].configure(
                    bg=t["superficie"], fg=t["texto"], activebackground=t["acento"],
                    activeforeground=t["acento_texto"],
                )
            elif rol == "escala":
                w.configure(
                    bg=t["acento"], troughcolor=t["borde"], activebackground=t["acento"]
                )
            elif rol == "color":
                w.configure(highlightbackground=t["borde"])
        except tk.TclError:
            pass

    def _aplicar_tema(self, nombre: str) -> None:
        """Repinta el diálogo entero con otro tema, sin cerrarlo."""
        self.nombre_tema = nombre
        self.t = TEMAS[nombre]
        self.configure(bg=self.t["fondo"])
        vivos = []
        for w, rol in self._widgets:
            try:
                if w.winfo_exists():
                    self._colorear(w, rol)
                    vivos.append((w, rol))
            except tk.TclError:
                pass
        self._widgets = vivos
        self._mostrar_pestana(self.pestana_actual)
        self._pintar_colores()
        self._refrescar_estados()
        barra_titulo_oscura(hwnd_de(self), base_tema(nombre) == "oscuro")

    def _tema_deseado(self, preferido: str) -> str:
        """Resuelve 'sistema' consultando Windows cada pocos segundos."""
        if preferido == "propio":
            usar_tema_propio(self.tema_propio)
        if preferido != "sistema":
            self._tema_sistema = None
            return preferido
        ahora = time.monotonic()
        if self._tema_sistema is None or ahora - self._t_tema_sistema >= INTERVALO_TEMA_S:
            self._tema_sistema = tema_sistema_apps()
            self._t_tema_sistema = ahora
        return self._tema_sistema

    def _lbl(self, padre, texto, tenue=False, negrita=False, **kw):
        w = tk.Label(padre, text=texto, font=FUENTE_NEGRITA if negrita else FUENTE, **kw)
        return self._tema(w, "tenue" if tenue else "lbl")

    def _titulo(self, padre, texto, fila) -> int:
        self._lbl(padre, texto, negrita=True).grid(
            row=fila, column=0, columnspan=4, sticky="w", pady=(12, 3)
        )
        return fila + 1

    def _pista(self, padre, texto, fila, columnspan=4) -> int:
        ancho = int(560 * self.winfo_fpixels("1i") / 96)        # igual a cualquier escala
        self._lbl(padre, texto, tenue=True, justify="left", wraplength=ancho).grid(
            row=fila, column=0, columnspan=columnspan, sticky="w", pady=(0, 2)
        )
        return fila + 1

    def _marco(self, padre):
        return self._tema(tk.Frame(padre), "marco")

    def _linea(self, padre, alto=1):
        return self._tema(tk.Frame(padre, height=alto), "linea")

    def _entry(self, padre, ancho, texto="", **kw):
        e = tk.Entry(
            padre, width=ancho, relief="flat", highlightthickness=1, font=FUENTE, **kw
        )
        e.insert(0, texto)
        return self._tema(e, "entry")

    def _check(self, padre, texto, var, cmd=None):
        w = tk.Checkbutton(
            padre, text=texto, variable=var, command=cmd or self._refrescar_estados,
            highlightthickness=0, font=FUENTE, anchor="w",
        )
        return self._tema(w, "opcion")

    def _radio(self, padre, texto, var, valor, cmd=None):
        w = tk.Radiobutton(
            padre, text=texto, variable=var, value=valor,
            command=cmd or self._refrescar_estados,
            highlightthickness=0, font=FUENTE, anchor="w",
        )
        return self._tema(w, "opcion")

    def _boton(self, padre, texto, cmd, ancho=None, principal=False):
        w = tk.Button(
            padre, text=texto, command=cmd, width=ancho, relief="flat", bd=0,
            padx=10, pady=3, font=FUENTE, cursor="hand2", highlightthickness=0,
        )
        return self._tema(w, "principal" if principal else "boton")

    def _spin(self, padre, valor, desde, hasta, ancho=4):
        var = tk.StringVar(value=str(valor))
        s = tk.Spinbox(
            padre, from_=desde, to=hasta, textvariable=var, width=ancho,
            relief="flat", highlightthickness=1, font=FUENTE, justify="center",
        )
        var.set(str(valor))           # Spinbox pisa la variable con from_ al crearse
        s.var = var
        return self._tema(s, "spin")

    def _desplegable(self, padre, var, opciones, cmd=None, ancho=12):
        om = tk.OptionMenu(
            padre, var, *opciones, command=(lambda _v: cmd()) if cmd else None
        )
        om.configure(
            relief="flat", highlightthickness=0, bd=0, width=ancho, font=FUENTE,
            anchor="w", cursor="hand2",
        )
        om["menu"].configure(bd=0, font=FUENTE)
        return self._tema(om, "desplegable")

    def _escala(self, padre, desde, hasta, var, cmd, largo=260):
        w = tk.Scale(
            padre, from_=desde, to=hasta, orient="horizontal", showvalue=False,
            variable=var, command=cmd, length=largo, sliderlength=22, width=10,
            highlightthickness=0, bd=0, sliderrelief="flat",
        )
        return self._tema(w, "escala")

    def _boton_color(self, padre, obtener, fijar):
        b = tk.Button(
            padre, width=9, relief="flat", bd=0, cursor="hand2", font=("Segoe UI", 8),
            highlightthickness=1,
        )

        def elegir() -> None:
            _, codigo = colorchooser.askcolor(color=obtener(), parent=self, title=tx("comun.color"))
            if codigo:
                fijar(codigo.lower())
                self._pintar_colores()

        b.configure(command=elegir)
        return self._tema(b, "color")

    # -------------------------------------------------------------- pestañas
    def _construir_pestanas(self) -> None:
        cabecera = self._marco(self)
        cabecera.grid(row=0, column=0, sticky="we")
        self._linea(self).grid(row=1, column=0, sticky="we")
        contenedor = self._marco(self)
        contenedor.grid(row=2, column=0, sticky="nsew", pady=(8, 0))
        self.paginas: dict[str, tk.Frame] = {}
        self.pestanas: dict[str, tuple] = {}
        for i, nombre in enumerate(self.PESTANAS):
            marco = self._marco(cabecera)
            marco.grid(row=0, column=i, padx=(0, 4))
            etiqueta = tk.Label(
                marco, text=tx(f"pestana.{nombre}"), font=FUENTE, padx=8, pady=4, cursor="hand2",
            )
            etiqueta.pack()
            linea = tk.Frame(marco, height=2)
            linea.pack(fill="x")
            for w in (marco, etiqueta):
                w.bind("<Button-1>", lambda _e, n=nombre: self._mostrar_pestana(n))
            self.pestanas[nombre] = (etiqueta, linea)
            pagina = self._marco(contenedor)
            pagina.grid(row=0, column=0, sticky="nsew")
            self.paginas[nombre] = pagina

    def _mostrar_pestana(self, nombre: str) -> None:
        self.pestana_actual = nombre
        for n, (etiqueta, linea) in self.pestanas.items():
            activa = n == nombre
            etiqueta.configure(bg=self.t["fondo"], fg=self.t["texto"] if activa else self.t["texto_tenue"])
            linea.configure(bg=self.t["acento"] if activa else self.t["fondo"])
        self.paginas[nombre].tkraise()

    # --------------------------------------------------------------- General
    def _pagina_general(self, p, inicio: str) -> None:
        c = self.cfg
        p.columnconfigure(1, weight=1)
        self._lbl(p, tx("general.inicio")).grid(row=0, column=0, sticky="w")
        self.entrada_inicio = self._entry(p, 10, inicio, justify="center")
        self.entrada_inicio.grid(row=0, column=1, sticky="e", pady=3)
        self._lbl(p, tx("general.duracion")).grid(row=1, column=0, sticky="w")
        self.entrada_duracion = self._entry(
            p, 10, formatear_hhmm(c["duracion_min"]), justify="center"
        )
        self.entrada_duracion.grid(row=1, column=1, sticky="e", pady=3)

        fila = self._titulo(p, tx("general.avance"), 2)
        self.v_progreso = tk.StringVar(value=c["progreso"])
        self._radio(p, tx("general.avance_real"), self.v_progreso, "real").grid(
            row=fila, column=0, columnspan=2, sticky="w"
        )
        fila += 1
        self._radio(
            p, tx("general.avance_curva"), self.v_progreso, "curva"
        ).grid(row=fila, column=0, columnspan=2, sticky="w")
        fila += 1
        self.label_curva = self._lbl(p, "")
        self.label_curva.grid(row=fila, column=0, columnspan=2, sticky="w", pady=(4, 0))
        fila += 1
        curva = c["curva"] or curva_recomendada(c["duracion_min"])
        self.v_curva = tk.IntVar(value=ORDEN_CURVAS.index(curva))
        self.deslizador = self._escala(
            p, 0, len(ORDEN_CURVAS) - 1, self.v_curva, self._actualizar_etiqueta_curva
        )
        self.deslizador.grid(row=fila, column=0, columnspan=2, sticky="we")
        fila += 1
        marcas = self._marco(p)
        marcas.grid(row=fila, column=0, columnspan=2, sticky="we")
        for i, nombre in enumerate(ORDEN_CURVAS):
            marcas.columnconfigure(i, weight=1)
            anclaje = "w" if i == 0 else ("e" if i == len(ORDEN_CURVAS) - 1 else "")
            self._tema(tk.Label(marcas, text=tx(f"curva.{nombre}"), font=("Segoe UI", 7)), "tenue").grid(
                row=0, column=i, sticky=anclaje
            )
        fila += 1

        fila = self._titulo(p, tx("general.completar"), fila)
        self.v_completar = tk.StringVar(value=c["al_completar"])
        self._radio(p, tx("general.completar_cerrar"), self.v_completar, "cerrar").grid(
            row=fila, column=0, columnspan=2, sticky="w"
        )
        fila += 1
        self._radio(
            p, tx("general.completar_extra"), self.v_completar, "extra"
        ).grid(row=fila, column=0, columnspan=2, sticky="w")
        fila += 1
        self.label_extra = self._lbl(p, tx("general.color_extra"))
        self.label_extra.grid(row=fila, column=0, sticky="w", padx=(22, 0))
        self.boton_extra = self._boton_color(
            p, lambda: self.color_extra, lambda c_: setattr(self, "color_extra", c_)
        )
        self.boton_extra.grid(row=fila, column=1, sticky="e", pady=2)
        fila += 1

        fila = self._titulo(p, tx("general.inactividad"), fila)
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=2, sticky="w")
        self.v_inactividad = tk.BooleanVar(value=c["inactividad"])
        self._check(marco, tx("general.descanso_auto"), self.v_inactividad).pack(side="left")
        self.spin_inactividad = self._spin(marco, c["inactividad_min"], 1, 240)
        self.spin_inactividad.pack(side="left", padx=4)
        self._lbl(marco, tx("general.descanso_auto_fin")).pack(side="left")
        fila += 1
        fila = self._pista(
            p, tx("general.descanso_auto_pista"),
            fila, columnspan=2,
        )

        fila = self._titulo(p, tx("general.arranque"), fila)
        self.v_con_windows = tk.BooleanVar(value=self.con_windows)
        self._check(p, tx("general.con_windows"), self.v_con_windows).grid(
            row=fila, column=0, columnspan=2, sticky="w"
        )
        fila += 1
        self.v_empezar_sola = tk.BooleanVar(value=c["empezar_sola"])
        self.check_empezar_sola = self._check(
            p, tx("general.empezar_sola"), self.v_empezar_sola
        )
        self.check_empezar_sola.grid(row=fila, column=0, columnspan=2, sticky="w", padx=(22, 0))
        fila += 1
        self._pista(p, tx("general.arranque_pista"), fila, columnspan=2)

    def _actualizar_etiqueta_curva(self, *_a) -> None:
        nombre = ORDEN_CURVAS[self.v_curva.get()]
        self.label_curva.configure(text=tx("general.intensidad", nombre=tx(f"curva.{nombre}")))

    # ----------------------------------------------------------------- Barra
    def _pagina_barra(self, p) -> None:
        c = self.cfg
        fila = self._titulo(p, tx("barra.visibilidad"), 0)
        self.v_visibilidad = tk.StringVar(value=c["visibilidad"])
        self._radio(p, tx("barra.vis_siempre"), self.v_visibilidad, "siempre").grid(
            row=fila, column=0, columnspan=4, sticky="w"
        )
        fila += 1
        self._radio(p, tx("barra.vis_auto"),
                    self.v_visibilidad, "auto").grid(row=fila, column=0, columnspan=4, sticky="w")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self._radio(marco, tx("barra.vis_asomar"), self.v_visibilidad,
                    "asomar").pack(side="left")
        self.spin_asomar_cada = self._spin(marco, c["asomar_cada_min"], 1, 240)
        self.spin_asomar_cada.pack(side="left", padx=4)
        self._lbl(marco, tx("barra.vis_asomar_durante")).pack(side="left")
        self.spin_asomar_seg = self._spin(marco, c["asomar_seg"], 1, 120)
        self.spin_asomar_seg.pack(side="left", padx=4)
        self._lbl(marco, tx("comun.s")).pack(side="left")
        fila += 1
        self.radio_vis_salto = self._radio(
            p, tx("barra.vis_salto"), self.v_visibilidad, "salto"
        )
        self.radio_vis_salto.grid(row=fila, column=0, columnspan=4, sticky="w")
        fila += 1
        fila = self._pista(
            p, tx("barra.vis_salto_pista"),
            fila,
        )

        fila = self._titulo(p, tx("barra.tamano"), fila)
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self._lbl(marco, tx("barra.altura")).pack(side="left")
        self.spin_altura = self._spin(marco, c["altura"], ALTURA_MIN, ALTURA_MAX, 3)
        self.spin_altura.pack(side="left", padx=4)
        self._lbl(marco, tx("comun.px")).pack(side="left", padx=(0, 18))
        self.v_marcas = tk.BooleanVar(value=c["marcas_hora"])
        self._check(marco, tx("barra.marcas"), self.v_marcas).pack(side="left")
        fila += 1

        self.v_estilo: dict[str, tk.StringVar] = {}
        self.v_paleta: dict[str, tk.StringVar] = {}
        self.botones_color: dict[tuple[str, int], tk.Button] = {}
        self.botones_mas: dict[str, tuple] = {}
        etiquetas_estilo = [tx(f"estilo.{e}") for e in ESTILOS_COLOR]
        for modo in ("trabajo", "descanso"):
            fila = self._titulo(p, tx(f"barra.color_{modo}"), fila)
            marco = self._marco(p)
            marco.grid(row=fila, column=0, columnspan=4, sticky="w")
            self._lbl(marco, tx("barra.estilo")).pack(side="left")
            var = tk.StringVar(value=tx(f"estilo.{self.estilos[modo]['tipo']}"))
            self.v_estilo[modo] = var
            self._desplegable(
                marco, var, etiquetas_estilo, lambda m=modo: self._cambiar_estilo(m), 12
            ).pack(side="left", padx=(4, 14))
            self._lbl(marco, tx("barra.paleta")).pack(side="left")
            var_p = tk.StringVar(value=tx("barra.elegir_paleta"))
            self.v_paleta[modo] = var_p
            self._desplegable(
                marco, var_p, [tx(f"paleta.{p_}") for p_ in PALETAS], lambda m=modo: self._aplicar_paleta(m), 10
            ).pack(side="left", padx=4)
            fila += 1
            marco = self._marco(p)
            marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(4, 0))
            for n in range(COLORES_MAX):
                boton = self._boton_color(
                    marco,
                    lambda m=modo, n=n: self._colores(m)[n],
                    lambda v, m=modo, n=n: self._fijar_color(m, n, v),
                )
                boton.grid(row=0, column=n, padx=(0, 6))
                self.botones_color[(modo, n)] = boton
            menos = self._boton(marco, tx("barra.quitar_color"), lambda m=modo: self._cambiar_numero(m, -1))
            menos.grid(row=0, column=COLORES_MAX, padx=(4, 4))
            mas = self._boton(marco, tx("barra.anadir_color"), lambda m=modo: self._cambiar_numero(m, 1))
            mas.grid(row=0, column=COLORES_MAX + 1)
            self.botones_mas[modo] = (menos, mas)
            fila += 1

        fila = self._titulo(p, tx("barra.origen"), fila)
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.v_origen = tk.StringVar(value=c["origen_color"])
        self.radios_origen = {}
        for valor in ORIGENES_COLOR:
            r = self._radio(marco, tx(f"origen.{valor}"), self.v_origen, valor, self._cambiar_origen)
            r.pack(side="left", padx=(0, 12))
            self.radios_origen[valor] = r
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self._boton(marco, tx("barra.dado"), self._tirar_dado).pack(side="left")
        self.boton_guardar = self._boton(marco, tx("barra.guardar_favorito"), self._guardar_favorito)
        self.boton_guardar.pack(side="left", padx=6)
        self.boton_quitar = self._boton(marco, tx("barra.quitar_favorito"), self._quitar_favorito)
        self.boton_quitar.pack(side="left", padx=(0, 6))
        self._boton(marco, tx("barra.restaurar"), self._restaurar_colores).pack(side="left", padx=(0, 10))
        self.label_favoritos = self._lbl(marco, "", tenue=True)
        self.label_favoritos.pack(side="left")
        fila += 1
        fila = self._pista(p, tx("barra.origen_pista"), fila)

        fila = self._titulo(p, tx("barra.vista_previa"), fila)
        borde = self._linea(p)
        borde.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.lienzo_previa = self._tema(
            tk.Canvas(borde, width=360, height=12, highlightthickness=0, bd=0), "lienzo"
        )
        self.lienzo_previa.pack(padx=1, pady=1)
        self._item_previa = self.lienzo_previa.create_image(0, 0, anchor="nw")

    # ------------------------------------------------------------- Monitores
    def _nombre_monitor(self, f: dict) -> str:
        monitor = buscar(self.monitores, f)
        datos = dict(n=f["nombre"].rpartition("DISPLAY")[2], ancho=f["ancho"], alto=f["alto"])
        if monitor is None:
            return tx("monitores.nombre_ausente", **datos)
        if monitor.principal:
            return tx("monitores.nombre_principal", **datos)
        return tx("monitores.nombre", **datos)

    def _pagina_monitores(self, p) -> None:
        c = self.cfg
        conectados = [ficha(m) for m in self.monitores]
        fila = self._titulo(p, tx("monitores.donde"), 0)
        self.v_monitor_modo = tk.StringVar(value=c["monitor_modo"])

        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self._radio(marco, tx("monitores.fijo"), self.v_monitor_modo, "fijo").pack(side="left")
        fichas = conectados + [f for f in [c["monitor_fijo"]] if f and f not in conectados]
        self.fichas_fijo = {tx("monitores.principal"): None,
                            **{self._nombre_monitor(f): f for f in fichas}}
        actual = next(n for n, f in self.fichas_fijo.items() if f == c["monitor_fijo"])
        self.v_monitor_fijo = tk.StringVar(value=actual)
        self._desplegable(
            marco, self.v_monitor_fijo, list(self.fichas_fijo),
            lambda: self.v_monitor_modo.set("fijo"), 34,
        ).pack(side="left", padx=4)
        fila += 1

        self._radio(p, tx("monitores.raton"), self.v_monitor_modo, "raton").grid(
            row=fila, column=0, columnspan=4, sticky="w", pady=(6, 0)
        )
        fila = self._pista(p, tx("monitores.raton_pista"), fila + 1)

        self._radio(p, tx("monitores.cadena"), self.v_monitor_modo, "cadena").grid(
            row=fila, column=0, columnspan=4, sticky="w", pady=(6, 0)
        )
        fila = self._pista(p, tx("monitores.cadena_pista"), fila + 1)
        # Los de la cadena, en su orden, y detrás los que no están en ella.
        cadena = c["monitores_cadena"] or conectados
        self.cadena = [[f, tk.BooleanVar(value=f in cadena)]
                       for f in [*cadena, *(f for f in conectados if f not in cadena)]]
        self.marco_cadena = self._marco(p)
        self.marco_cadena.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(22, 0))
        self._pintar_cadena()
        self._pista(p, tx("monitores.pista"), fila + 1)

    def _pintar_cadena(self) -> None:
        for w in self.marco_cadena.winfo_children():
            w.destroy()
        for i, (f, var) in enumerate(self.cadena):
            self._check(self.marco_cadena, self._nombre_monitor(f), var).grid(row=i, column=0, sticky="w")
            for col, texto, cuanto in (
                (1, tx("monitores.subir"), -1), (2, tx("monitores.bajar"), 1),
            ):
                self._boton(self.marco_cadena, texto, lambda i=i, c=cuanto: self._mover_monitor(i, c)).grid(
                    row=i, column=col, padx=(6, 0), pady=1
                )

    def _mover_monitor(self, i: int, cuanto: int) -> None:
        j = i + cuanto
        if 0 <= j < len(self.cadena):
            self.cadena[i], self.cadena[j] = self.cadena[j], self.cadena[i]
            self._pintar_cadena()

    def _cambiar_estilo(self, modo: str) -> None:
        inverso = {tx(f"estilo.{e}"): e for e in ESTILOS_COLOR}
        self.estilos[modo]["tipo"] = inverso.get(self.v_estilo[modo].get(), "plano")
        self._pintar_colores()

    def _aplicar_paleta(self, modo: str) -> None:
        ids = {tx(f"paleta.{p}"): p for p in PALETAS}
        elegida = ids.get(self.v_paleta[modo].get())
        if elegida:
            self._poner_colores({modo: PALETAS[elegida]})
        self.v_paleta[modo].set(tx("barra.elegir_paleta"))
        self._pintar_colores()

    # Los colores que se ven: los de hoy al azar, o los configurados
    def _colores(self, modo: str) -> list[str]:
        return (self.azar or {}).get(modo) or self.estilos[modo]["colores"]

    def _pasar_a_fijo(self) -> None:
        """Tocar un color a mano convierte los del azar en los configurados."""
        for modo in ("trabajo", "descanso"):
            estilo = estilo_del_dia(self.estilos[modo], self.azar, modo)
            self.estilos[modo] = copy.deepcopy(estilo)
            self.v_estilo[modo].set(tx(f"estilo.{estilo['tipo']}"))
        self.azar = None
        self.v_origen.set("fijo")

    def _fijar_color(self, modo: str, n: int, color: str) -> None:
        self._pasar_a_fijo()
        self.estilos[modo]["colores"][n] = color

    def _cambiar_numero(self, modo: str, cuanto: int) -> None:
        self._pasar_a_fijo()
        colores = self.estilos[modo]["colores"]
        if cuanto > 0 and len(colores) < COLORES_MAX:
            colores.append(colores[0])
        elif cuanto < 0 and len(colores) > COLORES_MIN:
            colores.pop()
        self._pintar_colores()

    def _poner_colores(self, nuevos: dict) -> None:
        self._pasar_a_fijo()
        for modo, colores in nuevos.items():
            self.estilos[modo]["colores"] = list(colores)
            if self.estilos[modo]["tipo"] == "plano":
                self.estilos[modo]["tipo"] = "degradado"
                self.v_estilo[modo].set(tx("estilo.degradado"))
        self._pintar_colores()

    def _cambiar_origen(self) -> None:
        self.azar = None
        if self.v_origen.get() != "fijo":
            self._tirar_dado()
        self._pintar_colores()

    def _tirar_dado(self) -> None:
        if self.al_tirar_dado:
            self.azar = self.al_tirar_dado(self._recoger(estricto=False)[1])
        self._pintar_colores()

    def _guardar_favorito(self) -> None:
        if self.azar and self.azar["receta"] not in self.favoritos:
            self.favoritos = [*self.favoritos, dict(self.azar["receta"])][-FAVORITOS_MAX:]
        self._pintar_colores()

    def _quitar_favorito(self) -> None:
        self.favoritos = self.favoritos[:-1]
        if not self.favoritos and self.v_origen.get() == "favoritos":
            self.v_origen.set("aleatorio")
        self._pintar_colores()

    def _restaurar_colores(self) -> None:
        base = config_por_defecto()
        self.azar = None
        self.v_origen.set("fijo")
        for modo in ("trabajo", "descanso"):
            self.estilos[modo] = base[f"estilo_{modo}"]
            self.v_estilo[modo].set(tx(f"estilo.{self.estilos[modo]['tipo']}"))
        self.color_extra = base["color_extra"]
        self._pintar_colores()

    def _pintar_colores(self) -> None:
        for modo, var in self.v_estilo.items():
            tipo = estilo_del_dia(self.estilos[modo], self.azar, modo)["tipo"]
            var.set(tx(f"estilo.{tipo}"))
        for (modo, n), boton in self.botones_color.items():
            colores = self._colores(modo)
            plano = self.estilos[modo]["tipo"] == "plano" and not self.azar
            if n >= (1 if plano else len(colores)):
                boton.grid_remove()
                continue
            boton.grid()
            boton.configure(bg=colores[n], activebackground=colores[n],
                            fg=color_contraste(colores[n]), text=colores[n])
        for modo, (menos, mas) in self.botones_mas.items():
            n = len(self._colores(modo))
            plano = self.estilos[modo]["tipo"] == "plano" and not self.azar
            menos.configure(state="normal" if not plano and n > COLORES_MIN else "disabled")
            mas.configure(state="normal" if not plano and n < COLORES_MAX else "disabled")
        guardado = bool(self.azar) and self.azar["receta"] in self.favoritos
        self.boton_guardar.configure(state="normal" if self.azar and not guardado else "disabled")
        self.boton_quitar.configure(state="normal" if self.favoritos else "disabled")
        self.radios_origen["favoritos"].configure(state="normal" if self.favoritos else "disabled")
        self.label_favoritos.configure(text=tx("barra.favoritos", n=len(self.favoritos)))
        self.boton_burbuja.configure(
            bg=self.burbuja_fondo, activebackground=self.burbuja_fondo,
            fg=color_contraste(self.burbuja_fondo), text=self.burbuja_fondo,
        )
        self.boton_extra.configure(
            bg=self.color_extra, activebackground=self.color_extra,
            fg=color_contraste(self.color_extra), text=self.color_extra,
        )

    # ---------------------------------------------------------------- Avisos
    def _pagina_avisos(self, p) -> None:
        c = self.cfg
        self.v_avisos = tk.BooleanVar(value=c["avisos"])
        self._check(p, tx("avisos.mostrar_hitos"),
                    self.v_avisos).grid(row=0, column=0, columnspan=4, sticky="w", pady=(4, 0))
        fila = self._pista(
            p, tx("avisos.valor_pista"), 1,
        )

        marco = self._linea(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="we", pady=(4, 0))
        self.marco_hitos = marco
        self.lienzo_hitos = self._tema(
            tk.Canvas(marco, highlightthickness=0, bd=0, height=170, width=520), "lienzo"
        )
        barra = tk.Scrollbar(marco, orient="vertical", command=self.lienzo_hitos.yview)
        self.lienzo_hitos.configure(yscrollcommand=barra.set)
        self.interior = self._marco(self.lienzo_hitos)
        self.lienzo_hitos.create_window((0, 0), window=self.interior, anchor="nw")
        self.interior.bind(
            "<Configure>",
            lambda _e: self.lienzo_hitos.configure(scrollregion=self.lienzo_hitos.bbox("all")),
        )
        self.lienzo_hitos.pack(side="left", fill="both", expand=True, padx=1, pady=1)
        barra.pack(side="right", fill="y")
        for i, texto in enumerate((tx("avisos.col_tipo"), tx("avisos.col_valor"), tx("avisos.col_mensaje"))):
            self._lbl(self.interior, texto, tenue=True).grid(
                row=0, column=i, sticky="w", padx=4, pady=(4, 2)
            )
        for h in c["hitos"]:
            self._anadir_fila_hito(h)
        fila += 1

        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(6, 0))
        self._boton(marco, tx("avisos.anadir"), lambda: self._anadir_fila_hito()).pack(side="left")
        self._boton(marco, tx("avisos.por_defecto"), self._hitos_por_defecto).pack(side="left", padx=6)
        self._boton(marco, tx("avisos.probar"), self._probar_aviso).pack(side="left")
        fila += 1
        fila = self._pista(
            p, tx("avisos.frases_pista"), fila,
        )

        fila = self._titulo(p, tx("avisos.donde"), fila)
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.v_aviso_posicion = tk.StringVar(value=c["aviso_posicion"])
        self._lbl(marco, tx("avisos.mostrar")).pack(side="left", padx=(0, 6))
        self._radio(marco, tx("avisos.en_cursor"), self.v_aviso_posicion, "cursor").pack(side="left", padx=(0, 10))
        self._radio(marco, tx("avisos.en_barra"), self.v_aviso_posicion, "barra").pack(side="left")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.v_aviso_auto = tk.BooleanVar(value=c["aviso_segundos"] == 0)
        self._lbl(marco, tx("avisos.duracion")).pack(side="left", padx=(0, 6))
        self._radio(marco, tx("avisos.duracion_auto"), self.v_aviso_auto, True).pack(side="left", padx=(0, 10))
        self._radio(marco, tx("avisos.duracion_fija"), self.v_aviso_auto, False).pack(side="left")
        self.spin_aviso_seg = self._spin(marco, c["aviso_segundos"] or 6, 2, 60)
        self.spin_aviso_seg.pack(side="left", padx=4)
        self._lbl(marco, tx("comun.s")).pack(side="left")
        fila += 1
        fila = self._pista(
            p, tx("avisos.cerrar_pista"),
            fila,
        )

        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self._lbl(marco, tx("avisos.color")).pack(side="left", padx=(0, 8))
        self.v_burbuja = tk.StringVar(value=c["burbuja_color"])
        for valor in COLORES_BURBUJA:
            self._radio(marco, tx(f"burbuja.{valor}"), self.v_burbuja, valor).pack(side="left", padx=(0, 8))
        self.boton_burbuja = self._boton_color(marco, lambda: self.burbuja_fondo, self._fijar_burbuja)
        self.boton_burbuja.pack(side="left")
        fila += 1

        fila = self._titulo(p, tx("avisos.comportamiento"), fila)
        self.v_no_molestar = tk.BooleanVar(value=c["no_molestar"])
        self._check(
            p, tx("avisos.no_molestar"),
            self.v_no_molestar,
        ).grid(row=fila, column=0, columnspan=4, sticky="w")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.v_descanso_largo = tk.BooleanVar(value=c["descanso_largo"])
        self._check(marco, tx("avisos.descanso_largo"), self.v_descanso_largo).pack(side="left")
        self.spin_descanso_largo = self._spin(marco, c["descanso_largo_min"], 1, 480)
        self.spin_descanso_largo.pack(side="left", padx=4)
        self._lbl(marco, tx("comun.min")).pack(side="left")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(2, 0))
        self._lbl(marco, tx("avisos.col_mensaje")).pack(side="left", padx=(22, 6))
        self.entrada_descanso_largo = self._entry(marco, 52, c["descanso_largo_msg"])
        self.entrada_descanso_largo.pack(side="left")
        fila += 1
        self._pista(p, tx("avisos.descanso_largo_pista"), fila)

    def _anadir_fila_hito(self, hito: dict | None = None) -> None:
        hito = hito or {"tipo": "porcentaje", "valor": "", "mensaje": ""}
        v_tipo = tk.StringVar(value=tx(f"hito.{hito['tipo']}"))
        desplegable = self._desplegable(self.interior, v_tipo, [tx(f"hito.{h}") for h in TIPOS_HITO], ancho=9)
        valor = self._entry(self.interior, 6, hito["valor"], justify="center")
        mensaje = self._entry(self.interior, 46, hito["mensaje"])
        fila: dict = {"tipo": v_tipo, "valor": valor, "mensaje": mensaje}
        quitar = self._boton(self.interior, "✕", lambda: self._quitar_fila_hito(fila))
        quitar.configure(padx=6)
        fila["widgets"] = (desplegable, valor, mensaje, quitar)
        self.filas_hitos.append(fila)
        self._recolocar_hitos()
        if hito["valor"] == "":
            self.after(30, lambda: self.lienzo_hitos.yview_moveto(1.0))
            valor.focus_set()

    def _quitar_fila_hito(self, fila: dict) -> None:
        for w in fila["widgets"]:
            w.destroy()
        self.filas_hitos.remove(fila)
        self._recolocar_hitos()

    def _recolocar_hitos(self) -> None:
        for i, fila in enumerate(self.filas_hitos, start=1):
            for col, w in enumerate(fila["widgets"]):
                w.grid(row=i, column=col, sticky="w", padx=4, pady=2)
        # La tabla siempre tan ancha como sus columnas (las fuentes varían).
        self.interior.update_idletasks()
        self.lienzo_hitos.configure(width=self.interior.winfo_reqwidth())

    def _hitos_por_defecto(self) -> None:
        for fila in list(self.filas_hitos):
            self._quitar_fila_hito(fila)
        for h in HITOS_DEF:
            self._anadir_fila_hito(dict(h))
        self.lienzo_hitos.yview_moveto(0.0)

    def _rueda(self, evento) -> None:
        """La rueda solo desplaza la tabla de hitos cuando el ratón está encima."""
        try:
            debajo = self.winfo_containing(evento.x_root, evento.y_root)
        except (tk.TclError, KeyError):
            return
        raiz = str(self.marco_hitos)
        ruta = str(debajo) if debajo is not None else ""
        if ruta == raiz or ruta.startswith(raiz + "."):
            self.lienzo_hitos.yview_scroll(int(-evento.delta / 120), "units")

    def _probar_aviso(self) -> None:
        if self.al_probar_aviso:
            _, cfg = self._recoger(estricto=False)
            self.al_probar_aviso(cfg)

    # ----------------------------------------------------------- Celebración
    def _pagina_celebracion(self, p) -> None:
        c = self.cfg
        fila = self._titulo(p, tx("celebracion.estilo"), 0)
        self.v_celebracion = tk.StringVar(value=c["celebracion"])
        self._radio(p, tx("celebracion.emojis"), self.v_celebracion,
                    "emojis").grid(row=fila, column=0, columnspan=3, sticky="w")
        fila += 1
        self._radio(p, tx("celebracion.emojis_propios"), self.v_celebracion, "emojis_propios").grid(
            row=fila, column=0, sticky="w"
        )
        self.entrada_emojis = self._entry(p, 34, c["emojis_propios"])
        self.entrada_emojis.grid(row=fila, column=1, sticky="w", padx=6, pady=2)
        fila += 1
        self._radio(p, tx("celebracion.imagen"), self.v_celebracion, "imagen").grid(
            row=fila, column=0, sticky="w"
        )
        self.entrada_imagen = self._entry(p, 34, c["imagen_ruta"])
        self.entrada_imagen.grid(row=fila, column=1, sticky="w", padx=6, pady=2)
        self._boton(p, tx("celebracion.examinar"), self._elegir_imagen).grid(row=fila, column=2, sticky="w")
        fila += 1
        self._radio(p, tx("celebracion.texto"), self.v_celebracion, "texto").grid(row=fila, column=0, sticky="w")
        self.entrada_texto = self._entry(p, 34, c["texto_celebracion"])
        self.entrada_texto.grid(row=fila, column=1, sticky="w", padx=6, pady=2)
        fila += 1
        self._radio(p, tx("celebracion.minimalista"),
                    self.v_celebracion, "minimalista").grid(row=fila, column=0, columnspan=3, sticky="w")
        fila += 1
        self._radio(p, tx("celebracion.ninguna"), self.v_celebracion, "ninguna").grid(
            row=fila, column=0, columnspan=3, sticky="w"
        )
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=3, sticky="w", pady=(10, 0))
        self._lbl(marco, tx("celebracion.duracion")).pack(side="left")
        self.spin_segundos = self._spin(marco, c["segundos_celebracion"], 2, 60)
        self.spin_segundos.pack(side="left", padx=4)
        self._lbl(marco, tx("comun.s")).pack(side="left", padx=(0, 18))
        self._boton(marco, tx("celebracion.probar"), self._probar_celebracion).pack(side="left")
        fila += 1
        self._pista(
            p, tx("celebracion.pista"),
            fila, columnspan=3,
        )

    def _elegir_imagen(self) -> None:
        ruta = filedialog.askopenfilename(
            parent=self, title=tx("celebracion.elegir_imagen"),
            filetypes=[(tx("celebracion.tipo_imagenes"), "*.png *.gif *.jpg *.jpeg *.webp *.bmp"), (tx("celebracion.tipo_todos"), "*.*")],
        )
        if ruta:
            self.entrada_imagen.delete(0, tk.END)
            self.entrada_imagen.insert(0, os.path.normpath(ruta))
            self.v_celebracion.set("imagen")

    def _probar_celebracion(self) -> None:
        if self.al_probar_celebracion:
            _, cfg = self._recoger(estricto=False)
            self.al_probar_celebracion(cfg)

    # ------------------------------------------------------------ Apariencia
    def _pagina_apariencia(self, p) -> None:
        c = self.cfg
        fila = self._titulo(p, tx("apariencia.tema_app"), 0)
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w")
        self.v_tema_app = tk.StringVar(value=c["tema_app"])
        self.v_tema_nombre = tk.StringVar(value=tx(f"tema_app.{c['tema_app']}"))
        self._desplegable(
            marco, self.v_tema_nombre, [tx(f"tema_app.{v}") for v in TEMAS_APP], self._elegir_tema, 16
        ).pack(side="left", padx=(0, 10))
        self._boton(marco, tx("apariencia.usar_paleta"), self._usar_paleta_tema).pack(side="left")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(6, 2))
        self._lbl(marco, tx("apariencia.crear_tema")).pack(side="left", padx=(0, 8))
        for texto, accion in (
            (tx("apariencia.desde_color"), self._tema_desde_color),
            (tx("apariencia.desde_windows"), self._tema_desde_windows),
            (tx("apariencia.sorprendeme"), lambda: self._crear_tema(semillas_al_azar())),
        ):
            self._boton(marco, texto, accion).pack(side="left", padx=(0, 6))
        fila += 1
        fila = self._pista(p, tx("apariencia.tema_app_pista"), fila)

        fila = self._titulo(p, tx("apariencia.tema_barra"), fila)
        self.v_tema_barra = tk.StringVar(value=c["tema_barra"])
        for valor in TEMAS_BARRA:
            self._radio(p, tx(f"tema_barra.{valor}"), self.v_tema_barra, valor).grid(
                row=fila, column=0, columnspan=4, sticky="w"
            )
            fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", pady=(4, 0))
        self._lbl(marco, tx("apariencia.atenuacion")).pack(side="left")
        self.v_atenuacion = tk.IntVar(value=c["atenuacion"])
        self._escala(marco, 0, 40, self.v_atenuacion, self._actualizar_etiqueta_atenuacion,
                     largo=180).pack(side="left", padx=8)
        self.label_atenuacion = self._lbl(marco, "")
        self.label_atenuacion.pack(side="left")
        fila += 1

        fila = self._titulo(p, tx("apariencia.brillo"), fila)
        self.v_brillo = tk.BooleanVar(value=c["brillo"])
        self._check(p, tx("apariencia.brillo_activo"), self.v_brillo).grid(
            row=fila, column=0, columnspan=4, sticky="w"
        )
        fila += 1
        self.v_brillo_modo = tk.StringVar(value=c["brillo_modo"])
        self.radios_brillo = []
        r = self._radio(p, tx("apariencia.brillo_continuo"), self.v_brillo_modo, "continuo")
        r.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(22, 0))
        self.radios_brillo.append(r)
        fila += 1
        self.spins_brillo = {}
        for modo, desde, hasta, cmin, cmax in (
            ("pixeles", 1, 2000, "brillo_px_min", "brillo_px_max"),
            ("minutos", 1, 240, "brillo_min_min", "brillo_min_max"),
        ):
            marco = self._marco(p)
            marco.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(22, 0))
            r = self._radio(marco, tx("apariencia.cada"), self.v_brillo_modo, modo)
            r.pack(side="left")
            self.radios_brillo.append(r)
            s1 = self._spin(marco, c[cmin], desde, hasta, 5)
            s1.pack(side="left", padx=4)
            self._lbl(marco, tx("apariencia.a")).pack(side="left")
            s2 = self._spin(marco, c[cmax], desde, hasta, 5)
            s2.pack(side="left", padx=4)
            self._lbl(marco, tx(f"unidad.{modo}")).pack(side="left")
            self.spins_brillo[modo] = (s1, s2)
            fila += 1
        self.v_saltos = tk.BooleanVar(value=c["saltos"])
        self.check_saltos = self._check(
            p, tx("apariencia.saltos"),
            self.v_saltos,
        )
        self.check_saltos.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(22, 0), pady=(4, 0))
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(44, 0))
        self.label_preaviso = self._lbl(marco, tx("apariencia.preaviso"))
        self.label_preaviso.pack(side="left")
        self.spin_preaviso = self._spin(marco, c["preaviso_s"], 0, 5, 3)
        self.spin_preaviso.pack(side="left", padx=4)
        self.label_preaviso2 = self._lbl(marco, tx("apariencia.preaviso_fin"))
        self.label_preaviso2.pack(side="left")
        fila += 1
        marco = self._marco(p)
        marco.grid(row=fila, column=0, columnspan=4, sticky="w", padx=(44, 0))
        self.label_recta = self._lbl(marco, tx("apariencia.recta"))
        self.label_recta.pack(side="left")
        self.spin_recta = self._spin(marco, c["recta_final_min"], 0, 120, 4)
        self.spin_recta.pack(side="left", padx=4)
        self.label_recta2 = self._lbl(marco, tx("apariencia.recta_fin"))
        self.label_recta2.pack(side="left")
        fila += 1
        self._pista(p, tx("apariencia.brillo_pista"), fila)

    def _fijar_burbuja(self, color: str) -> None:
        self.burbuja_fondo = color
        self.v_burbuja.set("propio")

    def _elegir_tema(self) -> None:
        ids = {tx(f"tema_app.{v}"): v for v in TEMAS_APP}
        self.v_tema_app.set(ids[self.v_tema_nombre.get()])

    def _crear_tema(self, semillas: dict) -> None:
        self.tema_propio = {"tinte": semillas["acento"], **semillas}
        usar_tema_propio(self.tema_propio)
        self.v_tema_app.set("propio")
        self.v_tema_nombre.set(tx("tema_app.propio"))
        self._aplicar_tema("propio")

    def _tema_desde_color(self) -> None:
        _, codigo = colorchooser.askcolor(
            color=self.tema_propio["acento"], parent=self, title=tx("comun.color")
        )
        if codigo:
            self._crear_tema(semillas_de(codigo.lower(), base_tema(self.nombre_tema)))

    def _tema_desde_windows(self) -> None:
        acento = color_acento()
        if acento:
            self._crear_tema(semillas_de(acento, tema_sistema_apps()))

    def _usar_paleta_tema(self) -> None:
        self._poner_colores(paleta_tema(self.nombre_tema))

    def _actualizar_etiqueta_atenuacion(self, *_a) -> None:
        self.label_atenuacion.configure(text=tx("comun.porcentaje", valor=self.v_atenuacion.get()))

    # ------------------------------------------------------------------- pie
    def _construir_pie(self) -> None:
        self._linea(self).grid(row=3, column=0, sticky="we", pady=(12, 8))
        pie = self._marco(self)
        pie.grid(row=4, column=0, sticky="we")
        pie.columnconfigure(1, weight=1)
        self.v_recordar = tk.BooleanVar(value=False)
        self._check(pie, tx("pie.recordar"),
                    self.v_recordar, cmd=lambda: None).grid(row=0, column=0, columnspan=4, sticky="w")
        self.aviso = self._tema(tk.Label(pie, text="", font=FUENTE), "aviso")
        self.aviso.grid(row=1, column=0, columnspan=4, sticky="w")
        self._lbl(pie, tx("app.version", version=VERSION), tenue=True).grid(row=2, column=0, sticky="w", pady=(8, 0))
        self._boton(pie, tx("comun.cancelar"), self._cancelar, 10).grid(
            row=2, column=2, sticky="e", padx=(0, 6), pady=(8, 0)
        )
        self._boton(pie, tx("comun.aceptar"), self._aceptar, 10, principal=True).grid(
            row=2, column=3, sticky="e", pady=(8, 0)
        )

    # --------------------------------------------------------------- estados
    def _refrescar_estados(self) -> None:
        def estado(w, activo: bool) -> None:
            try:
                w.configure(state="normal" if activo else "disabled")
            except tk.TclError:
                pass

        curva = self.v_progreso.get() == "curva"
        estado(self.deslizador, curva)
        self.label_curva.configure(fg=self.t["texto"] if curva else self.t["texto_tenue"])

        extra = self.v_completar.get() == "extra"
        estado(self.boton_extra, extra)
        self.label_extra.configure(fg=self.t["texto"] if extra else self.t["texto_tenue"])

        estado(self.spin_inactividad, self.v_inactividad.get())
        estado(self.check_empezar_sola, self.v_con_windows.get())
        asomar = self.v_visibilidad.get() == "asomar"
        estado(self.spin_asomar_cada, asomar)
        estado(self.spin_asomar_seg, asomar)
        estado(self.spin_descanso_largo, self.v_descanso_largo.get())
        estado(self.entrada_descanso_largo, self.v_descanso_largo.get())

        brillo = self.v_brillo.get()
        for r in self.radios_brillo:
            estado(r, brillo)
        for modo, spins in self.spins_brillo.items():
            for s in spins:
                estado(s, brillo and self.v_brillo_modo.get() == modo)
        saltos_posible = brillo and self.v_brillo_modo.get() != "continuo"
        estado(self.check_saltos, saltos_posible)
        saltos = saltos_posible and self.v_saltos.get()
        for w in (self.spin_preaviso, self.spin_recta):
            estado(w, saltos)
        for w in (self.label_preaviso, self.label_preaviso2, self.label_recta, self.label_recta2):
            w.configure(fg=self.t["texto"] if saltos else self.t["texto_tenue"])
        estado(self.radio_vis_salto, saltos)
        if not saltos and self.v_visibilidad.get() == "salto":
            self.v_visibilidad.set("auto")      # sin saltos no hay con qué aparecer
        estado(self.spin_aviso_seg, not self.v_aviso_auto.get())

    # --------------------------------------------------------------- recoger
    def _recoger(self, estricto: bool = True) -> tuple[str, dict]:
        """Lee el formulario. En modo estricto lanza ValueError((mensaje, pestaña))."""
        errores: list[tuple[str, str]] = []
        c = copy.deepcopy(self.cfg)

        texto_inicio = self.entrada_inicio.get().strip()
        try:
            hi, mi = parsear_hhmm(texto_inicio)
            if not (0 <= hi < 24 and 0 <= mi < 60):
                raise ValueError
        except ValueError:
            errores.append((tx("error.inicio"), "general"))
        try:
            duracion = minutos_hhmm(self.entrada_duracion.get())
            if not 0 < duracion <= 24 * 60:
                raise ValueError
            c["duracion_min"] = duracion
        except ValueError:
            errores.append((tx("error.duracion"), "general"))

        c["progreso"] = self.v_progreso.get()
        c["curva"] = ORDEN_CURVAS[self.v_curva.get()]
        c["al_completar"] = self.v_completar.get()
        c["color_extra"] = self.color_extra
        c["inactividad"] = bool(self.v_inactividad.get())
        c["inactividad_min"] = self.spin_inactividad.var.get()
        c["empezar_sola"] = bool(self.v_empezar_sola.get())

        c["visibilidad"] = self.v_visibilidad.get()
        c["asomar_cada_min"] = self.spin_asomar_cada.var.get()
        c["asomar_seg"] = self.spin_asomar_seg.var.get()
        c["altura"] = self.spin_altura.var.get()
        c["marcas_hora"] = bool(self.v_marcas.get())
        c["monitor_modo"] = self.v_monitor_modo.get()
        c["monitor_fijo"] = self.fichas_fijo[self.v_monitor_fijo.get()]
        c["monitores_cadena"] = [f for f, var in self.cadena if var.get()]
        if c["monitores_cadena"] == [ficha(m) for m in self.monitores]:
            c["monitores_cadena"] = []      # todos y en su orden: también los que se añadan
        c["estilo_trabajo"] = copy.deepcopy(self.estilos["trabajo"])
        c["estilo_descanso"] = copy.deepcopy(self.estilos["descanso"])
        c["origen_color"] = self.v_origen.get()
        c["favoritos"] = copy.deepcopy(self.favoritos)
        c["tema_propio"] = dict(self.tema_propio)
        c["burbuja_color"] = self.v_burbuja.get()
        c["burbuja_fondo"] = self.burbuja_fondo

        c["avisos"] = bool(self.v_avisos.get())
        inverso = {tx(f"hito.{h}"): h for h in TIPOS_HITO}
        hitos = []
        for fila in self.filas_hitos:
            tipo = inverso.get(fila["tipo"].get(), "porcentaje")
            valor = fila["valor"].get().strip()
            mensaje = fila["mensaje"].get().strip()
            if not valor and not mensaje:
                continue                    # filas vacías: se ignoran
            if not valor_hito_valido(tipo, valor):
                errores.append((
                    tx("error.hito", valor=valor or tx("error.hito_vacio")),
                    "avisos",
                ))
                continue
            hitos.append({"tipo": tipo, "valor": valor, "mensaje": mensaje})
        c["hitos"] = hitos
        c["no_molestar"] = bool(self.v_no_molestar.get())
        c["descanso_largo"] = bool(self.v_descanso_largo.get())
        c["descanso_largo_min"] = self.spin_descanso_largo.var.get()
        c["descanso_largo_msg"] = self.entrada_descanso_largo.get()

        c["celebracion"] = self.v_celebracion.get()
        c["emojis_propios"] = self.entrada_emojis.get()
        c["imagen_ruta"] = self.entrada_imagen.get().strip().strip('"')
        c["texto_celebracion"] = self.entrada_texto.get()
        c["segundos_celebracion"] = self.spin_segundos.var.get()
        if c["celebracion"] == "imagen" and not os.path.isfile(c["imagen_ruta"]):
            errores.append((tx("error.imagen"), "celebracion"))
        if c["celebracion"] == "emojis_propios" and not separar_emojis(c["emojis_propios"]):
            errores.append((tx("error.emojis"), "celebracion"))

        c["tema_app"] = self.v_tema_app.get()
        c["tema_barra"] = self.v_tema_barra.get()
        c["atenuacion"] = self.v_atenuacion.get()
        c["brillo"] = bool(self.v_brillo.get())
        c["brillo_modo"] = self.v_brillo_modo.get()
        c["saltos"] = bool(self.v_saltos.get())
        c["preaviso_s"] = self.spin_preaviso.var.get()
        c["recta_final_min"] = self.spin_recta.var.get()
        c["aviso_posicion"] = self.v_aviso_posicion.get()
        c["aviso_segundos"] = 0 if self.v_aviso_auto.get() else max(2, entero(
            self.spin_aviso_seg.var.get(), 2, 60, 6
        ))
        if c["visibilidad"] == "salto" and not (
            c["saltos"] and c["brillo"] and c["brillo_modo"] != "continuo"
        ):
            c["visibilidad"] = "auto"
        (p1, p2), (m1, m2) = self.spins_brillo["pixeles"], self.spins_brillo["minutos"]
        c["brillo_px_min"], c["brillo_px_max"] = p1.var.get(), p2.var.get()
        c["brillo_min_min"], c["brillo_min_max"] = m1.var.get(), m2.var.get()

        c = normalizar_config(c, base=self.cfg)
        if estricto and errores:
            raise ValueError(errores[0])
        return texto_inicio, c

    # ----------------------------------------------------- vista previa viva
    def _bucle_vista(self) -> None:
        try:
            if not self.winfo_exists():
                return
            _, c = self._recoger(estricto=False)
            visual = {k: copy.deepcopy(c[k]) for k in CLAVES_VISUALES}
            visual["azar"] = copy.deepcopy(self.azar)
            tema = self._tema_deseado(visual["tema_app"])
            if tema != self.nombre_tema:
                self._aplicar_tema(tema)
            if visual != self._ultima_visual:
                self._ultima_visual = visual
                if self.al_previsualizar:
                    self.al_previsualizar(visual)
            self._pintar_previa(visual)
        except tk.TclError:
            return
        self._id_vista = self.after(50, self._bucle_vista)

    def _pintar_previa(self, v: dict) -> None:
        ancho, alto = 360, 12
        tema = tema_efectivo_barra(v)
        et, ed = (
            estilo_en_tema(estilo_del_dia(v[f"estilo_{m}"], v["azar"], m), tema, v["atenuacion"])
            for m in ("trabajo", "descanso")
        )
        a, b, borde = int(ancho * 0.38), int(ancho * 0.55), int(ancho * 0.78)
        ahora = time.monotonic()
        estela = BRILLO_ANCHO
        if v["brillo"] and v["saltos"] and v["brillo_modo"] != "continuo":
            # Simula la secuencia: preaviso (respira), salto de 30 px, apagado.
            preaviso = min(float(v["preaviso_s"]), 2.0)
            mantener = preaviso + SALTO_BASE_S - BRILLO_ATAQUE + 0.15
            periodo = BRILLO_ATAQUE + mantener + BRILLO_CAIDA + 0.8
            ciclo = ahora % periodo
            brillo = envolvente_brillo(ciclo, 0.0, mantener) * respiracion(ciclo, preaviso)
            avance = suavizar_salida((ciclo - preaviso) / SALTO_BASE_S) if ciclo > preaviso else 0.0
            borde = int(ancho * 0.78) - 30 + int(30 * avance)
            if ciclo < preaviso + SALTO_BASE_S:
                estela = int(BRILLO_ANCHO * ESTELA_SALTO)
        else:
            ciclo = ahora % 3.0
            brillo = envolvente_brillo(ciclo) if v["brillo"] else 0.0
        marcas = [int(ancho * k / 8.5) for k in range(1, 9)] if v["marcas_hora"] else []
        img = self.pintor.pintar(
            ancho, alto, fondo_barra(tema), recortar_segmentos(
                [(0, a, et), (a, b, ed), (b, int(ancho * 0.78), et)], borde
            ),
            0.6, ahora, brillo, borde, marcas, estela,
        )
        self._foto_previa = ImageTk.PhotoImage(img)
        self.lienzo_previa.itemconfigure(self._item_previa, image=self._foto_previa)

    # --------------------------------------------------------------- cierre
    def _aceptar(self) -> None:
        try:
            texto_inicio, c = self._recoger(estricto=True)
        except ValueError as error:
            mensaje, pestana = error.args[0]
            self.aviso.configure(text=mensaje)
            self._mostrar_pestana(pestana)
            return
        self.con_windows = bool(self.v_con_windows.get())
        self.resultado = (texto_inicio, c, bool(self.v_recordar.get()))
        self._cerrar()

    def _cancelar(self) -> None:
        self.resultado = None
        self._cerrar()

    def _cerrar(self) -> None:
        if self._id_vista is not None:
            try:
                self.after_cancel(self._id_vista)
            except (tk.TclError, ValueError):
                pass
        try:
            self.unbind_all("<MouseWheel>")
        except tk.TclError:
            pass
        self.destroy()
