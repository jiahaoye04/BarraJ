"""Silenciar: hasta cuándo dura, qué calla y dónde queda lo que no se ha visto."""

import ast
import glob
import json
import os
import unittest
from datetime import date, datetime, timedelta
from types import SimpleNamespace
from unittest import mock

from barraj import config, recordatorios, rutas, silencio
from barraj.estado import Jornada
from barraj.puerta import Puerta
from barraj.recordatorios import Cita
from barraj.silencio import Silencio, SilencioGuardado, texto_pendiente
from tests.test_estado import ConCarpeta, ocupado

try:                                    # la barra entera importa winapi, que es de Windows
    from barraj import avisador, barra, burbujas
except ImportError:
    barra = None

DIA = date(2026, 3, 11)                 # miércoles
SIGUIENTE = DIA + timedelta(days=1)


def h(hora: int, minuto: int = 0, dia: int = 11) -> datetime:
    return datetime(2026, 3, dia, hora, minuto)


REUNION = Cita("r", "Reunión", h(13))


class HastaCuando(unittest.TestCase):
    def silenciado(self, cuando: datetime, jornada: date | None = None) -> Silencio:
        s = Silencio()
        s.poner(cuando, jornada)
        return s

    def test_en_jornada_y_en_espera_hasta_manana(self):
        for jornada in (DIA, None):
            s = self.silenciado(h(10), jornada)
            self.assertTrue(s.vale(h(23, 59), None))            # aunque la jornada haya acabado
            self.assertTrue(s.vale(h(4, 59, 12), None))         # quien sigue despierto, sigue en su día
            self.assertFalse(s.vale(h(5, 0, 12), None))
            self.assertFalse(s.vale(h(9, 0, 12), SIGUIENTE))

    def test_una_jornada_de_noche_no_se_corta(self):
        s = self.silenciado(h(23), DIA)
        self.assertTrue(s.vale(h(6, 30, 12), DIA))
        self.assertFalse(s.vale(h(6, 30, 12), None))            # al acabarla, sí

    def test_de_madrugada(self):
        self.assertTrue(self.silenciado(h(2)).vale(h(4), None))
        s = self.silenciado(h(4, 30), DIA)                      # una jornada que empieza antes de las 5
        self.assertTrue(s.vale(h(4, 40), None))
        self.assertTrue(s.vale(h(12), None))

    def test_con_el_reloj_mal_puesto_no_se_queda_para_siempre(self):
        s = self.silenciado(datetime(2031, 1, 1, 10))
        self.assertFalse(s.vale(h(10), None))

    def test_quitarlo(self):
        s = self.silenciado(h(10))
        s.quitar()
        self.assertFalse(s.vale(h(10), None))


class Pendientes(unittest.TestCase):
    def test_un_recordatorio_con_varias_antelaciones_es_uno(self):
        s = Silencio()
        self.assertEqual([s.apuntar_cita(REUNION), s.apuntar_cita(REUNION)], [True, False])
        self.assertTrue(s.apuntar_cita(REUNION._replace(inicio=h(13, 0, 12))))
        self.assertEqual([texto_pendiente(p, h(14, 0, 12)) for p in s.pendientes],
                         ["ayer, 13:00 Reunión", "13:00 Reunión"])

    def test_dar_por_vistos_solo_los_que_se_han_visto(self):
        s = Silencio()
        s.apuntar_cita(REUNION)
        s.apuntar_fallo("No he podido guardar")
        self.assertTrue(s.dar_por_vistos([REUNION.clave]))
        self.assertFalse(s.dar_por_vistos([REUNION.clave]))
        self.assertEqual([p["texto"] for p in s.pendientes], ["No he podido guardar"])


