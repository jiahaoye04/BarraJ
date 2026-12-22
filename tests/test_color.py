"""Degradados, azar, generador de temas y emojis a color (3.1)."""

import json
import os
import random
import unittest
from collections import Counter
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


def arco(estilo: dict) -> float:
    """Grados de la rueda de color que recorre un degradado."""
    tonos = [color.hex_a_oklch(c)[2] for c in azar.muestras(estilo)]
    recorrido = [0.0]
    for antes, h in zip(tonos, tonos[1:]):
        recorrido.append(recorrido[-1] + (h - antes + 180) % 360 - 180)
    return max(recorrido) - min(recorrido)


class Mezclas(unittest.TestCase):
    def test_en_los_extremos_y_sin_girar_el_tono(self):
        colores = ["#2f81f7", "#f0b429"]
        d = color.Mezcla(colores, [1, 1], [0.6])
        self.assertEqual([color.rgb_a_hex(d.en(t)) for t in (-1, 0, 0.19, 0.81, 1, 2)], [colores[0]] * 3 + [colores[1]] * 3)
        medio = [(x + y) / 2 for x, y in zip(*map(color.hex_a_oklab, colores))]
        for x, y in zip(color.hex_a_oklab(color.rgb_a_hex(d.en(0.5))), medio):
            self.assertAlmostEqual(x, y, delta=0.005)

    def test_ciclica_sin_corte(self):
        for colores, pesos, cruces in (
            (["#2f81f7", "#0a3a90"], [1, 1], [0.8]),
            (["#2f81f7", "#7f5af0", "#ff7b54"], [1, 1, 0.9], [0.6, 0.11]),
            (["#ff7b54", "#7f5af0", "#2f81f7"], [0.9, 1, 1], [0.11, 0.6]),
        ):
            d = color.Mezcla(colores, pesos, cruces, ciclico=True)
            pasos = [color.rgb_a_hex(d.en(i / 1000)) for i in range(1001)]
            self.assertEqual((pasos[0], pasos[-1]), (colores[0], colores[0]))
            self.assertLess(max(color.distancia(x, y) for x, y in zip(pasos, pasos[1:])), 0.02)
            for c in colores:                           # y pasa por todos
                self.assertLess(min(color.distancia(c, p) for p in pasos), 0.01)

    def test_se_pinta_con_su_reparto_en_cada_estilo(self):
        colores, reparto = ["#2f81f7", "#ff7b54"], {"pesos": [1, 1], "cruces": [0.6]}
        pintor = PintorBarra()
        for tipo in config.ESTILOS_COLOR:
            imagenes = [
                pintor.pintar(300, 1, "#1c1c1c", [(0, 300, estilo)], 0.5, 0, 0, 0, []).tobytes()
                for estilo in ({"tipo": tipo, "colores": colores},
                               {"tipo": tipo, "colores": colores, "reparto": reparto})
            ]
            (self.assertEqual if tipo == "plano" else self.assertNotEqual)(*imagenes)

    def test_atenuar_conserva_el_reparto(self):
        estilo = {"tipo": "degradado", "colores": ["#2f81f7", "#ff7b54"], "reparto": {"pesos": [1, 1], "cruces": [0.6]}}
        self.assertEqual(temas.estilo_en_tema(estilo, "oscuro", 15)["reparto"], estilo["reparto"])


