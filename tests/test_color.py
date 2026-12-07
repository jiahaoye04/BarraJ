"""Degradados, azar, generador de temas y emojis a color (3.1)."""

import os
import random
import unittest
from datetime import datetime

from barraj import azar, color, config, estado, generador, temas, texto_color
from barraj.pintor import PintorBarra


class Oklch(unittest.TestCase):
    def test_ida_y_vuelta(self):
        r = random.Random(1)
        for _ in range(300):
            c = f"#{r.randrange(1 << 24):06x}"
            self.assertEqual(color.oklch_a_hex(*color.hex_a_oklch(c)), c)

    def test_fuera_de_srgb_conserva_tono_y_luz(self):
        l, c, h = color.hex_a_oklch(color.oklch_a_hex(0.7, 0.4, 200))
        self.assertAlmostEqual(l, 0.7, delta=0.01)
        self.assertAlmostEqual(h, 200, delta=3)
        self.assertLess(c, 0.2)

    def test_contraste_conocido(self):
        self.assertAlmostEqual(color.contraste("#000000", "#ffffff"), 21, places=3)
        self.assertAlmostEqual(color.contraste("#777777", "#ffffff"), 4.48, places=2)


class Degradados(unittest.TestCase):
    def test_pasa_por_cada_color(self):
        colores = ["#2f81f7", "#ff7b54", "#2ea043", "#a371f7"]
        d = color.Degradado(colores)
        for i, c in enumerate(colores):
            self.assertEqual(color.rgb_a_hex(d.en(i / 3)), c)

    def test_ciclico_sin_corte(self):
        d = color.Degradado(["#2f81f7", "#ff7b54", "#2ea043"], ciclico=True)
        self.assertEqual(d.en(0), d.en(1))
        pasos = [color.rgb_a_hex(d.en(i / 300)) for i in range(301)]
        self.assertLess(max(color.distancia(a, b) for a, b in zip(pasos, pasos[1:])), 0.02)

    def test_entre_colores_lejanos_no_sale_gris(self):
        d = color.Degradado(["#2f81f7", "#f0b429"])
        self.assertGreater(min(color.hex_a_oklch(color.rgb_a_hex(d.en(i / 20)))[1] for i in range(21)), 0.08)

    def test_un_gris_no_inventa_tonos(self):
        d = color.Degradado(["#2f81f7", "#ffffff"])
        tono = color.hex_a_oklch("#2f81f7")[2]
        self.assertAlmostEqual(color.hex_a_oklch(color.rgb_a_hex(d.en(0.5)))[2], tono, delta=4)

    def test_pintar_de_dos_a_cinco_colores_en_cada_estilo(self):
        colores = ["#2f81f7", "#ff7b54", "#2ea043", "#a371f7", "#f0b429"]
        for tipo in config.ESTILOS_COLOR:
            for n in range(2, 6):
                img = PintorBarra().pintar(
                    300, 4, "#1c1c1c", [(0, 300, {"tipo": tipo, "colores": colores[:n]})], 1.0, 0, 0, 300, []
                )
                self.assertEqual(img.size, (300, 4))
                if tipo == "degradado":
                    extremos = img.getpixel((0, 0)), img.getpixel((299, 0))
                    self.assertEqual(extremos, (color.hex_a_rgb(colores[0]), color.hex_a_rgb(colores[n - 1])))


class Azar(unittest.TestCase):
    def test_mil_degradados(self):
        r = random.Random(31)
        fondos = [t["barra_fondo"] for t in temas.TEMAS.values()]
        for i in range(1000):
            fondo = fondos[i % len(fondos)]
            a = azar.generar(fondo, (), r)
            self.assertTrue(azar.azar_valido(a))
            t = a["trabajo"]
            self.assertTrue(2 <= len(t) <= 4)
            for j, x in enumerate(t):
                for y in t[j + 1:]:
                    self.assertGreaterEqual(color.distancia(x, y), azar.DISTANCIA_COLORES)
            self.assertGreaterEqual(azar.separacion(t, a["descanso"]), azar.DISTANCIA_MODOS)
            for c in a["descanso"]:
                self.assertTrue(130 <= color.hex_a_oklch(c)[2] <= 210, c)
            for c in t + a["descanso"]:
                self.assertGreaterEqual(color.contraste(c, fondo), azar.CONTRASTE_BARRA)

    def test_un_favorito_da_colores_distintos_del_mismo_estilo(self):
        r = random.Random(3)
        receta = {"esquema": "analogos", "tono": 260, "n": 3, "luz": 0.5, "croma": 0.14}
        salidas = [azar.generar("#1c1c1c", [receta], r) for _ in range(20)]
        self.assertGreater(len({tuple(s["trabajo"]) for s in salidas}), 15)
        for s in salidas:
            self.assertEqual(s["receta"], receta)
            for c in s["trabajo"]:
                self.assertTrue(225 <= color.hex_a_oklch(c)[2] <= 375 or color.hex_a_oklch(c)[2] < 15)

    def test_recetas_no_validas(self):
        buena = azar.nueva_receta(random.Random(1))
        self.assertTrue(azar.receta_valida(buena))
        for mala in (None, {}, {**buena, "esquema": ["x"]}, {**buena, "n": 9}, {**buena, "tono": "azul"}):
            self.assertFalse(azar.receta_valida(mala))

    def test_colores_de_hoy(self):
        a = azar.generar("#1c1c1c", (), random.Random(2))
        plano = {"tipo": "plano", "colores": ["#111111", "#222222"]}
        self.assertIs(azar.estilo_del_dia(plano, None, "trabajo"), plano)
        self.assertEqual(azar.estilo_del_dia(plano, a, "trabajo"), {"tipo": "degradado", "colores": a["trabajo"]})
        cfg = config.config_por_defecto()
        j = estado.Jornada(azar=a)
        j.fijar_inicio(datetime(2026, 3, 2, 8))
        datos = j.a_dict(cfg)
        self.assertEqual(estado.desde_dict(datos, cfg, j.inicio.date())[0].azar, a)
        datos["azar"]["trabajo"] = ["rojo"]
        self.assertIsNone(estado.desde_dict(datos, cfg, j.inicio.date())[0].azar)