class Fichero(ConCarpeta):
    def escribir(self, nombre: str, datos) -> None:
        os.makedirs(self.carpeta, exist_ok=True)
        with open(os.path.join(self.carpeta, nombre), "w", encoding="utf-8") as f:
            json.dump(datos, f)

    def test_reiniciar_no_lo_quita_ni_pierde_nada(self):
        s = SilencioGuardado()
        s.poner(h(10), None)
        s.apuntar_cita(REUNION)
        s.apuntar_fallo("No he podido guardar")
        self.assertTrue(s.guardar())
        otro = SilencioGuardado()
        self.assertEqual((otro.dia, otro.pendientes), (DIA, s.pendientes))

    def test_el_silenciado_de_la_41_se_convierte(self):
        for valor, esperado in ((True, DIA), (False, None), ("sí", None)):
            self.escribir("estado.json", {"inicio": h(9).isoformat(), "silenciado": valor})
            self.assertEqual(SilencioGuardado().dia, esperado)
            self.assertEqual(os.path.exists(rutas.silencio()), valor is True)
            if valor is True:           # ya no depende de estado.json, que se reescribe sin ello
                os.remove(rutas.estado())
                self.assertEqual(SilencioGuardado().dia, DIA)
                os.remove(rutas.silencio())

    def test_quitado_no_vuelve_por_un_estado_antiguo(self):
        self.escribir("estado.json", {"inicio": h(9).isoformat(), "silenciado": True})
        s = SilencioGuardado()
        s.quitar()
        s.guardar()
        self.assertIsNone(SilencioGuardado().dia)

    def test_ficheros_rotos(self):
        self.escribir("estado.json", {"silenciado": True})
        self.assertIsNone(SilencioGuardado().dia)
        bueno = {"clave": "a", "texto": "Pan", "inicio": None}
        self.escribir("silencio.json", {"dia": "mañana", "pendientes": [
            3, {}, {"clave": "x", "texto": "y", "inicio": "z"}, bueno]})
        s = SilencioGuardado()
        self.assertEqual((s.dia, s.pendientes), (None, [bueno]))

    def test_ocupado_al_arrancar_se_lee_despues_y_se_junta(self):
        self.escribir("silencio.json", {"dia": DIA.isoformat(), "pendientes": [
            {"clave": REUNION.clave, "texto": "Reunión", "inicio": h(13).isoformat()}]})
        with ocupado("silencio.json"):
            s = SilencioGuardado()
            self.assertIsNone(s.dia)
            self.assertFalse(s.leer_si_estaba_ocupado())
        s.apuntar_fallo("otro")
        self.assertTrue(s.guardar())
        self.assertEqual([p["texto"] for p in SilencioGuardado().pendientes], ["Reunión", "otro"])
        self.assertEqual(s.dia, DIA)


# ------------------------------------------------------------- la barra entera
class Raiz:
    """El `after` de Tk, a mano."""

    def __init__(self) -> None:
        self.cola = []

    def after(self, ms, f, *a):
        self.cola.append((f, a))

    def correr(self, veces: int = 1) -> None:
        for _ in range(veces):
            cola, self.cola = self.cola, []
            for f, a in cola:
                f(*a)


class Ventana:
    """Una ventana flotante cualquiera."""

    def __init__(self, *a, **k) -> None:
        if not Puerta.abierta:
            raise AssertionError("sin pasar por la puerta")
        self.viva, self.args = True, a

    def existe(self) -> bool:
        return self.viva

    def callar(self) -> None:
        self.viva = False


class BurbujaFalsa(Ventana):
    def __init__(self, root, texto, t, modo, objetivo, limites, segundos, al_cerrar, **k) -> None:
        super().__init__()
        self.texto, self.al_cerrar = texto, al_cerrar

    def callar(self) -> None:
        super().callar()
        self.al_cerrar()


class CelebracionFalsa(Ventana):
    def __init__(self, root, pantalla, segundos, al_terminar, *a) -> None:
        super().__init__()
        self.al_terminar = al_terminar

    def callar(self) -> None:
        super().callar()
        self.al_terminar()


