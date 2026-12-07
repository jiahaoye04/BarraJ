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
    objetivo = cfg["duracion_min"] * 60.0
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
            (a, b, color.estilo_para_tema(cfg[f"estilo_{m}"], "oscuro", cfg["atenuacion"]))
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


def api_actual() -> SimpleNamespace:
    api = SimpleNamespace()
    for modulo in (animacion, color, config, emojis, pintor, tiempo, zigzag):
        for nombre in dir(modulo):
            if not nombre.startswith("_"):
                setattr(api, nombre, getattr(modulo, nombre))
    api.jornada = _jornada

    def normalizar_config(datos, base=None):
        if base is not None:
            base = {"empezar_sola": False, **base}
        c = config.normalizar_config(datos, base)
        c.pop("empezar_sola")               # nueva en la 3.0
        return c

    api.normalizar_config = normalizar_config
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
                self.assertEqual(self.esperado[clave], self.actual[clave])


if __name__ == "__main__":
    unittest.main()
