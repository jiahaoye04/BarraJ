"""La aplicación: la ventana de la barra, su bucle y todo lo que la acompaña."""

import copy
import json
import math
import os
import random
import sys
import time
import tkinter as tk
from datetime import date, datetime, timedelta

from . import (
    config, estado, gastos, inicio_windows, migracion, recordatorios, rutas, silencio, tiempo, winapi,
)
from .ajustes import ErrorVentana, VentanaAjustes
from .animacion import (
    BRILLO_ATAQUE, BRILLO_CAIDA, BRILLO_MANTENER, duracion_salto, envolvente_brillo, respiracion,
    suavizar_salida,
)
from .avisador import Avisador
from .azar import estilo_del_dia, generar
from .bandeja import Bandeja
from .burbujas import Burbuja, GestorBurbujas
from .celebraciones import CelebracionEmojis, CelebracionImagen, CelebracionTexto
from .config import FAVORITOS_MAX, PERMANENTES, VigiaPreferencias, guardar_preferencias
from .emojis import separar_emojis
from .estado import Jornada
from .formulario import datos_iniciales
from .franja import Franja
from .horario import duracion_propuesta, minutos_de, sin_caducadas
from .monitores import (
    Monitor, SeguidorRaton, ancho_total, bajo_cursor, donde_cae, elegir, redondear,
)
from .panel import Panel
from .pintor import BRILLO_ANCHO, ESTELA_SALTO, PintorBarra, recortar_segmentos
from .puerta import Puerta
from .temas import (
    INTERVALO_TEMA_S, TEMAS, estilo_en_tema, fondo_barra, tema_efectivo_app, tema_efectivo_barra,
    tokens_burbuja,
)
from .textos import tx
from .tiempo import clave_hito, curva_recomendada, formatear_corto, formatear_hhmm, parsear_hhmm
from .ventanas import FUENTE
from .version import NOMBRE_APP, VERSION
from .winapi import (
    aplicar_estilos, dpi_ventana, forzar_topmost, hwnd_de, menu_contextual_abierto,
    posicion_cursor, rect_ventana, segundos_inactivo,
)

# Revelado automático
SEGUNDOS_ESPERA = 0.05
SEGUNDOS_PERMANENCIA = 5.0
ZONA_DETECCION = 3
PASO_ANIMACION_MS = 25

APARICION_PREVIA_S = 2.0            # "Aparecer con cada salto": margen antes del preaviso

# Intervalos
INTERVALO_LOGICA_MS = 1000
INTERVALO_ANIMACION_MS = 33         # ~30 fps con brillo activo
INTERVALO_MOVIMIENTO_MS = 50        # ~20 fps si solo se mueve el degradado
INTERVALO_HOVER_MS = 100
INTERVALO_TOPMOST_MS = 500
PREPARAR_PANEL_MS = 1500            # con la barra ya puesta
GUARDAR_CUENTAS_S = 60
CERCA_MARCA = 8                     # px a cada lado de una marca en los que se cuenta cuál es
INACTIVO_MIRAR_S = 30               # sin tocar nada este rato, se mira si hay una llamada


