"""El panel de la bandeja: qué enseña, dónde sale, y que nunca falte forma de cerrar BarraJ."""

import colorsys
import itertools
import random
import time
import unittest
from datetime import datetime, timedelta
from types import SimpleNamespace
from unittest import mock

from PIL import Image

from barraj import config, recordatorios as rec, rutas, temas
from barraj.color import contraste
from barraj.contenido import PENDIENTES_MAX, contenido
from barraj.estado import Jornada
from barraj.horario import otra_duracion
from barraj.monitores import Monitor, colocar_junto
from barraj.recordatorios import NoEntendido, leer_rapido
from barraj.silencio import Silencio
from barraj.textos import tx
from tests.test_estado import ConCarpeta, ocupado

try:                                    # pystray y el panel necesitan un escritorio
    import tkinter as tk
    from barraj import bandeja, panel
except Exception:
    bandeja = panel = None


def h(hora: int, minuto: int = 0, segundo: int = 0, dia: int = 11) -> datetime:
    return datetime(2026, 3, dia, hora, minuto, segundo)


class Contenido(unittest.TestCase):
    def app(self, ahora: datetime, jornada: bool = True, **cambios) -> SimpleNamespace:
        j = Jornada(duracion_min=480)
        if jornada:
            j.fijar_inicio(h(9))
        return SimpleNamespace(**{
            "ahora": lambda: ahora, "silencio": Silencio(), "silenciado": False, "ajustes_abiertos": False,
            "en_espera": not jornada, "jornada": j, "objetivo": 480 * 60, "duracion_min": 480,
            "preferencias": config.config_por_defecto(), **cambios})

    def test_trabajando(self):
        c = contenido(self.app(h(11)))
        self.assertEqual((c.titulo, c.detalle), ("Llevas 2 h de 8 h", "Trabajando · sales a las 17:00"))
        self.assertTrue(c.barra and c.colores)
        self.assertEqual((c.duracion, c.menos, c.mas), ("8:00", 450, 510))
        self.assertFalse(c.empezar or c.deshacer or c.pendientes)
        self.assertIsNone(c.favorito)

    def test_en_descanso_la_salida_va_corriendose(self):
        app = self.app(h(11, 20))
        app.jornada.alternar_modo(h(11))
        self.assertEqual(contenido(app).detalle, "En descanso, 20 min · sales a las 17:20")

    def test_horas_de_mas(self):
        app = self.app(h(17, 45))
        app.jornada.completada = True
        c = contenido(app)
        self.assertEqual(c.detalle, "Jornada completada · 45 min de más")
        self.assertIsNone(c.menos)

    def test_en_espera_solo_lo_que_tiene_sentido(self):
        c = contenido(self.app(h(8), jornada=False))
        self.assertTrue(c.empezar)
        self.assertFalse(c.barra or c.colores or c.duracion or c.deshacer)

    def test_con_configurar_abierto_no_se_cambia_lo_mismo_en_dos_sitios(self):
        c = contenido(self.app(h(11), ajustes_abiertos=True))
        self.assertTrue(c.barra)
        self.assertFalse(c.colores or c.duracion or c.menos or c.mas)
        self.assertFalse(contenido(self.app(h(8), jornada=False, ajustes_abiertos=True)).empezar)

    def test_la_estrella_solo_con_colores_al_azar(self):
        app = self.app(h(11))
        app.jornada.azar = {"receta": {"n": 1}}
        self.assertIs(contenido(app).favorito, False)
        app.preferencias["favoritos"] = [{"n": 1}]
        self.assertIs(contenido(app).favorito, True)

    def test_los_pendientes_que_no_caben_se_cuentan(self):
        app = self.app(h(14), silenciado=True)
        app.silencio.pendientes = [
            {"clave": str(i), "texto": f"Tarea {i}", "inicio": h(11, i)} for i in range(PENDIENTES_MAX + 2)]
        c = contenido(app)
        self.assertEqual((len(c.pendientes), c.quedan), (PENDIENTES_MAX, 2))
        self.assertEqual(c.pendientes[0], ("0", "11:00 Tarea 0"))
        c = contenido(app, 1)
        self.assertEqual((len(c.pendientes), c.quedan), (1, PENDIENTES_MAX + 1))


