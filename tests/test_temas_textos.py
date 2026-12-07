import ast
import glob
import json
import os
import re
import tempfile
import unittest

from barraj import config, gastos, monitores, temas, textos
from tests.test_referencia import RUTA

# Nombre del token en la 2.1.1 -> nombre actual
ANTIGUOS = {
    "bg": "fondo", "fg": "texto", "campo": "superficie", "tenue": "texto_tenue", "aviso": "error",
    "tooltip_bg": "tooltip_fondo", "tooltip_fg": "tooltip_texto",
    "burbuja_bg": "burbuja_fondo", "burbuja_fg": "burbuja_texto",
}
RAIZ = os.path.dirname(config.__file__)


class Temas(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(RUTA, encoding="utf-8") as f:
            cls.antes = json.load(f)

    def test_mismos_colores_que_la_2_1_1_salvo_por_contraste(self):
        for nombre, colores in self.antes["temas"]["ui"].items():
            for token, color in colores.items():
                if (nombre, token) in {("claro", "tenue"), ("oscuro", "tenue"), ("oscuro", "acento_texto")}:
                    continue                # no llegaban a 4,5:1
                self.assertEqual(temas.TEMAS[nombre][ANTIGUOS.get(token, token)], color, (nombre, token))
        for nombre, color in self.antes["temas"]["barra"].items():
            self.assertEqual(temas.fondo_barra(nombre), color)

    def test_mismas_paletas(self):
        actuales = {textos.tx(f"paleta.{p}"): list(c) for p, c in temas.PALETAS.items()}
        self.assertEqual(actuales, self.antes["paletas"])

    def test_tema_incompleto_se_rechaza(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "malo.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump({"tokens": {"fondo": "#ffffff", "texto": "negro"}}, f)
            with self.assertRaises(ValueError) as e:
                temas.leer_tema(ruta)
            self.assertIn("texto", str(e.exception))


    def test_los_temas_incluidos_son_los_que_se_pueden_elegir(self):
        self.assertEqual(set(config.TEMAS_APP) - {"sistema", "propio"}, set(temas.TEMAS) - {"propio"})


class Textos(unittest.TestCase):
    def test_todas_las_claves_usadas_existen_y_ninguna_sobra(self):
        usadas, prefijos = set(), set()
        for ruta in glob.glob(os.path.join(RAIZ, "*.py")) + glob.glob(os.path.join(RAIZ, "..", "*.pyw")):
            with open(ruta, encoding="utf-8") as f:
                arbol = ast.parse(f.read())
            for n in ast.walk(arbol):
                if isinstance(n, ast.Call) and getattr(n.func, "id", "") == "tx" and n.args:
                    a = n.args[0]
                    if isinstance(a, ast.Constant):
                        usadas.add(a.value)
                    elif isinstance(a, ast.JoinedStr):
                        prefijos.add(a.values[0].value)
        with open(os.path.join(RAIZ, "web", "pagina.js"), encoding="utf-8") as f:
            js = f.read()
        usadas |= set(re.findall(r'\bt\("([^"]+)"[,)]', js))
        prefijos |= set(re.findall(r'"(\w+\.)"(?: \+|[,)])', js))
        self.assertEqual(usadas - set(textos.ES), set())
        sobran = {k for k in textos.ES if k not in usadas and not any(k.startswith(p) for p in prefijos)}
        self.assertEqual(sobran, set())

    def test_hay_etiqueta_para_cada_opcion(self):
        for prefijo, valores in (
            ("estilo", config.ESTILOS_COLOR), ("hito", config.TIPOS_HITO), ("curva", config.CURVAS),
            ("tema_app", config.TEMAS_APP), ("tema_barra", config.TEMAS_BARRA), ("paleta", temas.PALETAS),
            ("origen", config.ORIGENES_COLOR), ("burbuja", config.COLORES_BURBUJA),
            ("posicion", config.POSICIONES_AVISO), ("brillo_modo", config.MODOS_BRILLO),
            ("celebracion", config.CELEBRACIONES), ("monitor_modo", monitores.MODOS_MONITOR),
            ("monitor_pista", monitores.MODOS_MONITOR), ("periodicidad", gastos.PERIODICIDADES),
            ("sueldo", gastos.TIPOS_SUELDO), ("reparto", gastos.REPARTOS),
        ):
            for v in valores:
                self.assertIn(f"{prefijo}.{v}", textos.ES)

    def test_las_variables_del_usuario_no_se_tocan(self):
        self.assertIn("{salida}", textos.tx("fabrica.quedan_10"))
        self.assertIn("{restante}", textos.tx("avisos.frases_pista"))
        self.assertFalse(re.search(r"[{}]", textos.tx("barra.favoritos", n=3)))


if __name__ == "__main__":
    unittest.main()
