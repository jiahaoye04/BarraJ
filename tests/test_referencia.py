"""La 3.0 calcula y pinta exactamente lo mismo que la 2.1.1."""

import json
import os
import unittest
from types import SimpleNamespace

from barraj import animacion, color, config, emojis, estado, pintor, tiempo, zigzag
from tests import casos

RUTA = os.path.join(os.path.dirname(__file__), "referencia", "2.1.1.json")


def _jornada(inicio, tramos, cfg, momento, hitos) -> dict:
    j = estado.Jornada(inicio=inicio, tramos=list(tramos))
    objetivo = cfg["horario"][0] * 60.0
    exp = tiempo.exponente(cfg["progreso"], cfg["curva"])
    datos = (inicio, j.tramos, objetivo, exp, 1920, momento)
    segmentos, px = tiempo.calcular_segmentos(*datos)
    trabajado = j.trabajado(momento)
    return {
        "descanso": j.descanso(momento),
        "trabajado": trabajado,
        "restante": objetivo - trabajado,
        "progreso": max(0.0, min(1.0, trabajado / objetivo)),
        "segmentos": [
            (a, b, _a_2x(color.estilo_para_tema(_desde_2x(cfg[f"estilo_{m}"]), "oscuro", cfg["atenuacion"])))
            for a, b, m in segmentos
        ],
        "px": px,
        "marcas": tiempo.calcular_marcas(*datos),
        "recta_final": tiempo.en_recta_final(objetivo - trabajado, cfg["recta_final_min"]),
        "hitos": [tiempo.hito_cumplido(h, trabajado, objetivo) for h in hitos],
        "datos": j.datos(momento, objetivo),
        "tooltip": j.texto_tooltip(momento, objetivo),
        "resumen": j.resumen(momento),
    }


NUEVAS = (
    "empezar_sola",                                                             # 3.0
    "origen_color", "favoritos", "tema_propio", "burbuja_color", "burbuja_fondo",     # 3.1
    "monitor_modo", "monitor_fijo", "monitores_cadena",                         # 3.2
    "horario", "excepciones", "aviso_horario", "margen_min", "escritorio_remoto",    # 4.1
)


def _a_2x(estilo: dict) -> dict:
    return {"tipo": estilo["tipo"], "c1": estilo["colores"][0], "c2": estilo["colores"][1]}


def _desde_2x(estilo: dict) -> dict:
    return {"tipo": estilo["tipo"], "colores": [estilo["c1"], estilo["c2"]]}


def api_actual() -> SimpleNamespace:
    api = SimpleNamespace()
    for modulo in (animacion, color, config, emojis, pintor, tiempo, zigzag):
        for nombre in dir(modulo):
            if not nombre.startswith("_"):
                setattr(api, nombre, getattr(modulo, nombre))

    # La referencia usa el formato de la 2.x: dos colores (c1 y c2) por estilo.
    def normalizar_config(datos, base=None):
        c = config.normalizar_config(datos, config.normalizar_config(base) if base else None)
        c["duracion_min"] = c["horario"][0]     # la 2.x tenía la misma todos los días
        for clave in NUEVAS:
            c.pop(clave)
        for clave in ("estilo_trabajo", "estilo_descanso"):
            c[clave] = _a_2x(c[clave])
        return c

    def estilo_para_tema(estilo, tema, atenuacion):
        return _a_2x(color.estilo_para_tema(_desde_2x(estilo), tema, atenuacion))

    class PintorBarra(pintor.PintorBarra):
        def pintar(self, ancho, alto, fondo, segmentos, *resto):
            segmentos = [(a, b, _desde_2x(e)) for a, b, e in segmentos]
            return super().pintar(ancho, alto, fondo, segmentos, *resto)

    # Los casos de jornadas usan el formato de la 2.x, pero con la duración ya en el horario
    api.jornada = lambda inicio, tramos, cfg, momento, hitos: _jornada(
        inicio, tramos, {**cfg, "horario": [cfg["duracion_min"]] * 7}, momento, hitos)
    api.normalizar_config = normalizar_config
    api.estilo_para_tema = estilo_para_tema
    api.PintorBarra = PintorBarra
    api.temas = lambda: None            # tienen su propia prueba
    api.paletas = lambda: None
    return api


class Referencia(unittest.TestCase):
    maxDiff = 2000

    @classmethod
    def setUpClass(cls):
        with open(RUTA, encoding="utf-8") as f:
            cls.esperado = json.load(f)
        cls.actual = casos.calcular(api_actual())

    def test_mismos_resultados_que_la_2_1_1(self):
        self.assertEqual(set(self.esperado), set(self.actual))
        for clave in sorted(set(self.esperado) - {"temas", "paletas"}):
            with self.subTest(clave):
                antes, ahora = self.esperado[clave], self.actual[clave]
                if clave == "pintor":       # desde la 3.1 los degradados van en OKLCH
                    antes, ahora = ([h for i, h in enumerate(x) if i % 12 < 3] for x in (antes, ahora))
                self.assertEqual(antes, ahora)


if __name__ == "__main__":
    unittest.main()