@unittest.skipUnless(barra, "la barra importa winapi, que es de Windows")
class LaBarra(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.reloj = h(12, 45)
        self.ventanas = []

        def anotar(clase):
            def crear(*a, **k):
                self.ventanas.append(clase(*a, **k))
                return self.ventanas[-1]
            return crear

        class Recordatorio(Ventana):
            def __init__(self, root, cita, escala, aceptar, posponer, callar) -> None:
                super().__init__()
                self.cita, self.tamano, self.al_callar = cita, (200, 100), callar
                self.aceptar, self.posponer = aceptar, posponer

            def callar(self) -> None:
                self.al_callar(self)

            def cerrar(self) -> None:
                self.viva = False

            def pintar(self, *a): pass
            def poner_en(self, *a): pass
            def subir(self): pass

        for objeto, nombre, valor in (
            (burbujas, "Burbuja", anotar(BurbujaFalsa)), (avisador, "VentanaRecordatorio", anotar(Recordatorio)),
            (barra, "CelebracionEmojis", anotar(CelebracionFalsa)),
            (barra, "CelebracionImagen", anotar(CelebracionFalsa)),
            (barra, "CelebracionTexto", anotar(CelebracionFalsa)),
            (barra, "segundos_inactivo", lambda: 0), (barra.winapi, "sesion_bloqueada", lambda: False),
            (barra.winapi, "pantalla_ocupada", lambda *_: self.ocupada),
            (barra.inicio_windows, "activado", lambda: self.con_windows),
        ):
            parche = mock.patch.object(objeto, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)
        self.ocupada, self.con_windows = False, True
        recordatorios.escribir_json(rutas.recordatorios(), {"recordatorios": [
            {"id": "r", "nombre": "Reunión", "hora": "13:00", "antelaciones": [10, 1], "repite": "diario"}]})
        self.app = self.abrir()

    def abrir(self, jornada: bool = True):
        """BarraJ sin Tk: solo lo que decide qué se enseña."""
        app = barra.BarraJ.__new__(barra.BarraJ)
        app.root, app.ahora = Raiz(), lambda: self.reloj
        app.cfg = config.config_por_defecto()
        app.preferencias = config.config_por_defecto()
        app.jornada, app.en_espera = Jornada(duracion_min=480), not jornada
        if jornada:
            app.jornada.fijar_inicio(self.reloj.replace(hour=9, minute=0))
        app.silencio, app.puerta = SilencioGuardado(), Puerta(app)
        app.bandeja, app.panel = None, None
        app._avisado_sin_guardar, app._dialogo_abierto = False, False
        app._celebracion_pendiente, app.franjas, app._dia_cerrado = False, [], None
        app.tema_ui, app.tooltip = "claro", mock.Mock()
        app.monitor_punta = lambda: SimpleNamespace(
            nombre="1", limites=(0, 0, 800, 600), trabajo=(0, 0, 800, 560), escala=1.0)
        app.monitores = [app.monitor_punta()]
        app.punta_en_pantalla = lambda: (400, 550)
        app.diagnostico_burbuja = app.asomar = lambda *_: None
        app._recalcular = app._despertar_render = app._disparar_brillo = app._iniciar_destello = lambda *_: None
        app._esperar_dia_nuevo = lambda dia: setattr(app, "esperando", dia)
        app.terminar = lambda: setattr(app, "terminada", True)
        app.terminada, app.esperando = False, None
        app.burbujas = burbujas.GestorBurbujas(app)
        app.avisador = avisador.Avisador(app)
        app.root.correr()
        return app

    def pasar(self, hora: datetime, app=None) -> None:
        self.reloj = hora
        (app or self.app).root.correr(3)

    def a_la_vista(self) -> list:
        return [v for v in self.ventanas if v.viva]

    def pendientes(self, app=None) -> list[str]:
        return [p["texto"] for p in (app or self.app).silencio.pendientes]

    def test_ningun_aviso_sale_en_silencio(self):
        app = self.app
        app.alternar_silencio()
        app.cfg["hitos"] = [{"tipo": "trabajado", "valor": "1:00", "mensaje": "Una hora"}]
        app.cfg["descanso_largo"] = True
        app._gestionar_hitos(self.reloj)
        app.jornada.alternar_modo(self.reloj - timedelta(hours=1))
        app._gestionar_hitos(self.reloj)
        app.jornada.descanso_auto = {"desde": self.reloj, "hasta": None}
        app.deshacer_descanso_auto()
        app._avisar("normal")
        app._avisar("de los que no respetan No molestar", respetar=False)
        app.jornada.azar = {"receta": {"esquema": "x"}}
        app.guardar_favorito()
        self.pasar(h(12, 46))
        self.assertEqual((self.ventanas, app.burbujas.cola, self.pendientes()), ([], [], []))

    def test_sin_silencio_si_salen(self):
        self.app._avisar("hola")
        self.pasar(h(12, 46))
        self.assertEqual([v.texto for v in self.a_la_vista()], ["hola"])

    def test_lo_que_se_ve_se_cierra_y_la_cola_no_sale_luego(self):
        self.app._avisar("una")
        self.app._avisar("dos")
        self.pasar(h(12, 51))           # y el recordatorio de las 12:50
        self.assertEqual(len(self.a_la_vista()), 2)
        self.app.alternar_silencio()
        self.assertEqual(self.a_la_vista(), [])
        self.assertEqual(self.pendientes(), ["Reunión"])
        self.app.alternar_silencio()
        self.pasar(h(12, 52))
        self.assertEqual([v.texto for v in self.a_la_vista()],
                         ["Mientras estabas en silencio: 13:00 Reunión. Lo tienes en el panel de la bandeja."])

    def test_el_recordatorio_que_vence_en_silencio_espera_y_no_se_repite(self):
        self.app.alternar_silencio()
        for minuto in (50, 59):
            self.pasar(h(12, minuto))
        self.assertEqual((self.a_la_vista(), self.pendientes()), ([], ["Reunión"]))
        otra = self.abrir()             # reiniciar BarraJ no quita el silencio ni pierde nada
        self.assertTrue(otra.silenciado)
        self.assertEqual(self.pendientes(otra), ["Reunión"])
        self.pasar(h(13, 5), otra)
        self.assertEqual((self.a_la_vista(), self.pendientes(otra)), ([], ["Reunión"]))
        otra.dar_por_vistos([REUNION.clave])
        self.assertEqual(SilencioGuardado().pendientes, [])

    def test_se_apunta_antes_de_darlo_por_avisado(self):
        """Si se va la luz entre un guardado y otro, el recordatorio sale otra vez; nunca se pierde."""
        self.app.alternar_silencio()
        with mock.patch.object(self.app.avisador.agenda, "guardar_estado", side_effect=KeyboardInterrupt):
            self.reloj = h(12, 50)
            with self.assertRaises(KeyboardInterrupt):
                self.app.avisador._mirar(self.reloj)
        self.assertEqual([p["texto"] for p in SilencioGuardado().pendientes], ["Reunión"])

    def test_la_antelacion_siguiente_avisa_si_ya_no_hay_silencio(self):
        self.app.alternar_silencio()
        self.pasar(h(12, 50))
        self.app.alternar_silencio()
        self.pasar(h(12, 59))
        ventana = next(v for v in self.a_la_vista() if hasattr(v, "cita"))
        self.assertEqual(self.pendientes(), ["Reunión"])
        ventana.aceptar(ventana)
        self.assertEqual(self.pendientes(), [])         # vista: ya no hace falta en el panel

    def test_el_pospuesto_tambien_espera(self):
        self.pasar(h(12, 50))
        ventana = self.a_la_vista()[0]
        ventana.posponer(ventana)
        self.app.alternar_silencio()
        self.pasar(h(12, 56))
        self.assertEqual((self.a_la_vista(), self.pendientes()), ([], ["Reunión"]))

    def test_perdidos_en_silencio(self):
        self.app.alternar_silencio()
        self.pasar(h(20))
        self.assertEqual((self.a_la_vista(), self.pendientes()), ([], ["Reunión"]))

    def test_un_perdido_en_la_cola_al_silenciar_no_se_pierde(self):
        self.ocupada = True             # «No molestar» lo tenía esperando
        self.pasar(h(20))
        self.assertEqual(len(self.app.burbujas.cola), 1)
        self.app.alternar_silencio()
        self.assertEqual((self.app.burbujas.cola, self.pendientes()), ([], ["Reunión"]))

    def test_los_fallos_de_guardado_esperan(self):
        self.app.alternar_silencio()
        self.app.comprobar_guardado(False)
        self.app.comprobar_guardado(False)
        self.assertEqual((self.a_la_vista(), len(self.pendientes())), ([], 1))

    def test_si_no_se_puede_guardar_ni_el_silencio(self):
        with mock.patch.object(config, "escribir_json", lambda *a: False):
            self.app.alternar_silencio()
            self.pasar(h(12, 50))
        self.assertTrue(self.app.silenciado)
        self.assertEqual(self.a_la_vista(), [])
        self.assertIn("Reunión", self.pendientes())

    def test_con_el_fichero_cogido_un_rato_no_se_pierde_nada(self):
        """Otro programa tiene silencio.json justo cuando vence uno, y luego se reinicia BarraJ."""
        cogido, escribir = [True], config.escribir_json

        def ocupado_a_ratos(ruta, *resto):
            return False if cogido[0] and ruta == rutas.silencio() else escribir(ruta, *resto)

        with mock.patch.object(config, "escribir_json", ocupado_a_ratos):
            self.app.alternar_silencio()
            self.pasar(h(12, 59))
            # Aunque se corte la luz ahora: no se ha dado por avisado, y vuelve a salir
            otra = self.abrir()
            self.assertTrue(self.a_la_vista() or "Reunión" in self.pendientes(otra))
            for v in self.a_la_vista():
                v.cerrar()

            cogido[0] = False
            self.app._vigilar_silencio()
            self.pasar(h(13))
            otra = self.abrir()
        self.assertTrue(otra.silenciado)
        self.assertIn("Reunión", self.pendientes(otra))
        self.pasar(h(13, 1), otra)
        self.assertEqual(self.a_la_vista(), [])

    def test_con_perdidos_por_ensenar_no_se_cierra_sola(self):
        self.con_windows, self.ocupada = False, True
        app = self.abrir()
        app.avisador.quedan = lambda: False
        app.cfg.update(al_completar="cerrar", celebracion="ninguna")
        app.burbujas.encolar("Mientras no estabas: Reunión", al_callar=lambda: None)
        app.jornada.completada = True
        app._celebrar()
        app.root.correr()
        self.assertFalse(app.terminada)

    def test_se_quita_solo_al_dia_siguiente(self):
        self.app.alternar_silencio()
        self.pasar(h(12, 50))
        self.app.jornada = Jornada()
        self.reloj = h(9, 0, 12)
        self.app._vigilar_silencio()
        self.app.root.correr(2)
        self.assertIsNone(self.app.silencio.dia)
        self.assertEqual([v.texto for v in self.a_la_vista() if hasattr(v, "texto")], [
            "Mientras estabas en silencio: ayer, 13:00 Reunión. Lo tienes en el panel de la bandeja."])
        self.assertEqual(self.pendientes(), ["Reunión"])

    def test_en_espera_tambien(self):
        app = self.abrir(jornada=False)
        app.alternar_silencio()
        self.assertTrue(app.silenciado)
        self.assertTrue(self.abrir(jornada=False).silenciado)

    def test_en_espera_y_en_silencio_no_se_abre_el_dialogo_solo(self):
        app = self.abrir(jornada=False)
        app._llamada, app._ultima_actividad = None, self.reloj
        app._empezar_dia = lambda: setattr(app, "empezado", True)
        app.empezado = False
        app.alternar_silencio()
        app._gestionar_espera(self.reloj)
        app.root.correr()
        self.assertEqual((app.empezado, app._dia_cerrado), (False, None))
        app.alternar_silencio()         # al quitarlo, se ofrece
        app._gestionar_espera(self.reloj)
        app.root.correr()
        self.assertTrue(app.empezado)

    def test_celebracion_callada_con_cada_final(self):
        for tipo in config.CELEBRACIONES:
            for al_completar in ("cerrar", "extra"):
                for con_windows, pendiente in ((True, False), (False, False), (False, True)):
                    with self.subTest(tipo=tipo, al_completar=al_completar, pendiente=pendiente):
                        self.reloj, self.con_windows, self.ocupada = h(12, 45), con_windows, True
                        app = self.abrir()
                        app.avisador.quedan = lambda: False
                        app.cfg.update(celebracion=tipo, al_completar=al_completar, imagen_ruta="x.png")
                        if not app.silenciado:
                            app.alternar_silencio()
                        app.silencio.pendientes = []
                        if pendiente:
                            app.apuntar_citas([REUNION])
                        self.reloj = h(17, 30)
                        app._comprobar_final()
                        app.root.correr()
                        self.assertEqual(self.a_la_vista(), [])
                        self.assertTrue(app.jornada.completada)
                        self.assertEqual(app.jornada.cerrada, al_completar == "cerrar")
                        self.assertEqual(app.esperando, DIA if al_completar == "cerrar" else None)
                        # Con algo por ver no se cierra: nadie lo vería
                        self.assertEqual(app.terminada, al_completar == "cerrar" and not (con_windows or pendiente))

    def test_silenciar_en_plena_celebracion_la_cierra_y_el_dia_acaba_igual(self):
        self.app.cfg["celebracion"] = "emojis"
        self.app.jornada.completada = True
        self.app._celebrar()
        self.assertEqual(len(self.a_la_vista()), 1)
        self.app.alternar_silencio()
        self.assertEqual(self.a_la_vista(), [])
        self.assertEqual(self.app.esperando, DIA)

    def test_los_botones_de_probar_salen_en_silencio(self):
        self.app.alternar_silencio()
        self.app._probar_aviso(self.app.cfg)
        self.pasar(h(12, 46))
        for tipo in ("emojis", "texto"):
            self.app._probar_celebracion({**self.app.cfg, "celebracion": tipo})
        self.assertEqual(len(self.a_la_vista()), 3)


class Estructura(unittest.TestCase):
    def test_ninguna_ventana_nueva_se_salta_la_puerta(self):
        """Solo la barra, su tooltip y el panel son ventanas de Tk sin pasar por la puerta."""
        permitidas = {"ventanas.py", "franja.py", "barra.py", "panel.py"}
        raiz = os.path.dirname(config.__file__)
        con_ventana = set()
        for ruta in glob.glob(os.path.join(raiz, "*.py")):
            with open(ruta, encoding="utf-8") as f:
                for n in ast.walk(ast.parse(f.read())):
                    if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "Toplevel":
                        con_ventana.add(os.path.basename(ruta))
        self.assertLessEqual(con_ventana, permitidas)


if __name__ == "__main__":
    unittest.main()