class HoyTrabajo(unittest.TestCase):
    def test_de_media_en_media_hora(self):
        self.assertEqual([otra_duracion(480, s, 0) for s in (1, -1)], [510, 450])
        self.assertEqual([otra_duracion(465, s, 0) for s in (1, -1)], [480, 450])     # a la media en punto

    def test_nunca_acaba_la_jornada_ni_se_pasa_del_dia(self):
        self.assertIsNone(otra_duracion(480, -1, 450))
        self.assertEqual(otra_duracion(480, -1, 449.9), 450)
        self.assertIsNone(otra_duracion(30, -1, 0))
        self.assertIsNone(otra_duracion(24 * 60, 1, 0))
        self.assertEqual(otra_duracion(23 * 60 + 45, 1, 0), 24 * 60)


class Colocacion(unittest.TestCase):
    TAMANO, HUECO = (344, 400), 12

    def colocar(self, ancla, trabajo, suelo=0):
        x, y = colocar_junto(ancla, self.TAMANO, trabajo, self.HUECO, suelo)
        self.assertGreaterEqual(x, trabajo[0] + self.HUECO)
        self.assertGreaterEqual(y, trabajo[1] + self.HUECO)
        self.assertLessEqual(x + self.TAMANO[0], trabajo[2] - self.HUECO)
        self.assertLessEqual(y + self.TAMANO[1], trabajo[3] - suelo - self.HUECO)
        return x, y

    def test_la_barra_de_tareas_en_los_cuatro_lados(self):
        for ancla, trabajo, esperado in (
            ((1700, 1040, 1724, 1064), (0, 0, 1920, 1032), (1540, 620)),        # abajo
            ((1700, 10, 1724, 34), (0, 48, 1920, 1080), (1540, 60)),            # arriba
            ((10, 1000, 34, 1024), (62, 0, 1920, 1080), (74, 668)),             # izquierda
            ((1880, 1000, 1904, 1024), (0, 0, 1858, 1080), (1502, 668)),        # derecha
        ):
            self.assertEqual(self.colocar(ancla, trabajo), esperado)

    def test_en_las_cuatro_esquinas_no_se_sale(self):
        trabajo = (-1920, 200, 0, 1232)                                         # un monitor a la izquierda
        for x in (-1920, -24):
            for y in (200, 1240):
                self.colocar((x, y, x + 24, y + 24), trabajo)

    def test_desde_el_desplegable_de_iconos_ocultos(self):
        # El icono está dentro del área de trabajo: encima de él, sin taparlo
        self.assertEqual(self.colocar((1700, 960, 1724, 984), (0, 0, 1920, 1032))[1], 960 - 12 - 400)
        # Si encima no cabe, debajo
        self.assertEqual(self.colocar((1700, 100, 1724, 124), (0, 0, 1920, 1032))[1], 136)

    def test_si_no_cabe_se_ve_lo_de_abajo(self):
        self.assertEqual(colocar_junto((900, 310, 924, 334), self.TAMANO, (0, 0, 1000, 300), 12)[1], 300 - 12 - 400)

    def test_no_tapa_la_barra(self):
        self.assertEqual(self.colocar((1700, 1040, 1724, 1064), (0, 0, 1920, 1032), suelo=8)[1], 612)


