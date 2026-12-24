"""La marca de silencio en el icono de la bandeja, al tamaño al que se ve."""

import io
import unittest

from PIL import Image

from barraj import icono, rutas


def abrir(ico, lado: int) -> Image.Image:
    memoria = io.BytesIO()
    ico.save(memoria, format="ICO")
    with Image.open(memoria) as img:
        img.size = (lado, lado)
        return img.convert("RGBA")


class Icono(unittest.TestCase):
    def test_en_silencio_se_nota_a_16_px(self):
        for hacer in (lambda s: icono.circulo(["#d13438"], s), icono.logo):     # ni con el modo en rojo
            con, sin = abrir(hacer(True), 16), abrir(hacer(False), 16)
            distintos = sum(con.getpixel((x, y)) != sin.getpixel((x, y)) for x in range(16) for y in range(16))
            self.assertGreater(distintos, 16 * 16 // 5)
            r, g, b, a = con.getpixel((11, 11))         # la raya blanca de la señal
            self.assertGreater(min(r, g, b, a), 225)

    def test_el_logo_no_se_rehace(self):
        with open(rutas.icono(), "rb") as f:
            self.assertEqual(icono.logo().datos, f.read())
        for lado in icono.TAMANOS_LOGO:                 # con la marca, lo demás sigue igual
            con, sin = abrir(icono.logo(True), lado), abrir(icono.logo(), lado)
            tercio = (0, 0, lado, lado // 3)
            self.assertEqual(con.crop(tercio).tobytes(), sin.crop(tercio).tobytes())
            self.assertEqual(con.size, (lado, lado))


if __name__ == "__main__":
    unittest.main()
