import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta
from unittest import mock

from barraj import config, estado, migracion, rutas
from barraj.estado import Jornada

HOY = datetime(2026, 3, 10, 9, 0)


def h(horas: int, minutos: int = 0) -> datetime:
    return HOY.replace(hour=horas, minute=minutos)


class ConCarpeta(unittest.TestCase):
    """Base: carpeta de datos temporal, nunca la del usuario."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.carpeta = os.path.join(tmp.name, "datos")
        rutas.usar_carpeta(self.carpeta)
        self.addCleanup(rutas.usar_carpeta, None)


class Cambios(unittest.TestCase):
    def test_corregir_inicio_conserva_descansos(self):
        j = Jornada()
        j.fijar_inicio(h(9))
        j.alternar_modo(h(11))
        j.alternar_modo(h(11, 20))
        j.fijar_inicio(h(8, 30))
        self.assertEqual(j.tramos, [(h(8, 30), "trabajo"), (h(11), "descanso"), (h(11, 20), "trabajo")])
        self.assertEqual(j.trabajado(h(12)), 3.5 * 3600 - 20 * 60)

    def test_descanso_automatico_y_deshacer(self):
        j = Jornada()
        j.fijar_inicio(h(9))
        self.assertTrue(j.empezar_descanso_auto(h(10, 15), 15 * 60))
        self.assertEqual(j.modo, "descanso")
        self.assertEqual(j.acabar_descanso_auto(h(10, 40)), 40 * 60)
        self.assertEqual(j.descanso(h(11)), 40 * 60)
        j.deshacer_descanso_auto()
        self.assertEqual(j.tramos, [(h(9), "trabajo")])
        self.assertIsNone(j.descanso_auto)

    def test_descanso_automatico_nunca_antes_del_ultimo_tramo(self):
        j = Jornada()
        j.fijar_inicio(h(9))
        self.assertTrue(j.empezar_descanso_auto(h(9, 5), 3600))
        self.assertEqual(j.tramos[-1][0], h(9) + timedelta(seconds=1))

    def test_cambiar_a_mano_cierra_el_automatico(self):
        j = Jornada()
        j.fijar_inicio(h(9))
        j.empezar_descanso_auto(h(10), 600)
        j.alternar_modo(h(10, 5))
        self.assertFalse(j.descanso_auto_activo)
        self.assertEqual(j.modo, "trabajo")


class Fichero(ConCarpeta):
    def test_ida_y_vuelta(self):
        j = Jornada(duracion_min=300, silenciado=True, hitos_disparados={"porcentaje|25"}, descansos_avisados={"x"})
        j.fijar_inicio(h(9))
        j.empezar_descanso_auto(h(10), 600)
        cfg = config.normalizar_config({"altura": 7})
        self.assertTrue(estado.guardar(j, cfg))
        leida, cfg2 = estado.cargar(config.config_por_defecto(), HOY.date())
        self.assertEqual(leida, j)
        self.assertEqual(cfg2, cfg)

    def test_la_de_ayer_no_vale(self):
        j = Jornada()
        j.fijar_inicio(h(9))
        estado.guardar(j, config.config_por_defecto())
        self.assertIsNone(estado.cargar(config.config_por_defecto(), HOY.date() + timedelta(days=1)))

    def test_estado_de_la_1x(self):
        leida, cfg = estado.desde_dict({
            "inicio": h(9).isoformat(), "duracion_min": 420, "color_trabajo": "#112233",
            "tramos": [{"desde": h(9).isoformat(), "modo": "trabajo"}],
        }, config.config_por_defecto(), HOY.date())
        self.assertEqual(leida.duracion_min, 420)
        self.assertEqual(cfg["horario"], config.config_por_defecto()["horario"])     # la de hoy, no la de siempre
        self.assertEqual(cfg["estilo_trabajo"]["colores"][0], "#112233")
        self.assertFalse(leida.completada)

    def test_estados_rotos(self):
        for datos in (None, [], {}, {"inicio": "ayer", "tramos": []}, {"inicio": h(9).isoformat(), "tramos": []}):
            self.assertIsNone(estado.desde_dict(datos, config.config_por_defecto(), HOY.date()))


class Preferencias(ConCarpeta):
    def test_sin_fichero_valores_de_fabrica(self):
        self.assertEqual(migracion.cargar_preferencias(), config.config_por_defecto())

    def test_fichero_danado_deja_copia(self):
        os.makedirs(self.carpeta)
        with open(rutas.preferencias(), "w", encoding="utf-8") as f:
            f.write('{"altura": 7, ')
        self.assertEqual(migracion.cargar_preferencias(), config.config_por_defecto())
        with open(os.path.join(self.carpeta, "preferencias.danado.json"), encoding="utf-8") as f:
            self.assertIn("altura", f.read())

    def test_reintenta_si_el_fichero_esta_ocupado(self):
        real, fallos = os.replace, [PermissionError(), PermissionError()]

        def a_la_tercera(a, b):
            if fallos:
                raise fallos.pop()
            return real(a, b)

        with mock.patch("barraj.config.os.replace", a_la_tercera):
            self.assertTrue(config.guardar_preferencias(config.normalizar_config({"altura": 8})))
        with open(rutas.preferencias(), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["altura"], 8)

    def test_si_no_puede_lo_dice_y_no_rompe_el_anterior(self):
        config.guardar_preferencias(config.normalizar_config({"altura": 3}))
        with mock.patch("barraj.config.os.replace", side_effect=PermissionError):
            self.assertFalse(config.guardar_preferencias(config.normalizar_config({"altura": 8})))
        self.assertEqual(migracion.cargar_preferencias()["altura"], 3)


class RecargaEnCaliente(ConCarpeta):
    def setUp(self):
        super().setUp()
        self.actuales = config.normalizar_config({"altura": 5, "tema_app": "claro"})
        config.guardar_preferencias(self.actuales)
        self.vigia = config.VigiaPreferencias()

    def escribir(self, texto: str) -> None:
        with open(rutas.preferencias(), "w", encoding="utf-8") as f:
            f.write(texto)

    def test_sin_cambios(self):
        self.assertEqual(self.vigia.cambios(self.actuales), {})

    def test_solo_devuelve_lo_que_cambia(self):
        self.escribir(json.dumps(dict(self.actuales, altura=8)))
        self.assertEqual(self.vigia.cambios(self.actuales), {"altura": 8})
        self.assertEqual(self.vigia.cambios(self.actuales), {})      # ya visto

    def test_guardar_lo_mismo_no_es_un_cambio(self):
        self.escribir(json.dumps(self.actuales))
        self.assertEqual(self.vigia.cambios(self.actuales), {})

    def test_a_medias_se_ignora_y_luego_se_lee(self):
        self.escribir('{"altura": 8, "tema')
        self.assertEqual(self.vigia.cambios(self.actuales), {})
        self.escribir('{"altura": 8, "tema_app": "oscuro"}')
        self.assertEqual(self.vigia.cambios(self.actuales), {"altura": 8, "tema_app": "oscuro"})

    def test_valores_malos_o_ausentes_conservan_el_actual(self):
        self.escribir('{"altura": "alta", "tema_app": "rosa", "atenuacion": 30}')
        self.assertEqual(self.vigia.cambios(self.actuales), {"atenuacion": 30})

    def test_fichero_borrado(self):
        os.remove(rutas.preferencias())
        self.assertEqual(self.vigia.cambios(self.actuales), {})


class SinWindows(unittest.TestCase):
    def test_la_logica_no_importa_tk_ni_ctypes(self):
        import ast
        raiz = os.path.dirname(config.__file__)
        for nombre in ("animacion", "color", "config", "desarrollo", "emojis", "estado", "formulario", "gastos", "horario", "migracion", "monitores", "pintor", "recordatorios", "rutas",
                       "temas", "textos", "tiempo", "version", "zigzag"):
            ruta = os.path.join(raiz, nombre + ".py")
            if not os.path.exists(ruta):
                continue
            with open(ruta, encoding="utf-8") as f:
                arbol = ast.parse(f.read())
            for n in arbol.body:            # solo los imports de nivel superior
                nombres = [a.name for a in n.names] if isinstance(n, ast.Import) else (
                    [n.module or ""] + [a.name for a in n.names] if isinstance(n, ast.ImportFrom) else [])
                for prohibido in ("tkinter", "ctypes", "winreg", "pystray", "winapi"):
                    self.assertFalse(any(x.split(".")[0] == prohibido for x in nombres), (nombre, prohibido))


if __name__ == "__main__":
    unittest.main()
