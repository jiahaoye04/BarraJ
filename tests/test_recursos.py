"""El logo: el .ico sale de los dibujos originales, sin suavizar, y llega a Windows."""

import io
import os
import sys
import unittest

from PIL import Image

from barraj import rutas
from barraj.version import IDENTIDAD


def _logo(lado: int) -> Image.Image:
    with Image.open(os.path.join(rutas.RECURSOS, f"logo_{lado}.png")) as img:
        return img.convert("RGBA")


class Icono(unittest.TestCase):
    def test_cada_tamano_es_el_dibujo_sin_suavizar(self):
        with Image.open(rutas.icono()) as ico:
            self.assertEqual(ico.info["sizes"], {(n, n) for n in (16, 32, 64, 256)})
            for n in (16, 32, 64, 256):
                esperado = _logo(16) if n == 16 else _logo(32).resize((n, n), Image.Resampling.NEAREST)
                self.assertEqual(ico.ico.getimage((n, n)).convert("RGBA").tobytes(), esperado.tobytes(), n)


@unittest.skipUnless(sys.platform == "win32", "API de Windows")
class EnWindows(unittest.TestCase):
    def test_identidad_en_la_barra_de_tareas(self):
        import ctypes
        from barraj import winapi
        winapi.poner_identidad(IDENTIDAD)
        leida = ctypes.c_wchar_p()
        self.assertEqual(ctypes.windll.shell32.GetCurrentProcessExplicitAppUserModelID(ctypes.byref(leida)), 0)
        self.assertEqual(leida.value, "jiahaoye04.BarraJ")

    def test_la_bandeja_en_espera_lleva_el_ico_tal_cual(self):
        from types import SimpleNamespace
        from barraj.bandeja import Bandeja
        imagen = Bandeja._imagen(SimpleNamespace(app=SimpleNamespace(en_espera=True, silenciado=False)))
        memoria = io.BytesIO()
        imagen.save(memoria, format="ICO")
        with open(rutas.icono(), "rb") as f:
            self.assertEqual(memoria.getvalue(), f.read())


if __name__ == "__main__":
    unittest.main()