class BarraJ:
    def __init__(
        self, con_windows: bool = False, llamada: winapi.Llamada | None = None, reloj=datetime.now,
    ) -> None:
        self.ahora = reloj
        self.root = tk.Tk()
        self.root.withdraw()

        self.vigia = VigiaPreferencias()     # antes de leer: no se pierde ningún cambio
        self.preferencias = migracion.cargar_preferencias()
        self._borrar_fechas_pasadas()
        self.cfg = copy.deepcopy(self.preferencias)
        self.jornada = Jornada()
        self.silencio = silencio.SilencioGuardado()     # antes de que se reescriba estado.json
        self.puerta = Puerta(self)
        self._ignorar_inactividad = False
        self._dialogo_abierto = False
        self._ajustes: VentanaAjustes | None = None
        self.cuentas = gastos.cargar(self.preferencias["horario"])
        self._cuentas_guardadas = time.monotonic()
        self._celebracion_pendiente = False
        self._avisado_sin_guardar = False
        self._ocupado_hasta: datetime | None = None     # última vez con una llamada en marcha

        # En espera: sin jornada y sin barra, solo el icono, hasta el día nuevo
        self.en_espera = False
        self._dia_cerrado: date | None = None   # None = se puede empezar ya
        self._ultima_actividad = self.ahora()
        self._llamada = llamada

        self.tema_ui = tema_efectivo_app(self.cfg)
        self.tema_barra = tema_efectivo_barra(self.cfg)
        self._ultimo_chequeo_tema = time.monotonic()

        # Pintado
        self.pintor = PintorBarra()
        self.segmentos: list = []           # sobre el ancho de la barra ENTERA
        self.px_borde = 0                   # punta VISIBLE
        self.px_real = 0                    # punta según el tiempo real
        self.px_visible: float | None = None
        self._salto: dict | None = None     # deslizamiento en curso
        self._ultima_suelta = time.monotonic()
        self.marcas: list[int] = []
        self.marcas_recordatorio: list[tuple[int, recordatorios.Cita]] = []
        self.progreso_real = 0.0
        self._render_id = None

        # Monitores: una franja en cada uno de los elegidos
        self.monitores = winapi.monitores() or [winapi.monitor_de_reserva()]
        self.elegidos: list[Monitor] = []
        self.franjas: list[Franja] = []
        self.ancho = 0                      # de la barra entera, todas las franjas juntas
        self.seguidor = SeguidorRaton()
        cursor = bajo_cursor(self.monitores, *posicion_cursor())
        self.monitor_seguido = cursor.nombre if cursor else None
        self._distribuir()

        # Revelado
        self.altura_visible = 0
        self.desde_cuando_encima: float | None = None
        self.ocultar_a_partir_de: float | None = None
        self.animacion_id = None
        self.forzar_hasta = 0.0
        self._venia_forzada = False
        self.proximo_asomo: float | None = None
        self.tooltip_visible = False

        # Brillo
        self.pulso_inicio: float | None = None
        self.pulso_base = 0.0
        self.pulso_mantener = BRILLO_MANTENER
        self.pulso_preaviso = 0.0           # s de "respiración" antes de saltar
        self._destello_pendiente = False    # esperando a que la barra aparezca
        self._recta_final_iniciada = False
        self.diagnostico_activo = os.path.exists(rutas.diagnostico_on())
        self._ultimo_px = -1
        self._umbral_px: int | None = None
        self._proximo_brillo: float | None = None

        self.bandeja: Bandeja | None = None
        self.panel: Panel | None = None
        self.burbujas = GestorBurbujas(self)
        self.avisador = Avisador(self)      # antes del diálogo: avisa también con él abierto

        if not self._cargar_estado():
            self._cerrar_dia_de_cuentas()
            if con_windows:
                # Windows puede abrirla con la sesión aún bloqueada (reinicio
                # nocturno por actualizaciones): se espera a que haya alguien.
                self.en_espera = True
                if self.jornada.cerrada:        # reinicio con el día ya hecho
                    self._dia_cerrado = self._ultima_actividad.date()
                self.jornada = Jornada()
            else:
                self.jornada = Jornada()
                if not self.pedir_configuracion():
                    sys.exit(0)

        self._actualizar_temas(forzar=True)
        self._construir_barra()
        self._construir_tooltip()
        self.panel = self._crear_panel()
        self.bandeja = Bandeja(self)
        self._aplicar_visibilidad()
        self._programar_asomo()
        self._sincronizar_hitos()
        self._recalcular()

        self._bucle_logica()
        self._despertar_render()            # arranca el bucle de pintado (uno solo)
        self._bucle_hover()
        self._bucle_topmost()

    # ------------------------------------------------------------ monitores
    def _distribuir(self) -> None:
        """Reparte la barra entre los monitores que toquen. No hace nada si no ha cambiado."""
        elegidos = elegir(self.monitores, self.cfg, self.monitor_seguido)
        if self.cfg["monitor_modo"] == "raton":
            self.monitor_seguido = elegidos[0].nombre
        if elegidos == self.elegidos:
            return
        total = ancho_total(elegidos)
        if self.ancho and total != self.ancho:
            self._reescalar(total / self.ancho)
        self.elegidos, self.ancho = elegidos, total
        if self.franjas:
            self._colocar_franjas()
            self._recalcular()
            self._despertar_render()

    def _reescalar(self, k: float) -> None:
        """La barra entera mide otra cosa: la punta sigue en la misma parte de la jornada."""
        self.px_real = redondear(self.px_real * k)
        if self.px_visible is not None:
            self.px_visible *= k
            self.px_borde = redondear(self.px_visible)
        if self._salto is not None:
            self._salto["desde"] *= k
        self._umbral_px = None
        self._ultimo_px = -1

    def _colocar_franjas(self) -> None:
        while len(self.franjas) > len(self.elegidos):
            self.franjas.pop().destruir()
        for franja, monitor in zip(self.franjas, self.elegidos):
            franja.colocar(monitor, self.altura)
        for monitor in self.elegidos[len(self.franjas):]:
            franja = Franja(self.root, monitor, self.altura, fondo_barra(self.tema_barra))
            franja.mostrar(self.altura_visible)
            self.franjas.append(franja)

    def _vigilar_monitores(self) -> None:
        """Conectar, quitar o cambiar una pantalla (o la barra de tareas) recoloca la barra."""
        conectados = winapi.monitores()
        if conectados and conectados != self.monitores:
            self.monitores = conectados
            self._distribuir()

    def _seguir_raton(self, x: int, y: int, ahora: float) -> None:
        if self.cfg["monitor_modo"] != "raton":
            return
        cursor = bajo_cursor(self.monitores, x, y)
        destino = self.seguidor.mirar(
            self.elegidos[0].nombre, cursor.nombre if cursor else None, ahora
        )
        if destino is None:
            return

        def cambiar() -> None:
            self.monitor_seguido = destino
            self._distribuir()

        self.franjas[0].mudar(cambiar)

    def _punta(self) -> tuple[int, float]:
        """(índice del monitor, píxel dentro de él) donde está la punta visible."""
        return donde_cae(self.px_borde, self.ancho, [m.ancho for m in self.elegidos])

    def monitor_punta(self) -> Monitor:
        return self.elegidos[self._punta()[0]]

    @property
    def objetivo(self) -> float:
        """Segundos de trabajo efectivo de la jornada."""
        return self.duracion_min * 60.0

    @property
    def duracion_min(self) -> int:
        return self.jornada.duracion_min or duracion_propuesta(self.cfg, self._dia_de_cuentas())

    @property
    def modo(self) -> str:
        return self.jornada.modo

    @property
    def altura(self) -> int:
        return self.cfg["altura"]

    @property
    def curva(self) -> str:
        """La elegida o, en automático, la que va con las horas de hoy."""
        return self.cfg["curva"] or curva_recomendada(self.duracion_min)

    def en_horas_extra(self) -> bool:
        return self.jornada.completada and self.cfg["al_completar"] == "extra"

    def _saltos_configurados(self) -> bool:
        c = self.cfg
        return (
            c["saltos"] and c["brillo"] and c["brillo_modo"] != "continuo"
            and not self.en_horas_extra()
        )

    def _en_recta_final(self) -> bool:
        if self.jornada.inicio is None:
            return False
        return tiempo.en_recta_final(self._trabajo_restante(), self.cfg["recta_final_min"])

    def _saltos_activos(self) -> bool:
        return self._saltos_configurados() and not self._en_recta_final()

    # ---------------------------------------------------------------- estado
    def _cargar_estado(self) -> bool:
        leido = estado.cargar(self.preferencias, self.ahora().date())
        if leido is None:
            return False
        if leido[0].cerrada:
            self.jornada = leido[0]
            return False
        self.jornada, self.cfg = leido
        if self.jornada.completada and self.cfg["al_completar"] == "cerrar":
            self._celebracion_pendiente = True
        return True

    def _guardar_estado(self) -> None:
        if self.jornada.inicio is not None:
            self.comprobar_guardado(estado.guardar(self.jornada, self.cfg))

    def comprobar_guardado(self, guardado: bool) -> None:
        """Si el disco falla, se avisa una vez; al recuperarse, vuelve a avisar."""
        ya_avisado, self._avisado_sin_guardar = self._avisado_sin_guardar, not guardado
        if not guardado and not ya_avisado:
            self._avisar_fallo(tx("aviso.no_guardado"))

    # --------------------------------------------------------- configuración
    @property
    def ajustes_abiertos(self) -> bool:
        return self._dialogo_abierto

    def pedir_configuracion(self, hora: datetime | None = None, pagina: str = "") -> bool:
        """
        Abre los ajustes y espera sin parar la barra. True si hay jornada al
        acabar. Mis gastos y Recordatorios, abiertas en espera, guardan sin empezarla.
        """
        if self._dialogo_abierto:
            if self._ajustes:
                self._ajustes.al_frente(pagina)
            return False
        self._leer_lo_ocupado()
        self._dialogo_abierto = True
        agenda = self.avisador.agenda.datos
        empezar = self.jornada.inicio is not None or pagina not in ("gastos", "recordatorios")
        margen = 0
        if self.jornada.inicio:
            hora = self.jornada.inicio
        else:
            hora, margen = self._con_margen(hora or self.ahora())
        con_windows = inicio_windows.activado()
        previa, azar_previo = copy.deepcopy(self.cfg), self.jornada.azar
        try:
            self._ajustes = VentanaAjustes(
                self.root,
                datos_iniciales(
                    self.cfg, azar_previo, hora.strftime("%H:%M"), con_windows, self.monitores,
                    self.cuentas, pagina, empezar, self.jornada.duracion_min, self._dia_de_cuentas(),
                    margen, agenda, self.ahora().date(),
                ),
                {
                    "previsualizar": lambda m: self._previsualizar(m["visual"]),
                    "probar_aviso": lambda m: self._probar_aviso(m["cfg"]),
                    "probar_celebracion": lambda m: self._probar_celebracion(m["cfg"]),
                },
            )
            aceptado = self._ajustes.esperar()
        except ErrorVentana as error:
            winapi.mensaje_error(NOMBRE_APP, tx("error.ventana", detalle=error).strip())
            aceptado = None
            if empezar and self.jornada.inicio is None:     # que no se quede sin barra
                return self._empezar_jornada(hora)
        finally:
            self._dialogo_abierto = False
            self._ajustes = None

        if aceptado is None:
            self.cfg, self.jornada.azar = previa, azar_previo
            self._config_cambiada()
            return False

        self._cambiar_gastos(aceptado["gastos"])
        self.avisador.cambiar(aceptado["agenda"], agenda)
        self.cfg = aceptado["cfg"]
        if aceptado["recordar"] or not empezar:
            self.comprobar_guardado(guardar_preferencias(self.cfg))
            self.preferencias = copy.deepcopy(self.cfg)
        else:
            permanentes = {k: copy.deepcopy(self.cfg[k]) for k in PERMANENTES}
            if any(self.preferencias[k] != v for k, v in permanentes.items()):
                self.preferencias.update(permanentes)
                self.comprobar_guardado(guardar_preferencias(self.preferencias))
        if aceptado["con_windows"] != con_windows and not inicio_windows.fijar(aceptado["con_windows"]):
            self._avisar_fallo(tx("aviso.sin_inicio_windows"))
        if not empezar:
            self.jornada.azar = azar_previo
            self._config_cambiada()
            return False

        self.jornada.azar = aceptado["azar"]
        self.jornada.duracion_min = aceptado["duracion"]
        # Al corregir una jornada que empezó ayer, la hora es de ayer.
        h, m = parsear_hhmm(aceptado["inicio"])
        dia = self.jornada.inicio or self.ahora()
        return self._empezar_jornada(dia.replace(hour=h, minute=m, second=0, microsecond=0))

    def _empezar_jornada(self, inicio: datetime) -> bool:
        """Empieza la jornada o corrige la hora de la que hay."""
        self.jornada.fijar_inicio(inicio)
        if not self.jornada.duracion_min:
            self.jornada.duracion_min = duracion_propuesta(self.cfg, inicio.date())
        self.en_espera = False
        self._jornada_cambiada()
        return True

    def cambiar_duracion(self, minutos: int) -> None:
        """Otra duración solo para hoy: el horario no se toca."""
        if self.en_espera or self._dialogo_abierto or minutos == self.duracion_min:
            return
        self.jornada.duracion_min = minutos
        self._jornada_cambiada()
        salida = self.ahora() + timedelta(seconds=max(0.0, self._trabajo_restante()))
        self._confirmar(
            tx("aviso.duracion_hoy", duracion=formatear_hhmm(minutos), salida=salida.strftime("%H:%M")))

    def _borrar_fechas_pasadas(self) -> None:
        """Las horas de otra fecha de hace más de dos meses ya no sirven de nada."""
        quedan = sin_caducadas(self.preferencias["excepciones"], self.ahora().date())
        if quedan != self.preferencias["excepciones"]:
            self.preferencias["excepciones"] = quedan
            guardar_preferencias(self.preferencias)

    def _contar_cambio_de_horario(self) -> None:
        """Al venir de la 4.0, una vez: Mis gastos ya no tiene su propio horario."""
        if self.preferencias["aviso_horario"] and not self._dialogo_abierto and not self.silenciado:
            self.preferencias["aviso_horario"] = self.cfg["aviso_horario"] = False
            self.comprobar_guardado(guardar_preferencias(self.preferencias))
            self._avisar(tx("aviso.horario_unico"))

    # ------------------------------------------------------------- Mis gastos
    def _dia_de_cuentas(self) -> date:
        """Una jornada que pasa de medianoche cuenta en el día en que empezó."""
        return (self.jornada.inicio or self.ahora()).date()

    def _guardar_cuentas(self) -> None:
        self._cuentas_guardadas = time.monotonic()
        self.comprobar_guardado(gastos.guardar_estado(self.cuentas))

    def _cambiar_gastos(self, datos: dict) -> None:
        if datos != self.cuentas.datos:
            self.cuentas.cambiar_datos(datos)
            self.comprobar_guardado(gastos.guardar_datos(self.cuentas))
            self._guardar_cuentas()

    def _gestionar_gastos(self, ahora: datetime) -> None:
        if not self.cuentas.activo or self._falta_leer():
            return
        dia = self._dia_de_cuentas()
        self.cuentas.registrar(dia, gastos.tramos_trabajo(self.jornada.tramos, ahora))
        avisos = self.cuentas.avanzar(dia)
        if self.cuentas.datos["avisos"]:
            for aviso in avisos:
                self._avisar(gastos.texto_aviso(aviso))
        if avisos or time.monotonic() - self._cuentas_guardadas >= GUARDAR_CUENTAS_S:
            self._guardar_cuentas()

    def _cerrar_dia_de_cuentas(self) -> None:
        if self.cuentas.estado["actual"]:
            self.cuentas.cerrar_dia()
            self._guardar_cuentas()

    # -------------------------------------------------------------- día nuevo
    def _esperar_dia_nuevo(self, dia: date | None) -> None:
        """Deja la jornada y se queda en la bandeja, sin barra."""
        self._cerrar_dia_de_cuentas()
        self.jornada = Jornada()
        self._borrar_fechas_pasadas()
        self.cfg = copy.deepcopy(self.preferencias)     # lo de «solo hoy» acaba aquí
        self.en_espera = True
        self._dia_cerrado = dia
        self._celebracion_pendiente = False
        self._ignorar_inactividad = False
        self.px_visible = None
        self._salto = None
        self.pulso_inicio = None
        self.tooltip.withdraw()
        self.tooltip_visible = False
        self._config_cambiada()

    def _gestionar_espera(self, ahora: datetime) -> None:
        llamada = self._llamada is not None and self._llamada.recibida()
        if llamada:
            self.root.after(0, self.pedir_configuracion)
        if llamada or self._dialogo_abierto:
            return
        if self._dia_cerrado and tiempo.ha_pasado_la_noche(
            self._dia_cerrado, ahora, self._ultima_actividad
        ):
            self._dia_cerrado = None
        if segundos_inactivo() >= 3 or winapi.sesion_bloqueada():
            return
        self._ultima_actividad = ahora
        if self._dia_cerrado is None and ahora.hour >= tiempo.HORA_MINIMA_AUTO:
            se_trabaja = bool(minutos_de(self.cfg, ahora.date()))
            if se_trabaja and self.silenciado and not self.cfg["empezar_sola"]:
                return                      # preguntaría con una ventana: espera a que se quite
            self._dia_cerrado = ahora.date()            # se ofrece una vez al día
            if se_trabaja:                              # y si no se trabaja, ninguna
                self.root.after(0, self._empezar_dia)

    def _empezar_dia(self) -> None:
        hora = tiempo.hora_de_empezar(self.ahora(), winapi.hora_inicio_sesion())
        if not self.cfg["empezar_sola"]:
            self.pedir_configuracion(hora)
            return
        hora, margen = self._con_margen(hora)
        self._empezar_jornada(hora)
        texto = tx("aviso.empezada_margen", margen=margen) if margen else ""
        self._avisar(tx("aviso.empezada", hora=f"{hora.hour}:{hora:%M}", margen=texto))

    def empezar_ahora(self) -> None:
        """Desde el panel: como cuando empieza sola, pero porque se ha pedido."""
        if not self.en_espera or self._dialogo_abierto:
            return
        hora = tiempo.hora_de_empezar(self.ahora(), winapi.hora_inicio_sesion())
        self._empezar_jornada(self._con_margen(hora)[0])

    def _con_margen(self, hora: datetime) -> tuple[datetime, int]:
        """(hora de fichar, minutos que se han restado). Solo al empezar una jornada."""
        fichaje = tiempo.con_margen(hora, self.cfg["margen_min"])
        return fichaje, int((hora - fichaje).total_seconds() // 60)

    def _jornada_cambiada(self) -> None:
        """Tras cambiar la configuración del día: la aplica y la guarda."""
        # Si se alarga la jornada después de completarla, vuelve a estar en curso.
        if self.jornada.completada and self._trabajo_restante() > 0:
            self.jornada.completada = False
            self._celebracion_pendiente = False
        if self.jornada.inicio and self.cfg["origen_color"] != "fijo" and not self.jornada.azar:
            self.jornada.azar = self.nuevo_azar(self.cfg)
        self._sincronizar_hitos()
        self._guardar_estado()
        self._config_cambiada()

    def _recargar_preferencias(self) -> None:
        """
        Aplica los cambios hechos en `preferencias.json` sin reiniciar. Solo
        las claves que han cambiado: lo ajustado «solo para hoy» se respeta.
        """
        if self._dialogo_abierto or self._falta_leer():
            return                          # al cerrarlo se volverá a mirar
        cambios = self.vigia.cambios(self.preferencias)
        if not cambios:
            return
        dia = self._dia_de_cuentas()
        segun_horario = self.jornada.duracion_min == duracion_propuesta(self.preferencias, dia)
        self.preferencias.update(copy.deepcopy(cambios))
        self.cfg.update(copy.deepcopy(cambios))
        if self.jornada.inicio and segun_horario:       # lo de «solo hoy» se respeta
            self.jornada.duracion_min = duracion_propuesta(self.preferencias, dia)
        self._cambiar_gastos({**self.cuentas.datos, "horario": list(self.preferencias["horario"])})
        if "origen_color" in cambios:
            self.jornada.azar = None
        self._jornada_cambiada()

    def _falta_leer(self) -> bool:
        return config.sin_leer(rutas.preferencias(), rutas.gastos(), rutas.gastos_estado())

    def _leer_lo_ocupado(self) -> None:
        """
        Al arrancar, otro programa tenía cogidos los ajustes o Mis gastos y se ha empezado
        con los de fábrica. En cuanto los suelta se leen, sin guardar nada hasta entonces.
        """
        ficheros = (rutas.preferencias(), rutas.gastos(), rutas.gastos_estado())
        if self._dialogo_abierto or not self._falta_leer() or not all(map(config.se_deja_leer, ficheros)):
            return
        self.vigia = VigiaPreferencias()
        antes, self.preferencias = self.preferencias, migracion.cargar_preferencias()
        self._borrar_fechas_pasadas()
        self.cuentas = gastos.cargar(self.preferencias["horario"])
        # Lo que la jornada de hoy ya traía distinto es «solo hoy», y su duración no se mueve
        cambios = {
            k: v for k, v in self.preferencias.items()
            if v != antes[k] and (k in PERMANENTES or self.cfg[k] == antes[k])
        }
        self.cfg.update(copy.deepcopy(cambios))
        if "origen_color" in cambios:
            self.jornada.azar = None
        self._jornada_cambiada()

    def _previsualizar(self, visual: dict) -> None:
        """Cambios en vivo mientras los ajustes están abiertos."""
        visual = copy.deepcopy(visual)
        self.jornada.azar = visual.pop("azar")
        self.cfg.update(visual)
        self._aplicar_cambios_visuales()

    def _aplicar_cambios_visuales(self) -> None:
        self.pintor.limpiar()
        self._actualizar_temas(forzar=True)
        self._distribuir()
        if self.franjas:
            for franja in self.franjas:
                franja.altura = self.altura
            if self.altura_visible > 0 and self.animacion_id is None:
                self._fijar_altura(self.altura)
            self._recalcular()
            self._despertar_render()
        self._actualizar_icono()

    def _config_cambiada(self) -> None:
        self._aplicar_cambios_visuales()
        if self.franjas:
            self._aplicar_visibilidad()
        self._programar_asomo()
        self._reiniciar_brillo()
        self._actualizar_menu()

    def _probar_celebracion(self, cfg: dict) -> None:
        self.lanzar_celebracion(cfg, lambda: None, a_proposito=True)

    def _probar_aviso(self, cfg: dict) -> None:
        self.cfg["aviso_posicion"] = cfg["aviso_posicion"]
        self.cfg["aviso_segundos"] = cfg["aviso_segundos"]
        mensaje = cfg["hitos"][0]["mensaje"] if cfg["hitos"] else tx("aviso.prueba")
        self.burbujas.encolar(
            self._formatear_mensaje(mensaje), urgente=True, respetar_no_molestar=False, a_proposito=True
        )

    # ----------------------------------------------------------------- temas
    def _actualizar_temas(self, forzar: bool = False) -> None:
        ahora = time.monotonic()
        if not forzar and ahora - self._ultimo_chequeo_tema < INTERVALO_TEMA_S:
            return
        self._ultimo_chequeo_tema = ahora
        ui, barra = tema_efectivo_app(self.cfg), tema_efectivo_barra(self.cfg)
        if not forzar and (ui, barra) == (self.tema_ui, self.tema_barra):
            return
        self.tema_ui, self.tema_barra = ui, barra
        self.pintor.limpiar()
        if self.franjas:
            for franja in self.franjas:
                franja.lienzo.configure(bg=fondo_barra(barra))
            self._recalcular()
            self._despertar_render()
        if hasattr(self, "etiqueta"):
            self._estilizar_tooltip()

    def estilo_actual(self, modo: str) -> dict:
        return estilo_del_dia(self.cfg[f"estilo_{modo}"], self.jornada.azar, modo)

    def tokens_burbuja(self) -> dict[str, str]:
        return tokens_burbuja(self.cfg, self.tema_ui, self.estilo_actual(self.modo)["colores"][0])

    def nuevo_azar(self, cfg: dict) -> dict:
        favoritos = cfg["favoritos"] if cfg["origen_color"] == "favoritos" else ()
        return generar(fondo_barra(tema_efectivo_barra(cfg)), favoritos)

    def tirar_dado(self) -> None:
        """Otros colores al azar para hoy, sin tocar los que haya configurados."""
        if self.en_espera or self._dialogo_abierto:
            return
        self.jornada.azar = self.nuevo_azar(self.cfg)
        self._guardar_estado()
        self._aplicar_cambios_visuales()
        self._actualizar_menu()
        self.asomar(SEGUNDOS_PERMANENCIA)       # si está escondida, que se vean

    def guardar_favorito(self) -> None:
        if not self.jornada.azar or self._dialogo_abierto:
            return
        receta = self.jornada.azar["receta"]
        if receta not in self.preferencias["favoritos"]:
            self.preferencias["favoritos"] = [*self.preferencias["favoritos"], receta][-FAVORITOS_MAX:]
            self.cfg["favoritos"] = copy.deepcopy(self.preferencias["favoritos"])
            self.comprobar_guardado(guardar_preferencias(self.preferencias))
        self._confirmar(tx("aviso.favorito"))

    def _estilo_render(self, modo: str) -> dict:
        return estilo_en_tema(self.estilo_actual(modo), self.tema_barra, self.cfg["atenuacion"])

    def _estilo_extra(self) -> dict:
        c = self.cfg["color_extra"]
        return estilo_en_tema(
            {"tipo": "plano", "colores": [c]}, self.tema_barra, self.cfg["atenuacion"]
        )

    # ----------------------------------------------------------------- barra
    def _construir_barra(self) -> None:
        self._colocar_franjas()

    def _fijar_altura(self, altura: int) -> None:
        """Ajusta cuánta barra asoma por el borde inferior (0 = oculta), a 96 ppp."""
        self.altura_visible = max(0, min(self.altura, altura))
        for franja in self.franjas:
            franja.mostrar(self.altura_visible)
        if self.altura_visible:
            self._despertar_render()

    def _animar_altura(self, destino: int) -> None:
        if self.animacion_id is not None:
            try:
                self.root.after_cancel(self.animacion_id)
            except (tk.TclError, ValueError):
                pass
            self.animacion_id = None

        def paso() -> None:
            if self.altura_visible == destino:
                self.animacion_id = None
                return
            avance = 1 if destino > self.altura_visible else -1
            self._fijar_altura(self.altura_visible + avance)
            self.animacion_id = self.root.after(PASO_ANIMACION_MS, paso)

        paso()

    def _aplicar_visibilidad(self) -> None:
        if not self.franjas:
            return
        self.desde_cuando_encima = None
        self.ocultar_a_partir_de = None
        self.forzar_hasta = 0.0
        self._venia_forzada = False
        if self.animacion_id is not None:
            try:
                self.root.after_cancel(self.animacion_id)
            except (tk.TclError, ValueError):
                pass
            self.animacion_id = None
        visible = self.cfg["visibilidad"] == "siempre" and not self.en_espera
        self._fijar_altura(self.altura if visible else 0)

    def asomar(self, segundos: float) -> None:
        """Muestra la barra un rato aunque esté en modo oculto."""
        if self.cfg["visibilidad"] == "siempre":
            return
        self.forzar_hasta = max(self.forzar_hasta, time.monotonic() + segundos)

    def _programar_asomo(self) -> None:
        if self.cfg["visibilidad"] == "asomar":
            self.proximo_asomo = time.monotonic() + self.cfg["asomar_cada_min"] * 60
        else:
            self.proximo_asomo = None

    def _gestionar_asomo(self) -> None:
        if self.proximo_asomo is not None and time.monotonic() >= self.proximo_asomo:
            self.asomar(self.cfg["asomar_seg"])
            self.root.after(200, self._disparar_brillo)
            self._programar_asomo()

    def punta_en_pantalla(self) -> tuple[int, int]:
        """
        Centro del último píxel pintado de la barra, en coordenadas de pantalla.
        Se mide con el rectángulo REAL de la ventana de la barra que da Windows,
        no con la geometría que le pedimos, por si el escalado la desplaza.
        """
        indice, dentro = self._punta()
        if self.franjas:
            izq, arriba, der, _ = self.franjas[indice].rect()
        else:                               # primer arranque, con Configurar abierto
            izq, _, der, arriba = self.elegidos[indice].trabajo
        # floor, no round: round() de Python redondea al par (376,5 -> 376 pero
        # 383,5 -> 384) y el mismo píxel caería a un lado u otro según la posición.
        escala = (der - izq) / self.elegidos[indice].ancho
        return int(math.floor(izq + dentro * escala)), arriba - 2

    def limites_barra(self, _x: int = 0, _y: int = 0) -> tuple[int, int, int, int]:
        return self.monitor_punta().trabajo

    # -------------------------------------------------------------- progreso
    def _trabajo_restante(self) -> float:
        return self.objetivo - self.jornada.trabajado(self.ahora())

    def _recalcular(self) -> None:
        """Segmentos de color, punta y marcas. Se llama una vez por segundo."""
        if self.jornada.inicio is None:
            return
        ahora = self.ahora()
        objetivo = self.objetivo
        trabajado = self.jornada.trabajado(ahora)
        self.progreso_real = max(0.0, min(1.0, trabajado / objetivo)) if objetivo else 0.0

        if self.en_horas_extra():
            self.segmentos = [(0, self.ancho, self._estilo_extra())]
            self.px_borde = self.px_real = self.ancho
            self.px_visible = float(self.ancho)
            self._salto = None
            self.marcas = []
            self.marcas_recordatorio = []
            return

        exp = tiempo.exponente(self.cfg["progreso"], self.curva)
        datos = (self.jornada.inicio, self.jornada.tramos, objetivo, exp, self.ancho, ahora)
        segmentos, px_borde = tiempo.calcular_segmentos(*datos)
        self.segmentos = [(x0, x1, self._estilo_render(modo)) for x0, x1, modo in segmentos]
        self.px_real = px_borde
        if self.px_visible is None or not self._saltos_configurados():
            self.px_visible = float(px_borde)       # sin saltos: sigue al tiempo real
            self._salto = None
            self._recta_final_iniciada = False
        elif self._en_recta_final():
            # Recta final: un último salto suelta lo acumulado y, a partir de
            # ahí, la barra avanza de forma continua hasta el final.
            ocupado = self._salto is not None or self._destello_pendiente
            if ocupado:
                self.px_visible = min(self.px_visible, float(px_borde))
            elif not self._recta_final_iniciada and self.px_visible < px_borde - 0.5:
                self._recta_final_iniciada = True
                self.px_visible = min(self.px_visible, float(px_borde))
                self.root.after(0, lambda: self._iniciar_destello(final=True))
            else:
                self._recta_final_iniciada = True
                self.px_visible = float(px_borde)
        else:
            self._recta_final_iniciada = False
            # La punta visible nunca va por delante de la real (p. ej. tras
            # cambiar la hora de inicio o la duración).
            self.px_visible = min(self.px_visible, float(px_borde))
        self.px_borde = int(round(self.px_visible))

        self.marcas = tiempo.calcular_marcas(*datos) if self.cfg["marcas_hora"] else []
        self.marcas_recordatorio = recordatorios.marcas(self.avisador.agenda.datos, *datos)

    # ---------------------------------------------------------------- render
    def _bucle_render(self) -> None:
        self._render_id = None
        espera = INTERVALO_LOGICA_MS
        try:
            if self.altura_visible > 0:
                espera = self._pintar()
        finally:
            self._render_id = self.root.after(espera, self._bucle_render)

    def _despertar_render(self) -> None:
        if not self.franjas:
            return
        if self._render_id is not None:
            try:
                self.root.after_cancel(self._render_id)
            except (tk.TclError, ValueError):
                pass
        self._render_id = self.root.after(0, self._bucle_render)

    def _avanzar_salto(self, ahora: float) -> None:
        if self._salto is None:
            return
        if ahora < self._salto["inicio"]:
            return                          # preaviso: la cabeza brilla, la barra espera
        u = (ahora - self._salto["inicio"]) / self._salto["duracion"]
        if u >= 1.0:
            self.px_visible = float(self.px_real)
            self._salto = None
        else:
            p0 = self._salto["desde"]
            self.px_visible = p0 + (self.px_real - p0) * suavizar_salida(u)
        self.px_borde = int(round(self.px_visible))

    def segmentos_a_la_vista(self) -> list:
        """Hasta la punta que se ve, que con el avance por saltos va por detrás de la real."""
        if self.px_borde < self.px_real:
            return recortar_segmentos(self.segmentos, self.px_borde)
        return self.segmentos

    def _pintar(self) -> int:
        """Pinta un frame y devuelve cuántos ms esperar hasta el siguiente."""
        ahora = time.monotonic()
        self._avanzar_salto(ahora)
        brillo = self._intensidad_brillo(ahora)
        segmentos = self.segmentos_a_la_vista()
        estela = int(BRILLO_ANCHO * ESTELA_SALTO) if self._salto is not None else BRILLO_ANCHO
        fondo, n = fondo_barra(self.tema_barra), len(self.franjas)
        for i, franja in enumerate(self.franjas):
            # Cada franja pinta la barra entera a la escala de su monitor y
            # enseña su trozo: el brillo pasa de una a otra sin cortes.
            k = n * franja.ancho / self.ancho
            franja.pintar(self.pintor.pintar(
                n * franja.ancho, franja.alto, fondo,
                [(redondear(x0 * k), redondear(x1 * k), e) for x0, x1, e in segmentos],
                self.progreso_real, ahora, brillo, redondear(self.px_borde * k),
                [redondear(m * k) for m in self.marcas], redondear(estela * franja.monitor.escala),
                recorte=(i * franja.ancho, (i + 1) * franja.ancho),
                avisos=[redondear(px * k) for px, _ in self.marcas_recordatorio], escala=franja.monitor.escala,
            ))
        if self.pulso_inicio is not None or self._salto is not None:
            return INTERVALO_ANIMACION_MS
        if any(s[2]["tipo"] == "movimiento" for s in self.segmentos):
            return INTERVALO_MOVIMIENTO_MS
        return INTERVALO_LOGICA_MS

    # ---------------------------------------------------------------- brillo
    def _reiniciar_brillo(self) -> None:
        self._ultimo_px = -1
        self._umbral_px = None
        self._proximo_brillo = None
        self._ultima_suelta = time.monotonic()

    def _intensidad_brillo(self, ahora: float) -> float:
        if self.pulso_inicio is None:
            return 0.0
        s = ahora - self.pulso_inicio
        if s >= BRILLO_ATAQUE + self.pulso_mantener + BRILLO_CAIDA:
            self.pulso_inicio = None
            return 0.0
        return envolvente_brillo(s, self.pulso_base, self.pulso_mantener) * respiracion(
            s, self.pulso_preaviso
        )

    def _soltar_acumulado(self, ahora: float) -> tuple[float, float]:
        """
        Avance por saltos: programa el salto hasta la punta real tras el
        preaviso. Devuelve (preaviso, duración del salto); (0, 0) si no hay
        nada que soltar.
        """
        if not self._saltos_configurados() or self.px_visible is None:
            return 0.0, 0.0
        acumulado = ahora - self._ultima_suelta
        self._ultima_suelta = ahora
        # Cualquier destello reinicia el ciclo, sea periódico, de hito o al asomar.
        modo = self.cfg["brillo_modo"]
        if modo == "pixeles":
            self._umbral_px = self.px_real + random.randint(
                self.cfg["brillo_px_min"], self.cfg["brillo_px_max"]
            )
        elif modo == "minutos":
            self._proximo_brillo = ahora + random.uniform(
                self.cfg["brillo_min_min"], self.cfg["brillo_min_max"]
            ) * 60
        if self.px_real - self.px_visible < 0.5:
            return 0.0, 0.0
        preaviso = float(self.cfg["preaviso_s"])
        duracion = duracion_salto(acumulado)
        self._salto = {
            "inicio": ahora + preaviso, "desde": self.px_visible, "duracion": duracion,
        }
        return preaviso, duracion

    def _disparar_brillo(self) -> None:
        if not self.cfg["brillo"] or self.en_horas_extra():
            return
        if self._salto is not None:
            return                      # ya hay un salto en marcha
        ahora = time.monotonic()
        preaviso, duracion = self._soltar_acumulado(ahora)
        if duracion == 0.0 and (
            self.pulso_inicio is not None and ahora - self.pulso_inicio < BRILLO_ATAQUE
        ):
            return                      # ya está encendiéndose
        # Si había un pulso apagándose, el nuevo arranca desde su intensidad.
        self.pulso_base = self._intensidad_brillo(ahora)
        self.pulso_inicio = ahora
        # Secuencia de un salto: preaviso (respira) -> salto -> apagado. La
        # cabeza sigue encendida hasta que la punta llega a su sitio.
        self.pulso_preaviso = preaviso if duracion else 0.0
        if duracion:
            self.pulso_mantener = max(
                BRILLO_MANTENER, preaviso + duracion - BRILLO_ATAQUE + 0.15
            )
        else:
            self.pulso_mantener = BRILLO_MANTENER
        self._despertar_render()

    def _iniciar_destello(self, final: bool = False) -> None:
        """
        Punto de entrada de todo destello. Con «Aparecer con cada salto» y la
        barra oculta, primero la hace aparecer y espera unos segundos para
        que dé tiempo a mirar; después, preaviso, salto y apagado.
        """
        if self._destello_pendiente:
            return
        aparecer = (
            self.cfg["visibilidad"] == "salto"
            and self._saltos_configurados()
            and (final or not self._en_recta_final())
            and self._salto is None
            and self.px_visible is not None
            and self.px_real - self.px_visible >= 0.5
            and self.altura_visible < self.altura
        )
        if not aparecer:
            self._disparar_brillo()
            return
        acumulado = time.monotonic() - self._ultima_suelta + APARICION_PREVIA_S
        total = (
            APARICION_PREVIA_S + self.cfg["preaviso_s"] + duracion_salto(acumulado)
            + BRILLO_CAIDA
        )
        self.asomar(total)
        self._destello_pendiente = True

        def lanzar() -> None:
            self._destello_pendiente = False
            self._disparar_brillo()

        self.root.after(int(APARICION_PREVIA_S * 1000), lanzar)

    def _gestionar_brillo(self) -> None:
        if not self.cfg["brillo"] or self.en_horas_extra():
            return
        px = self.px_borde
        modo = self.cfg["brillo_modo"]
        if self._saltos_activos():
            px = self.px_real               # el ciclo cuenta el avance retenido
        if modo == "continuo":
            if 0 <= self._ultimo_px < px:
                self._iniciar_destello()
            self._ultimo_px = px
        elif modo == "pixeles":
            salto = random.randint(self.cfg["brillo_px_min"], self.cfg["brillo_px_max"])
            if self._umbral_px is None:
                self._umbral_px = px + salto
            elif px >= self._umbral_px:
                self._iniciar_destello()
                self._umbral_px = px + salto
        else:
            ahora = time.monotonic()
            espera = random.uniform(self.cfg["brillo_min_min"], self.cfg["brillo_min_max"]) * 60
            if self._proximo_brillo is None:
                self._proximo_brillo = ahora + espera
            elif ahora >= self._proximo_brillo:
                self._iniciar_destello()
                self._proximo_brillo = ahora + espera

    # ----------------------------------------------------------------- lógica
    def _bucle_logica(self) -> None:
        try:
            ahora = self.ahora()
            self._leer_lo_ocupado()
            self._vigilar_silencio()
            self._recargar_preferencias()
            self._actualizar_temas()
            self._vigilar_monitores()
            self._refrescar_panel()
            if self.en_espera:
                self._gestionar_espera(ahora)
                return
            if tiempo.ha_pasado_la_noche(
                self.jornada.inicio.date(), ahora, self._ultima_actividad
            ):
                # El equipo se suspendió con la jornada a medias: la noche no
                # es trabajo. Se cierra la de ayer y empieza un día nuevo. Con
                # Configurar abierto se espera a que se cierre.
                if not self._dialogo_abierto:
                    estado.borrar()
                    self._esperar_dia_nuevo(None)
                return
            self._ultima_actividad = max(
                self._ultima_actividad, ahora - timedelta(seconds=segundos_inactivo())
            )
            if self._llamada:
                self._llamada.recibida()        # con la barra a la vista no hace falta
            self._gestionar_inactividad(ahora)
            self._recalcular()
            self._gestionar_brillo()
            self._gestionar_hitos(ahora)
            self._gestionar_gastos(ahora)
            self._contar_cambio_de_horario()
            self._gestionar_asomo()
            self._comprobar_final()
        finally:
            self.root.after(INTERVALO_LOGICA_MS, self._bucle_logica)

    def _comprobar_final(self) -> None:
        if not self.jornada.completada and self._trabajo_restante() <= 0:
            self._disparar_brillo()             # suelta lo acumulado hasta el final
            self.jornada.completada = True
            self._celebracion_pendiente = True
            self._guardar_estado()
            self._actualizar_icono()
        if self._celebracion_pendiente and not self._dialogo_abierto:
            if self.cfg["no_molestar"] and not self.silenciado and self.pantalla_ocupada():
                return                      # callada no molesta: no hay a qué esperar
            self._celebracion_pendiente = False
            self._celebrar()

    # ----------------------------------------------------------- inactividad
    def _gestionar_inactividad(self, ahora: datetime) -> None:
        if self.jornada.inicio is None:
            return
        inactivo = segundos_inactivo()
        if self._ignorar_inactividad:
            if inactivo < 3:
                self._ignorar_inactividad = False
            return
        if self.jornada.descanso_auto_activo:
            if inactivo < 3:                    # ha vuelto
                contado = self.jornada.acabar_descanso_auto(ahora)
                self._guardar_estado()
                self._actualizar_icono()
                self._actualizar_menu()
                self._avisar(
                    tx("aviso.descanso_contado", tiempo=formatear_corto(contado))
                )
            return

        # En una llamada o viendo algo a pantalla completa no se toca el ratón,
        # pero no es un descanso. Al acabar, la cuenta empieza desde ese momento.
        if inactivo >= INACTIVO_MIRAR_S and self.cfg["inactividad"] and (
            winapi.pantalla_completa(self.cfg["escritorio_remoto"]) or winapi.micro_o_camara_en_uso()
        ):
            self._ocupado_hasta = ahora
        if self._ocupado_hasta is not None:
            inactivo = min(inactivo, max(0.0, (ahora - self._ocupado_hasta).total_seconds()))

        if (
            self.cfg["inactividad"]
            and self.modo == "trabajo"
            and not self.jornada.completada
            and inactivo >= self.cfg["inactividad_min"] * 60
            and self.jornada.empezar_descanso_auto(ahora, inactivo)
        ):
            self._guardar_estado()
            self._actualizar_icono()
            self._actualizar_menu()

    def deshacer_descanso_auto(self) -> None:
        if not self.jornada.descanso_auto:
            return
        if self.jornada.descanso_auto_activo:
            self._ignorar_inactividad = True    # sigue inactivo: no volver a marcarlo
        self.jornada.deshacer_descanso_auto()
        self._guardar_estado()
        self._recalcular()
        self._despertar_render()
        self._actualizar_icono()
        self._actualizar_menu()
        self._confirmar(tx("aviso.descanso_deshecho"))

    def pantalla_ocupada(self) -> bool:
        """Para No molestar. El escritorio remoto, si así se ha elegido, es trabajo normal."""
        return winapi.pantalla_ocupada(self.cfg["escritorio_remoto"])

    # ------------------------------------------------------------------ avisos
    def _avisar(self, texto: str, respetar: bool = True) -> None:
        self.burbujas.encolar(texto, respetar_no_molestar=respetar)

    def _confirmar(self, texto: str) -> None:
        """Lo que se acaba de hacer a mano. Con el panel abierto ya se ve en él."""
        if not self._panel_abierto():
            self._avisar(texto, respetar=False)

    def _avisar_fallo(self, texto: str) -> None:
        """Los fallos no se pierden: en silencio esperan en el panel."""
        def apuntar() -> None:
            if self.silencio.apuntar_fallo(texto):
                self.silencio.guardar()     # si también falla, sigue en memoria
                self._silencio_cambiado()

        self.burbujas.encolar(texto, respetar_no_molestar=False, al_callar=apuntar)

    # --------------------------------------------------------------- silencio
    @property
    def _dia_de_la_jornada(self) -> date | None:
        return self.jornada.inicio.date() if self.jornada.inicio else None

    @property
    def silenciado(self) -> bool:
        """Nada en pantalla salvo la barra y lo que se abra a propósito. Ver puerta.py."""
        return self.silencio.vale(self.ahora(), self._dia_de_la_jornada)

    def alternar_silencio(self) -> None:
        if self.silenciado:
            self._acabar_silencio()
            return
        self.silencio.poner(self.ahora(), self._dia_de_la_jornada)
        self._guardar_silencio()
        self.burbujas.callar()
        self.puerta.callar()
        self._silencio_cambiado()

    def _acabar_silencio(self) -> None:
        """Lo que venció mientras tanto se cuenta junto, no de golpe, y sigue en el panel."""
        self.silencio.quitar()
        self._guardar_silencio()
        lista = [silencio.texto_pendiente(p, self.ahora()) for p in self.silencio.pendientes if p["inicio"]]
        if lista and not self._panel_abierto():
            self._avisar(tx("aviso.tras_silencio", lista=recordatorios.enumerar(lista)))
        self._silencio_cambiado()

    def _vigilar_silencio(self) -> None:
        """Se quita solo al día siguiente, en cuanto hay alguien delante para verlo."""
        if self.silencio.leer_si_estaba_ocupado():
            self._guardar_silencio()
            self._silencio_cambiado()
        # Otro programa lo tenía cogido al guardar. Un solo intento: es cada segundo
        if self.silencio.sin_guardar and self.silencio.guardar(intentos=1):
            self.comprobar_guardado(True)
        if self.silencio.dia and not self.silenciado:
            if segundos_inactivo() < 3 and not winapi.sesion_bloqueada():
                self._acabar_silencio()

    def _guardar_silencio(self) -> None:
        self.comprobar_guardado(self.silencio.guardar())

    def _silencio_cambiado(self) -> None:
        self._actualizar_icono()
        self._actualizar_menu()
        self._refrescar_panel()

    def apuntar_citas(self, citas: list[recordatorios.Cita]) -> None:
        """Recordatorios que han vencido en silencio: esperan en el panel hasta que se ven."""
        if any([self.silencio.apuntar_cita(c) for c in citas]):
            self._guardar_silencio()
            self._silencio_cambiado()

    def dar_por_vistos(self, claves) -> None:
        if self.silencio.dar_por_vistos(claves):
            self._guardar_silencio()
            self._silencio_cambiado()

    # ------------------------------------------------------------------- panel
    def _crear_panel(self) -> Panel | None:
        """Sin panel, la bandeja saca el menú de Windows: BarraJ arranca igual."""
        try:
            panel = Panel(self)
        except Exception:
            self.root.report_callback_exception(*sys.exc_info())
            return None
        self.root.after(PREPARAR_PANEL_MS, panel.preparar)
        return panel

    def _panel_abierto(self) -> bool:
        return self.panel is not None and self.panel.abierto

    def _refrescar_panel(self) -> None:
        if self.panel:
            self.panel.refrescar()

    def _formatear_mensaje(self, mensaje: str) -> str:
        variantes = [v.strip() for v in mensaje.split("|") if v.strip()]
        texto = random.choice(variantes) if variantes else ""
        if self.jornada.inicio is not None:
            for clave, valor in self.jornada.datos(self.ahora(), self.objetivo).items():
                texto = texto.replace("{" + clave + "}", valor)
        return texto

    def _hito_cumplido(self, hito: dict) -> bool:
        return tiempo.hito_cumplido(hito, self.jornada.trabajado(self.ahora()), self.objetivo)

    def _sincronizar_hitos(self) -> None:
        """Marca como vistos, sin avisar, los hitos que ya habían pasado."""
        if self.jornada.inicio is None:
            return
        for hito in self.cfg["hitos"]:
            if self._hito_cumplido(hito):
                self.jornada.hitos_disparados.add(clave_hito(hito))

    def _gestionar_hitos(self, ahora: datetime) -> None:
        cambios = False
        for hito in self.cfg["hitos"]:
            clave = clave_hito(hito)
            if clave in self.jornada.hitos_disparados or not self._hito_cumplido(hito):
                continue
            self.jornada.hitos_disparados.add(clave)
            cambios = True
            if self.cfg["avisos"]:          # en silencio, el destello sí: es de la barra
                self._avisar(self._formatear_mensaje(hito["mensaje"]))
                self.root.after(300, self._iniciar_destello)

        auto_activo = self.jornada.descanso_auto_activo
        if self.cfg["descanso_largo"] and self.modo == "descanso" and not auto_activo:
            desde = self.jornada.tramos[-1][0]
            clave = desde.isoformat()
            if (
                clave not in self.jornada.descansos_avisados
                and (ahora - desde).total_seconds() >= self.cfg["descanso_largo_min"] * 60
            ):
                self.jornada.descansos_avisados.add(clave)
                cambios = True
                self._avisar(self._formatear_mensaje(self.cfg["descanso_largo_msg"]))
        if cambios:
            self._guardar_estado()

    # ------------------------------------------------------------ diagnóstico
    def _diagnostico(self, evento: str, datos: dict) -> None:
        """Si existe diagnostico.on, añade una línea JSON a diagnostico.log."""
        if not self.diagnostico_activo:
            return
        try:
            linea = {"hora": self.ahora().isoformat(timespec="seconds"),
                     "version": VERSION, "evento": evento, **datos}
            with open(rutas.diagnostico_log(), "a", encoding="utf-8") as f:
                f.write(json.dumps(linea, ensure_ascii=False) + "\n")
        except OSError:
            pass

    def diagnostico_burbuja(self, burbuja: "Burbuja") -> None:
        if not self.diagnostico_activo or not burbuja.existe():
            return
        datos = {
            "dpi_modo": winapi.MODO_DPI,
            "modo_aviso": burbuja.modo,
            "monitores": [m._asdict() for m in self.elegidos],
            "barra_ancho": self.ancho,
            "px_borde": self.px_borde,
            "px_real": self.px_real,
            "punta_calculada": list(self.punta_en_pantalla()),
            "cursor": list(posicion_cursor()),
            "punta_colita": list(burbuja.punta_pantalla),
        }
        franja = self.franjas[self._punta()[0]] if self.franjas else None
        if franja:
            datos["barra_pedida"] = [franja.x, franja.base_y - franja.alto, franja.ancho, franja.alto]
            datos["barra_real"] = rect_ventana(franja.hwnd)
            datos["barra_dpi"] = dpi_ventana(franja.hwnd)
        datos["burbuja_real"] = rect_ventana(burbuja.hwnd)
        datos["burbuja_pedida"] = burbuja.geom
        self._diagnostico("burbuja", datos)

    def diagnostico_panel(self, panel: Panel) -> None:
        if self.diagnostico_activo:
            self._diagnostico("panel", panel.datos())

    # ---------------------------------------------------------------- tooltip
    def _construir_tooltip(self) -> None:
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.overrideredirect(True)
        self.tooltip.attributes("-topmost", True)
        self.etiqueta = tk.Label(self.tooltip, text="", font=FUENTE, padx=8, pady=4)
        self.etiqueta.pack()
        self._estilizar_tooltip()
        self.tooltip.update_idletasks()
        aplicar_estilos(hwnd_de(self.tooltip), click_through=True)
        self.tooltip.withdraw()
        self.tooltip_visible = False

    def _estilizar_tooltip(self) -> None:
        t = TEMAS[self.tema_ui]
        self.etiqueta.configure(bg=t["tooltip_fondo"], fg=t["tooltip_texto"])

    def _texto_tooltip(self) -> str:
        texto = self.jornada.texto_tooltip(self.ahora(), self.objetivo, self.silenciado)
        if self.cuentas.activo and self.cuentas.estado["periodo"]:
            pagando = self.cuentas.ahora_pagando()
            if pagando:
                texto += "\n" + gastos.texto_pagando(pagando)
            if self.cuentas.deficit():
                texto += tx("tooltip.deficit")
        for cita in self._recordatorios_a_la_vista():
            texto += "\n" + recordatorios.texto_marca(cita)
        return texto

    def _recordatorios_a_la_vista(self) -> list[recordatorios.Cita]:
        """Los de las marcas que hay bajo el cursor o, si no hay ninguna, el siguiente."""
        x, y = posicion_cursor()
        for i, franja in enumerate(self.franjas):
            if franja.contiene(x, y, ZONA_DETECCION):
                parte = self.ancho / len(self.franjas)
                aqui = (i + (x - franja.x) / franja.ancho) * parte
                margen = CERCA_MARCA * franja.monitor.escala * parte / franja.ancho
                cerca = [c for px, c in self.marcas_recordatorio if abs(px - aqui) <= margen]
                if cerca:
                    return cerca
        ahora = self.ahora()
        futuras = [c for _, c in self.marcas_recordatorio if c.inicio > ahora]
        return [min(futuras, key=lambda c: c.inicio)] if futuras else []

    def _resumen_jornada(self) -> str:
        return self.jornada.resumen(self.ahora())

    # ------------------------------------------------------------------ hover
    def _bucle_hover(self) -> None:
        try:
            if self.en_espera:
                return
            x, y = posicion_cursor()
            ahora = time.monotonic()
            self._seguir_raton(x, y, ahora)
            franja = next((f for f in self.franjas if f.contiene(x, y, ZONA_DETECCION)), None)
            en_zona = franja is not None
            if self.cfg["visibilidad"] in ("auto", "asomar", "salto"):
                self._gestionar_revelado(en_zona, ahora)

            mostrar_tooltip = en_zona and self.altura_visible > 0
            if mostrar_tooltip:
                self.etiqueta.configure(text=self._texto_tooltip())
                if not self.tooltip_visible:
                    self.tooltip.deiconify()
                    self.tooltip_visible = True
            elif self.tooltip_visible:
                self.tooltip.withdraw()
                self.tooltip_visible = False

            if self.tooltip_visible:
                self.tooltip.update_idletasks()
                ancho_tt = self.tooltip.winfo_width()
                alto_tt = self.tooltip.winfo_height()
                px = min(max(franja.x, x - ancho_tt // 2), franja.x + franja.ancho - ancho_tt)
                py = franja.base_y - franja.alto - alto_tt - 6
                self.tooltip.geometry(f"+{px}+{py}")
                forzar_topmost(hwnd_de(self.tooltip))
        finally:
            self.root.after(INTERVALO_HOVER_MS, self._bucle_hover)

    def _gestionar_revelado(self, en_zona: bool, ahora: float) -> None:
        forzado = ahora < self.forzar_hasta
        if forzado and not en_zona:
            self.desde_cuando_encima = None
            self.ocultar_a_partir_de = None
            self._venia_forzada = True
            if self.altura_visible < self.altura and self.animacion_id is None:
                self._animar_altura(self.altura)
            return

        if en_zona:
            self._venia_forzada = False
            self.ocultar_a_partir_de = None
            if self.desde_cuando_encima is None:
                self.desde_cuando_encima = ahora
            elif (
                ahora - self.desde_cuando_encima >= SEGUNDOS_ESPERA
                and self.altura_visible < self.altura
                and self.animacion_id is None
            ):
                self._animar_altura(self.altura)
            return

        self.desde_cuando_encima = None
        if self.altura_visible == 0:
            self._venia_forzada = False
            return
        if self.ocultar_a_partir_de is None:
            # Tras asomar, se esconde enseguida; tras pasar el ratón, espera.
            espera = 0.0 if self._venia_forzada else SEGUNDOS_PERMANENCIA
            self.ocultar_a_partir_de = ahora + espera
            self._venia_forzada = False
        elif ahora >= self.ocultar_a_partir_de and self.animacion_id is None:
            self.ocultar_a_partir_de = None
            self._animar_altura(0)

    def _bucle_topmost(self) -> None:
        # Con un menú contextual abierto (p. ej. el de la bandeja) no se toca
        # el orden: si no, la barra se le pondría encima y lo taparía.
        if menu_contextual_abierto():
            self.root.after(INTERVALO_TOPMOST_MS, self._bucle_topmost)
            return
        try:
            for franja in self.franjas:
                franja.asegurar_encima()
        except tk.TclError:
            return
        self.root.after(INTERVALO_TOPMOST_MS, self._bucle_topmost)

    # ------------------------------------------------------------------ final
    def lanzar_celebracion(self, cfg: dict, al_terminar, a_proposito: bool = False) -> None:
        """`al_terminar` se llama siempre una vez, también si la celebración está callada."""
        tipo = cfg["celebracion"]
        segundos = cfg["segundos_celebracion"]
        pantalla = self.monitor_punta().limites

        def emojis(cuales: list[str] | None = None):
            return CelebracionEmojis(self.root, pantalla, segundos, al_terminar, cuales)

        ventanas = {
            "emojis": emojis,
            "emojis_propios": lambda: emojis(separar_emojis(cfg["emojis_propios"])),
            "imagen": lambda: CelebracionImagen(
                self.root, pantalla, segundos, al_terminar, cfg["imagen_ruta"]),
            "texto": lambda: CelebracionTexto(
                self.root, pantalla, segundos, al_terminar, cfg["texto_celebracion"],
                self._resumen_jornada(), self.tema_ui),
        }
        if tipo in ventanas:
            try:
                ventana = self.puerta.ensenar(ventanas[tipo], a_proposito)
            except Exception:
                ventana = self.puerta.ensenar(emojis, a_proposito)
            if ventana:
                return
        elif tipo == "minimalista" and (a_proposito or not self.silenciado):
            texto = cfg["texto_celebracion"].strip() or tx("fabrica.celebracion")
            self.burbujas.encolar(
                f"{texto}\n{self._resumen_jornada()}",
                segundos=max(4, min(segundos, 10)),
                urgente=True, respetar_no_molestar=False, a_proposito=a_proposito,
            )
            self.root.after(int(segundos * 1000), al_terminar)
            return
        self.root.after(500, al_terminar)

    def _celebrar(self) -> None:
        try:
            self.tooltip.withdraw()
            self.tooltip_visible = False
        except tk.TclError:
            pass

        def al_terminar() -> None:
            if self.en_espera or not self.jornada.completada:
                return                      # se suspendió, o se ha alargado, en plena celebración
            if self.cfg["al_completar"] == "cerrar":
                if not (inicio_windows.activado() or self.avisador.quedan() or self.silencio.pendientes
                        or self.burbujas.por_ver()):
                    self.terminar()         # con algún aviso pendiente o por ver, espera en la bandeja
                self.jornada.cerrada = True
                self._guardar_estado()
                self._esperar_dia_nuevo(self.ahora().date())
            else:
                self._recalcular()
                self._despertar_render()
                self._actualizar_icono()

        self.lanzar_celebracion(self.cfg, al_terminar)

    # --------------------------------------------------------------- bandeja
    def _actualizar_icono(self) -> None:
        if self.bandeja:
            self.bandeja.actualizar_icono()

    def _actualizar_menu(self) -> None:
        if self.bandeja:
            self.bandeja.actualizar_menu()

    def alternar_modo(self) -> None:
        if self.en_espera:
            return
        self.jornada.alternar_modo(self.ahora())
        self._guardar_estado()
        self._recalcular()
        self._despertar_render()
        self._actualizar_icono()
        self._actualizar_menu()

    def terminar(self) -> None:
        self._cerrar_dia_de_cuentas()
        if self.silencio.sin_guardar:
            self.silencio.guardar()
        estado.borrar()
        if self.bandeja:
            self.bandeja.parar()
        try:
            self.root.destroy()
        except tk.TclError:
            pass
        os._exit(0)

    def ejecutar(self) -> None:
        self.root.mainloop()
