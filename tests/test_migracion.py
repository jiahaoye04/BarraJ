import json
import os
import re
import tempfile
import unittest
from unittest import mock

from barraj import config, migracion, rutas

RAIZ = os.path.dirname(os.path.dirname(config.__file__))


class Migracion(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(rutas.usar_carpeta, None)
        rutas.usar_carpeta(None)
        entorno = mock.patch.dict(os.environ, {"APPDATA": tmp.name})
        entorno.start()
        self.addCleanup(entorno.stop)
        self.antigua = os.path.join(tmp.name, migracion.CARPETA_ANTIGUA)
        self.nueva = os.path.join(tmp.name, "BarraJ")

    def crear_antigua(self, **prefs) -> None:
        os.makedirs(self.antigua)
        for nombre, datos in (
            ("preferencias.json", {"altura": 7, **prefs}),
            ("estado.json", {"inicio": "2026-03-10T09:00:00", "config": {"altura": 6, **prefs}}),
        ):
            with open(os.path.join(self.antigua, nombre), "w", encoding="utf-8") as f:
                json.dump(datos, f)
        with open(os.path.join(self.antigua, "diagnostico.log"), "wb") as f:
            f.write(b"linea\r\n")

    def contenido(self, carpeta: str) -> dict:
        r = {}
        for nombre in os.listdir(carpeta):
            with open(os.path.join(carpeta, nombre), "rb") as f:
                r[nombre] = f.read()
        return r

    def test_copia_todo_y_deja_la_antigua(self):
        self.crear_antigua()
        antes = self.contenido(self.antigua)
        self.assertEqual(migracion.migrar(), "hecha")
        self.assertEqual(self.contenido(self.nueva), antes)
        self.assertEqual(self.contenido(self.antigua), antes)
        self.assertEqual(migracion.cargar_preferencias()["altura"], 7)
        self.assertEqual(sorted(os.listdir(os.path.dirname(self.nueva))), ["BarraJ", migracion.CARPETA_ANTIGUA])

    def test_solo_una_vez(self):
        self.crear_antigua()
        migracion.migrar()
        os.remove(os.path.join(self.nueva, "estado.json"))      # «Terminar»
        self.assertEqual(migracion.migrar(), "nada")
        self.assertFalse(os.path.exists(os.path.join(self.nueva, "estado.json")))

    def test_instalacion_nueva(self):
        self.assertEqual(migracion.migrar(), "nada")
        self.assertFalse(os.path.exists(self.nueva))

    def test_si_falla_sigue_con_la_antigua_intacta(self):
        self.crear_antigua()
        antes = self.contenido(self.antigua)
        with mock.patch("barraj.migracion.os.rename", side_effect=PermissionError):
            self.assertEqual(migracion.migrar(), "fallo")
        self.assertEqual(self.contenido(self.antigua), antes)
        self.assertEqual(os.listdir(os.path.dirname(self.nueva)), [migracion.CARPETA_ANTIGUA])
        self.assertEqual(migracion.cargar_preferencias()["altura"], 7)     # no arranca de fábrica
        rutas.usar_carpeta(None)
        self.assertEqual(migracion.migrar(), "hecha")                   # al siguiente arranque

    def test_restos_de_un_intento_anterior(self):
        self.crear_antigua()
        os.makedirs(self.nueva + ".migrando")
        with open(os.path.join(self.nueva + ".migrando", "estado.json"), "w") as f:
            f.write("a medias")
        self.assertEqual(migracion.migrar(), "hecha")
        self.assertEqual(self.contenido(self.nueva), self.contenido(self.antigua))

    def test_la_imagen_de_la_carpeta_de_datos_se_sigue(self):
        self.crear_antigua(imagen_ruta=os.path.join(self.antigua, "gato.png"))
        migracion.migrar()
        esperado = os.path.join(self.nueva, "gato.png")
        self.assertEqual(migracion.cargar_preferencias()["imagen_ruta"], esperado)
        with open(rutas.estado(), encoding="utf-8") as f:
            self.assertEqual(json.load(f)["config"]["imagen_ruta"], esperado)

    def test_fichero_danado_se_copia_tal_cual(self):
        self.crear_antigua()
        with open(os.path.join(self.antigua, "preferencias.json"), "w") as f:
            f.write("{rota")
        self.assertEqual(migracion.migrar(), "hecha")
        self.assertEqual(self.contenido(self.nueva), self.contenido(self.antigua))


class NombreUnificado(unittest.TestCase):
    def test_los_nombres_antiguos_solo_estan_en_la_migracion(self):
        patron = re.compile(r"barra_jornada|barra de jornada|BarraJornada|cerrar_jornada|(?<!_)jornada\.bat", re.I)
        permitidos = {"migracion.py", "BarraJ-cerrar.bat"}
        for carpeta in (RAIZ, os.path.join(RAIZ, "barraj")):
            for nombre in os.listdir(carpeta):
                if nombre in permitidos or not nombre.endswith((".py", ".pyw", ".bat", ".json", ".spec")):
                    continue
                with open(os.path.join(carpeta, nombre), encoding="utf-8") as f:
                    self.assertIsNone(patron.search(f.read()), nombre)


if __name__ == "__main__":
    unittest.main()
