import copy
import json
import os
import unittest
from datetime import date

from barraj import config, formulario, gastos, ventana
from barraj.azar import generar
from barraj.monitores import Monitor, ficha

HOY = date(2030, 5, 15)             # miércoles
UNO = Monitor(r"\\.\DISPLAY1", (0, 0, 1920, 1080), (0, 0, 1920, 1040), 96, True)
DOS = Monitor(r"\\.\DISPLAY2", (-1280, 0, 0, 1024), (-1280, 0, 0, 984), 96, False)
DATOS = {
    "activo": True, "sueldo": {"tipo": "hora", "por_hora": 1000, "neto": 0},
    "horario": [480, 480, 480, 480, 480, 0, 0], "dia_inicio": 1,
    "gastos": [{"id": "g", "nombre": "Gimnasio", "precio": 3000, "periodicidad": "mensual"}],
    "metas": [{"id": "m", "nombre": "Cascos", "importe": 12000, "fecha": "2030-08"}],
}


def iniciales(cfg=None, datos=None, **cambios) -> dict:
    cfg = cfg or config.normalizar_config({"curva": "Media"})
    argumentos = {
        "cfg": cfg, "azar": None, "inicio": "09:00", "con_windows": False, "monitores": [UNO, DOS],
        "cuentas": gastos.Cuentas(datos), "pagina": "", "empezar": True, "en_curso": False, "hoy": HOY,
        **cambios,
    }
    return json.loads(json.dumps(formulario.datos_iniciales(**argumentos)))


class IdaYVuelta(unittest.TestCase):
    def test_guardar_sin_tocar_nada_no_cambia_nada(self):
        cfg = config.normalizar_config({
            "curva": "Suave", "duracion_min": 450, "tema_app": "sakura", "monitor_modo": "cadena",
            "monitores_cadena": [ficha(DOS), ficha(UNO)], "visibilidad": "asomar",
        })
        f = iniciales(cfg, DATOS)["formulario"]
        r = formulario.validar(f, cfg)
        self.assertEqual(r["cfg"], cfg)
        self.assertEqual(r["gastos"], gastos.normalizar_gastos(DATOS))
        self.assertEqual((r["inicio"], r["recordar"], r["con_windows"]), ("09:00", False, False))

    def test_los_gastos_de_fabrica_tambien_vuelven_igual(self):
        f = iniciales()["formulario"]
        self.assertEqual(formulario.validar(f, f["cfg"])["gastos"], gastos.normalizar_gastos(None))

    def test_el_azar_pasa_tal_cual(self):
        azar = generar("#202020")
        f = iniciales(azar=azar)["formulario"]
        self.assertEqual(formulario.validar(f, f["cfg"])["azar"], azar)


class Validar(unittest.TestCase):
    def falla(self, cambiar, pagina, campo):
        f = iniciales(datos=DATOS)["formulario"]
        base = copy.deepcopy(f["cfg"])
        cambiar(f)
        with self.assertRaises(formulario.NoValido) as e:
            formulario.validar(f, base)
        self.assertEqual((e.exception.pagina, e.exception.campo), (pagina, campo))

    def test_dice_donde_esta_el_error(self):
        self.falla(lambda f: f.update(inicio="25:00"), "general", "inicio")
        self.falla(lambda f: f.update(duracion="0"), "general", "duracion")
        self.falla(lambda f: f["cfg"]["hitos"][1].update(valor="x"), "avisos", "hito-1")
        self.falla(lambda f: f["cfg"].update(celebracion="imagen", imagen_ruta="no.png"), "celebracion", "imagen")
        self.falla(lambda f: f["cfg"].update(celebracion="emojis_propios", emojis_propios=" "), "celebracion", "emojis")
        self.falla(lambda f: f["gastos"]["sueldo"].update(por_hora=""), "gastos", "por_hora")
        self.falla(lambda f: f["gastos"].update(horario=[""] * 7), "gastos", "horario-0")
        self.falla(lambda f: f["gastos"]["horario"].__setitem__(2, "99"), "gastos", "horario-2")
        self.falla(lambda f: f["gastos"]["gastos"][0].update(precio="mucho"), "gastos", "importe-g")
        self.falla(lambda f: f["gastos"]["metas"][0].update(nombre=" "), "gastos", "nombre-m")

    def test_las_filas_vacias_se_ignoran(self):
        f = iniciales(datos=DATOS)["formulario"]
        f["cfg"]["hitos"].append({"tipo": "porcentaje", "valor": "", "mensaje": ""})
        f["gastos"]["gastos"].append({"id": "z", "nombre": "", "precio": "", "periodicidad": "mensual"})
        r = formulario.validar(f, f["cfg"])
        self.assertEqual(len(r["cfg"]["hitos"]), len(config.HITOS_DEF))
        self.assertEqual(len(r["gastos"]["gastos"]), 1)

    def test_apagado_no_exige_sueldo(self):
        f = iniciales()["formulario"]
        self.assertFalse(formulario.validar(f, f["cfg"])["gastos"]["activo"])

    def test_aparecer_con_cada_salto_necesita_saltos(self):
        f = iniciales()["formulario"]
        f["cfg"].update(visibilidad="salto", saltos=False)
        self.assertEqual(formulario.leer_cfg(f, f["cfg"])["visibilidad"], "auto")
        f["cfg"].update(saltos=True, brillo=True, brillo_modo="minutos")
        self.assertEqual(formulario.leer_cfg(f, f["cfg"])["visibilidad"], "salto")

    def test_la_vista_previa_aguanta_una_duracion_a_medias(self):
        f = iniciales()["formulario"]
        antes = f["cfg"]["duracion_min"]
        for texto in ("", "x", "99"):
            f["duracion"] = texto
            self.assertEqual(formulario.leer_cfg(f, f["cfg"])["duracion_min"], antes)