class Rapido(unittest.TestCase):
    AHORA = h(11, 15, 20)

    def leer(self, texto: str) -> tuple:
        r = leer_rapido(texto, self.AHORA)
        return f"{r['fecha'][-2:]} {r['hora']}", r["nombre"]

    def test_a_una_hora(self):
        for texto in ("13:00 Reunión", "13.00 Reunión", "a las 13:00 Reunión", " 13:00   Reunión ", "13:00h Reunión",
                      "13:00: Reunión", "13:00 - Reunión"):
            self.assertEqual(self.leer(texto), ("11 13:00", "Reunión"), texto)
        self.assertEqual(self.leer("9:05 Pan"), ("12 09:05", "Pan"))            # ya ha pasado: mañana
        self.assertEqual(self.leer("11:15 Pan"), ("12 11:15", "Pan"))

    def test_dentro_de_un_rato(self):
        for texto, hora in (
            ("20m Llamar", "11:35"), ("20 min Llamar", "11:35"), ("en 20 minutos Llamar", "11:35"),
            ("2h Llamar", "13:15"), ("1h30 Llamar", "12:45"), ("1 h 30 min Llamar", "12:45"), ("1h30m Llamar", "12:45"),
        ):
            self.assertEqual(self.leer(texto), (f"11 {hora}", "Llamar"), texto)
        self.assertEqual(leer_rapido("90m Pan", h(23))["fecha"], "2026-03-12")

    def test_lo_que_no_se_entiende_lo_dice(self):
        for texto, dice in (
            ("", "No lo entiendo"), ("Reunión", "No lo entiendo"), ("Reunión 13:00", "No lo entiendo"),
            ("15h Reunión", "No lo entiendo"), ("13 Reunión", "No lo entiendo"), ("0m Pan", "No lo entiendo"),
            ("20mañana", "No lo entiendo"), ("99999m Pan", "No lo entiendo"),
            ("25:00 Reunión", "no es una hora"), ("13:75 Reunión", "no es una hora"),
            ("13:00 mañana Dentista", "solo entiendo la hora"), ("8:00 pm Cena", "solo entiendo la hora"),
            ("8:00 p. m. Cena", "solo entiendo la hora"), ("1 h y media Pan", "solo entiendo la hora"),
            ("5:00 de la tarde Pan", "solo entiendo la hora"), ("13:00 el lunes Pan", "solo entiendo la hora"),
            ("13:00", "Falta"), ("20m  ", "Falta"), ("13:00 " + "a" * (rec.NOMBRE_MAX + 1), "largo"),
        ):
            with self.assertRaises(NoEntendido, msg=texto) as error:
                leer_rapido(texto, self.AHORA)
            self.assertIn(dice, str(error.exception), texto)

    def test_el_nombre_no_se_confunde_con_la_hora(self):
        self.assertEqual(self.leer("13:00 2 cafés")[1], "2 cafés")
        self.assertEqual(self.leer("20m 13:00 Reunión")[1], "13:00 Reunión")
        self.assertEqual(self.leer("2h 5 cafés"), ("11 13:15", "5 cafés"))
        for nombre in ("Hoyos", "Pmbok", "De la Fuente", "Y si llamo", "Amparo", "Menos café", "Lunestas"):
            self.assertEqual(self.leer(f"13:00 {nombre}")[1], nombre)

    def test_siempre_avisa(self):
        """Con cualquier rato, algún aviso queda por delante y sale a tiempo."""
        for minutos in range(1, 40):
            r = leer_rapido(f"{minutos}m Pan", self.AHORA)
            a = rec.Agenda({"recordatorios": [r]}, {"mirado": self.AHORA.isoformat()})
            self.assertEqual(a.datos["recordatorios"], [r])
            salen, ahora = [], self.AHORA
            while ahora < h(12, 5):
                ahora += timedelta(seconds=1)
                salen += a.avanzar(ahora)[0]
            self.assertTrue(salen, minutos)


