"""Día nuevo sin cerrar la aplicación e inicio con Windows."""

import os
import sys
import unittest
from datetime import date, datetime
from unittest import mock

from barraj import config, estado, tiempo

LUNES = date(2026, 3, 2)


class Noche(unittest.TestCase):
    def pasada(self, ahora, ultima):
        return tiempo.ha_pasado_la_noche(LUNES, ahora, ultima)

    def test_mismo_dia_aunque_la_pausa_sea_larga(self):
        self.assertFalse(self.pasada(datetime(2026, 3, 2, 19), datetime(2026, 3, 2, 10)))

    def test_trabajando_pasada_la_medianoche(self):
        self.assertFalse(self.pasada(datetime(2026, 3, 3, 0, 30), datetime(2026, 3, 3, 0, 29)))

    def test_reanudar_a_la_manana_siguiente(self):
        self.assertTrue(self.pasada(datetime(2026, 3, 3, 8), datetime(2026, 3, 2, 18)))


class HoraDeEmpezar(unittest.TestCase):
    AHORA = datetime(2026, 3, 3, 8, 10, 42)

    def test_sesion_recien_iniciada(self):
        hora = tiempo.hora_de_empezar(self.AHORA, datetime(2026, 3, 3, 8, 2, 30))
        self.assertEqual(hora, datetime(2026, 3, 3, 8, 2))

    def test_reanudado_o_reinicio_nocturno_o_desconocida(self):
        for sesion in (datetime(2026, 3, 1, 8), datetime(2026, 3, 3, 3, 30), None):
            with self.subTest(sesion):
                self.assertEqual(
                    tiempo.hora_de_empezar(self.AHORA, sesion), datetime(2026, 3, 3, 8, 10)
                )

    def test_sesion_en_el_futuro(self):
        hora = tiempo.hora_de_empezar(self.AHORA, datetime(2026, 3, 3, 9))
        self.assertEqual(hora, datetime(2026, 3, 3, 8, 10))


class MargenDeFichaje(unittest.TestCase):
    def test_se_resta_de_la_hora_de_siempre(self):
        hora = datetime(2026, 3, 3, 8, 30)
        self.assertEqual(tiempo.con_margen(hora, 3), datetime(2026, 3, 3, 8, 27))
        self.assertEqual(tiempo.con_margen(hora, 0), hora)

    def test_nunca_cae_en_el_dia_anterior(self):
        self.assertEqual(tiempo.con_margen(datetime(2026, 3, 3, 0, 20), 60), datetime(2026, 3, 3))

    def test_de_0_a_60(self):
        for valor, leido in ((None, 0), (-1, 0), (3, 3), (99, 60), ("x", 0)):
            self.assertEqual(config.normalizar_config({"margen_min": valor})["margen_min"], leido)


class Cerrada(unittest.TestCase):
    def test_se_guarda_y_una_2x_no_la_tiene(self):
        cfg = config.normalizar_config({})
        jornada = estado.Jornada(completada=True, cerrada=True)
        jornada.fijar_inicio(datetime(2026, 3, 2, 8))
        datos = jornada.a_dict(cfg)
        self.assertTrue(estado.desde_dict(datos, cfg, LUNES)[0].cerrada)
        del datos["cerrada"]
        self.assertFalse(estado.desde_dict(datos, cfg, LUNES)[0].cerrada)


@unittest.skipUnless(sys.platform == "win32", "registro de Windows")
class InicioWindows(unittest.TestCase):
    """Con claves de usar y tirar: nunca toca el inicio real del equipo."""

    def setUp(self):
        import winreg
        from barraj import inicio_windows
        self.reg, self.iw = winreg, inicio_windows
        raiz = rf"Software\BarraJ_pruebas_{os.getpid()}"
        claves = {"CLAVE_RUN": raiz + r"\Run", "CLAVE_APROBADOS": raiz + r"\Aprobados"}
        for nombre, clave in claves.items():
            parche = mock.patch.object(inicio_windows, nombre, clave)
            parche.start()
            self.addCleanup(parche.stop)
            winreg.CreateKey(winreg.HKEY_CURRENT_USER, clave).Close()
        for clave in (raiz, *claves.values()):      # se deshace en orden inverso
            self.addCleanup(winreg.DeleteKey, winreg.HKEY_CURRENT_USER, clave)

    def escribir(self, clave, tipo, valor):
        with self.reg.CreateKey(self.reg.HKEY_CURRENT_USER, clave) as k:
            self.reg.SetValueEx(k, "BarraJ", 0, tipo, valor)

    def test_activar_y_desactivar(self):
        self.assertFalse(self.iw.activado())
        self.assertTrue(self.iw.fijar(True))
        self.assertTrue(self.iw.activado())
        self.assertTrue(self.iw.orden().endswith(" --con-windows"))
        self.assertTrue(self.iw.fijar(False))
        self.assertTrue(self.iw.fijar(False))
        self.assertFalse(self.iw.activado())

    def test_desactivado_en_el_administrador_de_tareas(self):
        self.iw.fijar(True)
        self.escribir(self.iw.CLAVE_APROBADOS, self.reg.REG_BINARY, b"\x03" + bytes(11))
        self.assertFalse(self.iw.activado())
        self.iw.fijar(True)
        self.assertTrue(self.iw.activado())

    def test_reparar_solo_si_el_destino_no_existe(self):
        self.iw.reparar()
        self.assertFalse(self.iw.activado())
        otra = f'"{sys.executable}" --con-windows'
        self.escribir(self.iw.CLAVE_RUN, self.reg.REG_SZ, otra)
        self.iw.reparar()
        self.assertEqual(self.iw._leer(self.iw.CLAVE_RUN), otra)
        self.escribir(self.iw.CLAVE_RUN, self.reg.REG_SZ, r'"C:\no\existe\BarraJ.exe" --con-windows')
        self.iw.reparar()
        self.assertEqual(self.iw._leer(self.iw.CLAVE_RUN), self.iw.orden())


if __name__ == "__main__":
    unittest.main()