class Azar(unittest.TestCase):
    def comprobar(self, a: dict, fondo: str) -> None:
        self.assertEqual(azar.leer_azar(a), a)
        trabajo, descanso = azar.estilo_del_dia({"tipo": "degradado"}, a, "trabajo"), {"colores": a["descanso"]}
        self.assertGreaterEqual(color.distancia(a["trabajo"][0], a["trabajo"][-1]), azar.DISTANCIA_EXTREMOS)
        self.assertGreaterEqual(azar.separacion(trabajo, descanso), azar.DISTANCIA_MODOS)
        for c in a["descanso"]:
            self.assertTrue(130 <= color.hex_a_oklch(c)[2] <= 210, c)
        for c in azar.muestras(trabajo) + azar.muestras(descanso):
            self.assertGreaterEqual(color.contraste(c, fondo), azar.CONTRASTE_BARRA)

    def test_quinientas_jornadas_por_fondo(self):
        for fondo in ("#1c1c1c", "#cfcfcf", "#e5e5e5"):
            r, tramos, esquemas = random.Random(31), Counter(), Counter()
            seguidos = Counter()
            luz_minima = 0.72 if fondo == "#1c1c1c" else 0.58
            for _ in range(500):
                a = azar._nuevos(fondo, r)
                self.assertIsNotNone(a)                 # nunca hace falta el de reserva
                self.comprobar(a, fondo)
                for l, c, h in map(color.hex_a_oklch, a["trabajo"]):
                    self.assertGreaterEqual(c, azar.CROMA_MINIMO)
                    self.assertFalse(30 <= h <= 118 and l < luz_minima, "marrón")
                esquema = a["receta"]["esquema"]
                if esquema != "acento":
                    self.assertLess(arco({"colores": a["trabajo"], "reparto": a["reparto"]}), 90)
                tono = a["receta"]["tono"]
                tramos[next(t for t in azar.TRAMOS_TONO if t[0] <= tono <= t[1])] += 1
                seguidos[tono // 5] += 1
                esquemas[esquema] += 1
            self.assertGreater(min(tramos[t] for t in azar.TRAMOS_TONO), 40, (fondo, tramos))
            self.assertLess(max(tramos.values()), 125, (fondo, tramos))
            self.assertLess(max(seguidos.values()), 40, (fondo, seguidos))      # ningún tono se repite
            self.assertGreater(min(esquemas[e] for e in azar.ESQUEMAS), 80, (fondo, esquemas))

    def test_en_todos_los_temas(self):
        r = random.Random(8)
        for fondo in {t["barra_fondo"] for t in temas.TEMAS.values()}:
            for _ in range(40):
                self.comprobar(azar._nuevos(fondo, r), fondo)

    def test_un_favorito_da_colores_distintos_del_mismo_estilo(self):
        r = random.Random(3)
        receta = {"esquema": "vecinos", "tono": 260, "giro": 45, "croma": 0.18}
        salidas = [azar.generar("#1c1c1c", [receta], r) for _ in range(20)]
        self.assertGreater(len({tuple(s["trabajo"]) for s in salidas}), 15)
        for s in salidas:
            self.assertEqual(s["receta"], receta)
            self.assertEqual(len(s["trabajo"]), 2)
            for c in s["trabajo"]:
                self.assertTrue(238 <= color.hex_a_oklch(c)[2] <= 332, c)

    def test_cualquier_favorito_de_la_4_0_se_usa_sobre_cualquier_fondo(self):
        r = random.Random(9)
        for fondo in ("#1c1c1c", "#cfcfcf", "#e5e5e5"):
            for esquema, nuevo in (("analogos", "vecinos"), ("triadico", "acento"), ("dividido", "acento")):
                for tono in range(0, 360, 20):
                    vieja = {"esquema": esquema, "tono": tono, "n": 3, "luz": 0.5, "croma": 0.11}
                    receta = azar.leer_receta(vieja)
                    self.assertEqual((receta["esquema"], receta["tono"], receta["croma"]), (nuevo, tono, 0.16))
                    a = azar.generar(fondo, [receta], r)
                    self.assertEqual(a["receta"], receta, (fondo, vieja))
                    self.comprobar(a, fondo)

    def test_ningun_favorito_se_queda_sin_salir(self):
        """El amarillo es difícil sobre fondo claro: no por eso sale menos."""
        facil = {"esquema": "tono", "tono": 260, "giro": 12, "croma": 0.18}
        dificil = {**facil, "tono": 80}
        r = random.Random(10)
        veces = sum(azar.generar("#cfcfcf", [facil, dificil], r)["receta"] == dificil for _ in range(60))
        self.assertTrue(15 <= veces <= 45, veces)

    def test_recetas_no_validas(self):
        r = random.Random(1)
        for _ in range(200):
            buena = azar.nueva_receta(r)
            self.assertTrue(azar.receta_valida(buena), buena)
            self.assertEqual(azar.leer_receta(buena), buena)
        for mala in (
            None, [], {}, {**buena, "esquema": ["x"]}, {**buena, "giro": 90}, {**buena, "giro": None},
            {**buena, "tono": "azul"}, {**buena, "tono": True}, {**buena, "croma": 0.4},
            {"esquema": "analogos", "tono": None, "n": 2, "luz": 0.5, "croma": 0.14}, {"esquema": "analogos"},
        ):
            self.assertFalse(azar.receta_valida(mala), mala)
            self.assertIsNone(azar.leer_receta(mala), mala)

    def test_colores_de_hoy(self):
        a = azar.generar("#1c1c1c", (), random.Random(2))
        plano = {"tipo": "plano", "colores": ["#111111", "#222222"]}
        self.assertIs(azar.estilo_del_dia(plano, None, "trabajo"), plano)
        self.assertEqual(
            azar.estilo_del_dia(plano, a, "trabajo"),
            {"tipo": "degradado", "colores": a["trabajo"], "reparto": a["reparto"]},
        )
        self.assertEqual(azar.estilo_del_dia(plano, a, "descanso"), {"tipo": "degradado", "colores": a["descanso"]})
        cfg = config.config_por_defecto()
        j = estado.Jornada(azar=a)
        j.fijar_inicio(datetime(2026, 3, 2, 8))

        def leido(**cambios):
            datos = json.loads(json.dumps(j.a_dict(cfg)))
            datos["azar"].update(cambios)
            return estado.desde_dict(datos, cfg, j.inicio.date())[0].azar

        self.assertEqual(leido(), a)
        self.assertIsNone(leido(trabajo=["rojo"]))
        for reparto in (None, {}, {"pesos": [1], "cruces": []}, {"pesos": [1] * 9, "cruces": [0.5] * 8},
                        {"pesos": [0] * len(a["trabajo"]), "cruces": a["reparto"]["cruces"]}):
            self.assertIsNone(leido(reparto=reparto), reparto)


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


    def test_un_estilo_retocado_a_mano_conserva_el_reparto_si_encaja(self):
        reparto = {"pesos": [1, 1], "cruces": [0.6]}
        estilo = {"tipo": "degradado", "colores": ["#111111", "#222222"], "reparto": reparto}
        self.assertEqual(config.normalizar_config({"estilo_trabajo": estilo})["estilo_trabajo"], estilo)
        for malo in ({**estilo, "colores": ["#111111"] * 3}, {**estilo, "reparto": "ancho"}):
            self.assertNotIn("reparto", config.normalizar_config({"estilo_trabajo": malo})["estilo_trabajo"])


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