class Temas(unittest.TestCase):
    def comprobar(self, tokens, nombre):
        for texto, fondos in generador.PAREJAS.items():
            for fondo in fondos:
                c = color.contraste(tokens[texto], tokens[fondo])
                self.assertGreaterEqual(c, generador.AA, (nombre, texto, fondo))

    def test_incluidos(self):
        for nombre, tokens in temas.TEMAS.items():
            self.comprobar(tokens, nombre)
            self.assertEqual(set(temas.paleta_tema(nombre)), {"trabajo", "descanso"})

    def test_mil_generados(self):
        r = random.Random(4)
        for i in range(1000):
            semillas = generador.semillas_al_azar(r) if i % 2 else {
                "base": r.choice(("claro", "oscuro")), "acento": f"#{r.randrange(1 << 24):06x}",
            }
            tokens = generador.generar_tokens(semillas)
            self.assertEqual(set(tokens), set(temas.TOKENS))
            self.comprobar(tokens, semillas)

    def test_burbuja_de_cualquier_color(self):
        r = random.Random(5)
        for _ in range(500):
            t = generador.colores_burbuja(f"#{r.randrange(1 << 24):06x}")
            self.assertGreaterEqual(color.contraste(t["burbuja_texto"], t["burbuja_fondo"]), generador.AA)

    def test_tema_propio(self):
        cfg = config.normalizar_config({"tema_app": "propio", "tema_propio": {"base": "claro", "acento": "#AA3366"}})
        self.assertEqual(cfg["tema_propio"]["tinte"], "#aa3366")
        self.assertEqual(temas.tema_efectivo_app(cfg), "propio")
        self.assertEqual(temas.base_tema("propio"), "claro")


class Migracion(unittest.TestCase):
    def test_los_dos_colores_de_la_3_0_se_conservan(self):
        cfg = config.normalizar_config({"estilo_trabajo": {"tipo": "movimiento", "c1": "#ABCDEF", "c2": "#010101"}})
        self.assertEqual(cfg["estilo_trabajo"], {"tipo": "movimiento", "colores": ["#abcdef", "#010101"]})
        self.assertEqual(cfg["origen_color"], "fijo")
        self.assertEqual(config.normalizar_config(cfg), cfg)

    def test_listas_de_colores_raras(self):
        base = config.config_por_defecto()["estilo_trabajo"]["colores"]
        for colores, esperado in (
            ([], base), (["#111111"], base), (["#111111", 5, "#222222"], ["#111111", "#222222"]),
            (["#111111"] * 9, ["#111111"] * 5),
        ):
            cfg = config.normalizar_config({"estilo_trabajo": {"tipo": "plano", "colores": colores}})
            self.assertEqual(cfg["estilo_trabajo"]["colores"], esperado)


class EmojisAColor(unittest.TestCase):
    def test_detectar(self):
        for texto in ("Netflix 📺", "hecho ✔️", "1️⃣", "sol ☕"):
            self.assertTrue(texto_color.tiene_emojis(texto), texto)
        for texto in ("", "Sales a las 18:30", "→ ← → 25 % · «ñ»", "✔"):
            self.assertFalse(texto_color.tiene_emojis(texto), texto)

    @unittest.skipUnless(os.path.exists(texto_color.RUTA_FUENTE_EMOJI), "fuentes de Windows")
    def test_pinta_a_color_y_parte_lineas(self):
        una = texto_color.pintar_texto("Pizza 🍕", 300, 20, "#000000", "#ffffff")
        self.assertTrue(any(max(p) - min(p) > 80 for _, p in una.getcolors(1 << 20)))
        varias = texto_color.pintar_texto("palabra " * 20 + "🍕", 300, 20, "#000000", "#ffffff")
        self.assertLessEqual(varias.width, 302)
        self.assertGreater(varias.height, 2 * una.height)


if __name__ == "__main__":
    unittest.main()