class Pagina(unittest.TestCase):
    def test_lo_que_escribe_el_usuario_no_puede_cerrar_el_script(self):
        malo = "</script><script>alert(1)</script>/*CODIGO*/"
        datos = iniciales(datos={**DATOS, "gastos": [
            {"id": "g", "nombre": malo, "precio": 100, "periodicidad": "mensual"}]})
        html = ventana.pagina(datos)
        self.assertNotIn(malo, html)
        self.assertNotIn("<script>alert", html)
        inicio = html.index('id="datos">') + len('id="datos">')
        leido = json.loads(html[inicio:html.index("</script>", inicio)])
        self.assertEqual(leido["formulario"]["gastos"]["gastos"][0]["nombre"], malo)

    def test_no_pide_nada_a_internet(self):
        for nombre in os.listdir(ventana.CARPETA_WEB):
            with open(os.path.join(ventana.CARPETA_WEB, nombre), encoding="utf-8") as f:
                self.assertNotRegex(f.read(), r"https?://|url\(|@import")

    def test_aspecto_y_temas_van_en_json(self):
        cfg = config.normalizar_config({"tema_app": "oscuro", "estilo_trabajo": {
            "tipo": "movimiento", "colores": ["#ff0000", "#0000ff"]}})
        a = json.loads(json.dumps(formulario.aspecto(cfg, None)))
        self.assertEqual((a["tema"], a["base"]), ("oscuro", "oscuro"))
        self.assertEqual(len(a["barra"]["trabajo"]["tira"]), formulario.MUESTRAS)
        self.assertEqual(set(formulario.muestras_temas(cfg)), set(config.TEMAS_APP))
        json.dumps(formulario.opciones())

    def test_monitores_con_uno_desconectado(self):
        lejos = {"nombre": r"\\.\DISPLAY9", "ancho": 800, "alto": 600}
        lista = formulario.describir_monitores([UNO, DOS], {"monitor_fijo": lejos, "monitores_cadena": []})
        self.assertEqual([m["numero"] for m in lista], ["2", "1", "9"])
        self.assertIsNone(lista[2]["limites"])


class Calcular(unittest.TestCase):
    def calcular(self, **cambios):
        f = formulario.gastos_a_formulario(gastos.normalizar_gastos({**DATOS, **cambios}))
        return formulario.calcular_gastos(f, gastos.Cuentas().estado, HOY)

    def test_sin_sueldo_no_hay_resumen(self):
        self.assertIsNone(self.calcular(sueldo={"tipo": "hora", "por_hora": 0, "neto": 0})["resumen"])

    def test_cada_gasto_en_tiempo_de_trabajo(self):
        r = self.calcular()
        self.assertEqual(r["partidas"]["g"]["tiempo"], "3 h")
        self.assertEqual(r["resumen"]["periodo"], "Del 1 de mayo al 31 de mayo")
        self.assertEqual(r["resumen"]["deficit"], "")
        self.assertIn("40", r["metas"]["m"]["nota"])        # 120 € entre mayo, junio y julio

    def test_deficit(self):
        r = self.calcular(sueldo={"tipo": "periodo", "por_hora": 0, "neto": 2000})
        self.assertIn("10", r["resumen"]["deficit"])
        self.assertTrue(r["metas"]["m"]["alerta"])


class Burbujas(unittest.TestCase):
    def test_todas_las_plantillas_se_rellenan(self):
        gasto = {"nombre": "Música", "tipo": "gasto"}
        meta = {"nombre": "Cascos", "tipo": "meta", "k": 1, "n": 3}

        class Fijo:
            def __init__(self, n):
                self.n = n

            def randint(self, _a, b):
                self.maximo = b
                return min(self.n, b)

        for tipo, partidas in (
            ("empieza", [gasto]), ("empieza", [meta]), ("pagado", [gasto]), ("pagado", [gasto, gasto, gasto]),
            ("cuota", [meta]), ("conseguida", [{"nombre": "Cascos"}]), ("todo", []), ("fuera", [gasto, gasto]),
        ):
            for n in (1, 2, 3):
                azar = Fijo(n)
                texto = gastos.texto_aviso({"tipo": tipo, "partidas": partidas, "segundos": 4320}, azar)
                self.assertNotRegex(texto, r"[{}]|None")
                self.assertGreaterEqual(azar.maximo, 2)
                if partidas:
                    self.assertIn(partidas[0]["nombre"], texto)
        self.assertIn("Música, Música y Música", gastos.texto_aviso(
            {"tipo": "pagado", "partidas": [gasto] * 3, "segundos": 0}))


if __name__ == "__main__":
    unittest.main()
