"""El cliente de Escritorio remoto a pantalla completa no cuenta como un vídeo."""

import sys
import unittest
from unittest import mock


@unittest.skipUnless(sys.platform == "win32", "winapi es de Windows")
class EscritorioRemoto(unittest.TestCase):
    def ocupada(self, estado: int, proceso: str, remoto: bool) -> tuple[bool, bool]:
        from barraj import winapi
        with mock.patch.object(winapi, "_estado_notificaciones", lambda: estado), \
                mock.patch.object(winapi, "proceso_en_primer_plano", lambda: proceso):
            return winapi.pantalla_completa(remoto), winapi.pantalla_ocupada(remoto)

    def test_solo_el_cliente_y_solo_si_se_ha_elegido(self):
        for proceso in ("mstsc.exe", "msrdc.exe"):
            for estado in (2, 3):
                self.assertEqual(self.ocupada(estado, proceso, True), (False, False))
                self.assertEqual(self.ocupada(estado, proceso, False), (True, True))
        self.assertEqual(self.ocupada(2, "video.exe", True), (True, True))
        self.assertEqual(self.ocupada(2, "", True), (True, True))

    def test_bloqueado_y_presentacion_cuentan_igual(self):
        self.assertEqual(self.ocupada(1, "mstsc.exe", True), (False, True))
        self.assertEqual(self.ocupada(4, "mstsc.exe", True), (True, True))
        self.assertEqual(self.ocupada(5, "mstsc.exe", True), (False, False))

    def test_el_proceso_de_la_ventana_activa_se_puede_leer(self):
        from barraj import winapi
        nombre = winapi.proceso_en_primer_plano()
        self.assertTrue(nombre == "" or nombre.endswith(".exe"), nombre)


if __name__ == "__main__":
    unittest.main()
