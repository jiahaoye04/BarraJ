"""Reparto de la barra entre monitores: elección, cadena, altura y seguimiento del ratón."""

import unittest

from barraj import config, monitores as m
from barraj.pintor import PintorBarra

UHD = m.Monitor(r"\\.\DISPLAY1", (0, 0, 3840, 2160), (0, 0, 3840, 2080), 168, True)
DER = m.Monitor(r"\\.\DISPLAY2", (3840, 200, 5760, 1280), (3840, 200, 5760, 1232), 96)
IZQ = m.Monitor(r"\\.\DISPLAY3", (-1920, 0, 0, 1080), (-1920, 0, 0, 1032), 96)
TODOS = [UHD, DER, IZQ]


def cfg(**cambios) -> dict:
    return {**config.config_por_defecto(), **cambios}


class Elegir(unittest.TestCase):
    def test_de_fabrica_el_principal(self):
        self.assertEqual(m.elegir(TODOS, cfg()), [UHD])

    def test_fijo_y_desconectado(self):
        c = cfg(monitor_fijo=m.ficha(DER))
        self.assertEqual(m.elegir(TODOS, c), [DER])
        self.assertEqual(m.elegir([UHD, IZQ], c), [UHD])

    def test_otra_resolucion_es_otro_monitor(self):
        otro = DER._replace(limites=(3840, 0, 6400, 1440))
        self.assertEqual(m.elegir([UHD, otro], cfg(monitor_fijo=m.ficha(DER))), [UHD])

    def test_raton(self):
        c = cfg(monitor_modo="raton")
        self.assertEqual(m.elegir(TODOS, c, DER.nombre), [DER])
        self.assertEqual(m.elegir([UHD], c, DER.nombre), [UHD])

    def test_cadena(self):
        self.assertEqual(m.elegir(TODOS, cfg(monitor_modo="cadena")), [IZQ, UHD, DER])
        c = cfg(monitor_modo="cadena", monitores_cadena=[m.ficha(DER), m.ficha(UHD)])
        self.assertEqual(m.elegir(TODOS, c), [DER, UHD])
        self.assertEqual(m.elegir([UHD, IZQ], c), [UHD])
        self.assertEqual(m.elegir([IZQ], c), [IZQ])


class Reparto(unittest.TestCase):
    def test_partes_iguales_con_anchos_distintos(self):
        elegidos = [UHD, DER]
        total = m.ancho_total(elegidos)
        anchos = [e.ancho for e in elegidos]
        self.assertEqual(total, 7680)
        self.assertEqual(m.donde_cae(total * 0.25, total, anchos)[0], 0)
        self.assertEqual(m.donde_cae(total * 0.5, total, anchos)[0], 0)     # último px del primero
        indice, dentro = m.donde_cae(total * 0.75, total, anchos)
        self.assertEqual(indice, 1)
        self.assertAlmostEqual(dentro, 960, delta=1)
        self.assertEqual(m.donde_cae(total, total, anchos)[0], 1)
        self.assertLess(m.donde_cae(total, total, anchos)[1], 1920)

    def test_un_monitor_igual_que_siempre(self):
        for px in (0, 1, 376, 1920):
            self.assertEqual(m.donde_cae(px, 1920, [1920]), (0, max(0.0, min(1919.5, px - 0.5))))

    def test_altura_segun_la_escala(self):
        self.assertEqual([m.alto_px(4, x) for x in TODOS], [7, 4, 4])
        self.assertEqual(m.alto_px(2, DER._replace(dpi=120)), 3)            # 2,5 hacia arriba

    def test_las_franjas_juntas_son_la_barra_entera(self):
        estilo = {"tipo": "degradado", "colores": ["#ff0000", "#0000ff"]}
        datos = (300, 2, "#000000", [(0, 160, estilo)], 0.5, 0.0, 1.0, 160, [75], 56)
        entera = PintorBarra().pintar(*datos)
        for i in range(3):
            zona = (i * 100, (i + 1) * 100)
            trozo = PintorBarra().pintar(*datos, recorte=zona)
            self.assertEqual(trozo.size, (100, 2))
            self.assertEqual(trozo.tobytes(), entera.crop((zona[0], 0, zona[1], 2)).tobytes())


class Raton(unittest.TestCase):
    def test_espera_un_segundo(self):
        s = m.SeguidorRaton(1.0)
        self.assertIsNone(s.mirar("A", "B", 0.0))
        self.assertIsNone(s.mirar("A", "B", 0.9))
        self.assertEqual(s.mirar("A", "B", 1.0), "B")

    def test_cruzar_no_cuenta(self):
        s = m.SeguidorRaton(1.0)
        s.mirar("A", "B", 0.0)
        s.mirar("A", "C", 0.6)
        self.assertIsNone(s.mirar("A", "C", 1.2))       # en C lleva 0,6 s
        s.mirar("A", "A", 1.3)
        self.assertIsNone(s.mirar("A", "C", 1.7))
        self.assertIsNone(s.mirar("A", None, 9.0))


class Configuracion(unittest.TestCase):
    def test_validacion(self):
        buena = m.ficha(DER)
        c = config.normalizar_config({
            "monitor_modo": "otro", "monitor_fijo": {"nombre": 3},
            "monitores_cadena": [buena, "x", {"nombre": "a", "ancho": True, "alto": 2}, buena],
        })
        self.assertEqual((c["monitor_modo"], c["monitor_fijo"]), ("fijo", None))
        self.assertEqual(c["monitores_cadena"], [buena])

    def test_volver_al_principal(self):
        base = config.normalizar_config({"monitor_fijo": m.ficha(DER)})
        self.assertEqual(config.normalizar_config({}, base)["monitor_fijo"], m.ficha(DER))
        self.assertIsNone(config.normalizar_config({"monitor_fijo": None}, base)["monitor_fijo"])


if __name__ == "__main__":
    unittest.main()
