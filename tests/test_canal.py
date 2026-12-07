import os
import sys
import unittest
from unittest import mock

from barraj import canal


@unittest.skipUnless(sys.platform == "win32", "usa una tubería con nombre de Windows")
class Canal(unittest.TestCase):
    def abrir(self, primero):
        servidor = canal.Servidor(primero)
        self.addCleanup(servidor.cerrar)
        with mock.patch.dict(os.environ, servidor.entorno()):
            conexion = canal.conectar()
            self.assertNotIn(canal.VARIABLE, os.environ)        # la clave no la hereda nadie más
        self.addCleanup(conexion.close)
        return servidor, conexion

    def test_ida_y_vuelta(self):
        servidor, conexion = self.abrir({"tipo": "datos", "texto": "ñ 🎉"})
        self.assertEqual(canal.leer(conexion), {"tipo": "datos", "texto": "ñ 🎉"})
        canal.escribir(conexion, {"tipo": "lista"})
        self.assertEqual(servidor.recibidos.get(timeout=5), {"tipo": "lista"})
        servidor.enviar({"tipo": "al_frente"})
        self.assertEqual(canal.leer(conexion)["tipo"], "al_frente")

    def test_si_la_ventana_se_cierra_llega_none(self):
        servidor, conexion = self.abrir({})
        canal.leer(conexion)
        conexion.close()
        self.assertIsNone(servidor.recibidos.get(timeout=5))
        servidor.enviar({"tipo": "al_frente"})                  # no falla

    def test_si_la_barra_se_cierra_la_ventana_se_entera(self):
        servidor, conexion = self.abrir({})
        canal.leer(conexion)
        servidor.cerrar()
        with self.assertRaises(canal.ERRORES):
            canal.leer(conexion)

    def test_sin_la_clave_no_se_entra(self):
        servidor = canal.Servidor({"tipo": "datos"})
        self.addCleanup(servidor.cerrar)
        direccion = servidor.entorno()[canal.VARIABLE].partition(" ")[2]
        with mock.patch.dict(os.environ, {canal.VARIABLE: f"{'00' * 32} {direccion}"}):
            with self.assertRaises(Exception):
                canal.conectar()
        with mock.patch.dict(os.environ, servidor.entorno()):   # y la ventana sigue pudiendo entrar
            conexion = canal.conectar()
        self.addCleanup(conexion.close)
        self.assertEqual(canal.leer(conexion), {"tipo": "datos"})

    def test_cerrar_sin_que_nadie_conecte(self):
        servidor = canal.Servidor({})
        servidor.cerrar()
        self.assertIsNone(servidor.recibidos.get(timeout=5))


if __name__ == "__main__":
    unittest.main()