class Anadir(ConCarpeta):
    def test_se_suma_a_los_que_hay_y_queda_guardado(self):
        rec.escribir_json(rutas.recordatorios(), {"recordatorios": [{"id": "r", "nombre": "Uno", "hora": "13:00", "repite": "diario"}]})
        a = rec.AgendaGuardada()
        self.assertTrue(a.anadir(leer_rapido("20m Dos", h(11))))
        self.assertEqual([r["nombre"] for r in rec.AgendaGuardada().datos["recordatorios"]], ["Uno", "Dos"])

    def test_si_no_se_puede_guardar_queda_como_estaba(self):
        a = rec.AgendaGuardada()
        with mock.patch.object(a, "guardar_datos", return_value=False):
            self.assertFalse(a.anadir(leer_rapido("20m Dos", h(11))))
        self.assertEqual(a.datos["recordatorios"], [])

    def test_sin_haber_leido_los_que_hay_no_se_pisan(self):
        rec.escribir_json(rutas.recordatorios(), {"recordatorios": [{"id": "r", "nombre": "Uno", "hora": "13:00", "repite": "diario"}]})
        with ocupado(rutas.recordatorios()):
            a = rec.AgendaGuardada()
            self.assertFalse(a.anadir(leer_rapido("20m Dos", h(11))))
        a.recargar(h(11))
        self.assertEqual([r["nombre"] for r in a.datos["recordatorios"]], ["Uno"])


class Contraste(unittest.TestCase):
    """Todo lo que se lee en el panel, en cualquier tema."""

    def comprobar(self, nombre: str) -> None:
        t = temas.TEMAS[nombre]
        for letra, *fondos in (
            ("texto", "fondo", "boton", "boton_activo", "superficie"), ("texto_tenue", "fondo", "superficie"),
            ("error", "fondo"), ("acento_texto", "acento"),
        ):
            for fondo in fondos:
                self.assertGreaterEqual(contraste(t[letra], t[fondo]), 4.5, f"{nombre}: {letra} sobre {fondo}")
        self.assertGreaterEqual(contraste(t["acento"], t["fondo"]), 3, f"{nombre}: el foco")
        if panel:
            for fondo in panel.Panel._acentos(SimpleNamespace(_t=t)):
                self.assertGreaterEqual(contraste(t["acento_texto"], fondo), 4.5, f"{nombre}: {fondo}")

    def test_los_temas_incluidos(self):
        for nombre in temas.TEMAS:
            if nombre != "propio":
                self.comprobar(nombre)

    def test_mi_tema_con_cualquier_semilla(self):
        azar = random.Random(4)
        antes = temas.TEMAS.get("propio")
        self.addCleanup(lambda: temas.TEMAS.__setitem__("propio", antes) if antes else temas.TEMAS.pop("propio", None))
        for _ in range(300):
            color = lambda v: "#" + "".join(
                f"{round(c * 255):02x}" for c in colorsys.hsv_to_rgb(azar.random(), azar.random(), v))
            temas.usar_tema_propio({"base": azar.choice(("claro", "oscuro")),
                                    "tinte": color(azar.random()), "acento": color(azar.random())})
            self.comprobar("propio")


@unittest.skipIf(panel is None, "necesita un escritorio")
class PantallasBajas(unittest.TestCase):
    """Terminar y su confirmación, siempre a la vista."""

    def setUp(self):
        try:
            self.root = tk.Tk()
        except tk.TclError:
            self.skipTest("no hay pantalla")
        self.root.withdraw()
        self.addCleanup(self.root.destroy)
        self.app = Contenido.app(self, h(14), root=self.root, tema_ui="oscuro", altura=8, bandeja=None,
                                 **dict.fromkeys(("alternar_silencio", "tirar_dado", "deshacer_descanso_auto")))
        self.panel = panel.Panel(self.app)
        self.panel._mini_barra = lambda: Image.new("RGB", (100, self.panel._px(panel.MINI_ALTO)))

    def test_terminar_se_ve(self):
        auto = ((h(10), "descanso"), 0)
        for ancho, alto, escala in ((1366, 768, 1), (1366, 768, 1.25), (1366, 768, 1.5), (1920, 1080, 1.5),
                                    (1920, 1080, 1.75), (1920, 1080, 2)):
            tareas = alto - round(48 * escala)
            self.panel._monitor = Monitor("1", (0, 0, ancho, alto), (0, 0, ancho, tareas), round(96 * escala), True)
            self.panel._ancla = (ancho - 300, tareas + 10, ancho - 276, tareas + 34)
            for pendientes, descanso, mensaje, confirmar in itertools.product((0, 1, 7), (None, auto), (False, True), (False, True)):
                self.app.silencio.pendientes = [
                    {"clave": str(i), "texto": "Reunión " + "larga " * 8, "inicio": h(11, i)} for i in range(pendientes)]
                self.app.jornada.descanso_auto = descanso
                self.panel._mensaje = (tx("rapido.no_entiendo"), True) if mensaje else ("", False)
                self.panel._confirmar_desde = 0.0 if confirmar else None
                self.panel._dibujar()
                for boton in ("cancelar", "confirmar") if confirmar else ("terminar",):
                    _, arriba, _, abajo = self.panel._zonas[boton].rect
                    with self.subTest(pantalla=(ancho, alto, escala), pendientes=pendientes, boton=boton):
                        self.assertGreaterEqual(self.panel.rect[1] + arriba, 0)
                        self.assertLessEqual(self.panel.rect[1] + abajo, tareas)


@unittest.skipIf(bandeja is None, "necesita pystray y un escritorio")
class ClicDerecho(unittest.TestCase):
    """El panel o el menú de Windows: uno de los dos, siempre, y solo uno."""

    def setUp(self):
        self.b = bandeja.Bandeja.__new__(bandeja.Bandeja)
        self.tk, self.nativo, self.abierto = [], [], []
        self.panel = SimpleNamespace(fallido=False, alternar=lambda: self.abierto.append(1) or True, clic_abajo=int)
        self.b.app = SimpleNamespace(panel=self.panel, terminar="terminar")
        self.b._recados = SimpleNamespace(put=self.tk.append)
        self.b._nativo = False
        self.b._mandar = lambda: self.b._al_notificar(0, bandeja.WM_RBUTTONUP)
        self.b._al_notificar_original = lambda w, l: self.nativo.append(l)
        parche = mock.patch.object(bandeja, "ESPERA_PANEL_S", .05)
        parche.start()
        self.addCleanup(parche.stop)

    def clic(self) -> None:
        self.b._al_notificar(0, bandeja.WM_RBUTTONDOWN)
        self.b._al_notificar(0, bandeja.WM_RBUTTONUP)

    def atender(self) -> None:
        while self.tk:
            self.tk.pop(0)()

    def test_abre_el_panel_y_no_el_menu(self):
        self.clic()
        self.atender()
        time.sleep(.1)
        self.assertEqual((self.abierto, self.nativo), ([1], []))

    def test_si_el_panel_falla_sale_el_menu(self):
        self.panel.alternar = lambda: False
        self.clic()
        self.atender()
        self.assertEqual(self.nativo, [bandeja.WM_RBUTTONUP])
        self.panel.fallido = True
        self.clic()
        self.assertEqual(self.nativo, [bandeja.WM_RBUTTONUP] * 2)

    def test_si_el_panel_no_se_ha_podido_crear_sale_el_menu(self):
        self.b.app.panel = None
        self.clic()
        self.assertEqual((self.nativo, self.tk), ([bandeja.WM_RBUTTONDOWN, bandeja.WM_RBUTTONUP], []))

    def test_si_tk_no_contesta_sale_el_menu_y_el_panel_ya_no(self):
        self.clic()
        time.sleep(.15)
        self.assertEqual(self.nativo, [bandeja.WM_RBUTTONUP])
        self.atender()
        self.assertEqual(self.abierto, [])

    def test_el_izquierdo_va_directo(self):
        self.b._al_notificar(0, 0x0202)
        self.assertEqual((self.nativo, self.tk), ([0x0202], []))

    def test_con_otra_version_de_pystray_se_queda_el_menu(self):
        self.b.icono = SimpleNamespace()
        self.b._interceptar()               # no falla

    def test_terminar_aunque_tk_no_conteste(self):
        with mock.patch.object(bandeja, "ESPERA_CIERRE_S", .05), mock.patch.object(bandeja.os, "_exit") as salir:
            self.b._terminar()
            self.assertEqual(self.tk, ["terminar"])
            time.sleep(.15)
        salir.assert_called_once()


if __name__ == "__main__":
    unittest.main()
