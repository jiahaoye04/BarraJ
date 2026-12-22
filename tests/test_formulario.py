import copy
import json
import os
import unittest
from datetime import date, datetime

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
        "cuentas": gastos.Cuentas(datos), "pagina": "", "empezar": True, "duracion": None, "hoy": HOY,
        **cambios,
    }
    return json.loads(json.dumps(formulario.datos_iniciales(**argumentos)))


class IdaYVuelta(unittest.TestCase):
    def test_guardar_sin_tocar_nada_no_cambia_nada(self):
        cfg = config.normalizar_config({
            "curva": "Suave", "horario": [510] * 4 + [360, 0, 0],
            "excepciones": {"2030-05-01": 0, "2030-12-24": 300}, "tema_app": "sakura", "monitor_modo": "cadena",
            "monitores_cadena": [ficha(DOS), ficha(UNO)], "visibilidad": "asomar",
        })
        f = iniciales(cfg, DATOS)["formulario"]
        r = formulario.validar(f, cfg, HOY)
        self.assertEqual(r["cfg"], cfg)
        self.assertEqual(r["gastos"], {**gastos.normalizar_gastos(DATOS), "horario": cfg["horario"]})
        self.assertEqual((r["inicio"], r["recordar"], r["con_windows"]), ("09:00", False, False))

    def test_los_gastos_de_fabrica_tambien_vuelven_igual(self):
        f = iniciales()["formulario"]
        self.assertEqual(formulario.validar(f, f["cfg"], HOY)["gastos"], {
            **gastos.normalizar_gastos(None), "horario": f["cfg"]["horario"]})

    def test_el_azar_pasa_tal_cual(self):
        azar = generar("#202020")
        f = iniciales(azar=azar)["formulario"]
        self.assertEqual(formulario.validar(f, f["cfg"], HOY)["azar"], azar)


class Validar(unittest.TestCase):
    def falla(self, cambiar, pagina, campo):
        f = iniciales(datos=DATOS)["formulario"]
        base = copy.deepcopy(f["cfg"])
        cambiar(f)
        with self.assertRaises(formulario.NoValido) as e:
            formulario.validar(f, base, HOY)
        self.assertEqual((e.exception.pagina, e.exception.campo), (pagina, campo))

    def test_dice_donde_esta_el_error(self):
        self.falla(lambda f: f.update(inicio="25:00"), "general", "inicio")
        for texto in ("0", "x", "25:00"):
            self.falla(lambda f: f.update(duracion=texto, solo_hoy=True), "general", "duracion")
        self.falla(lambda f: f["horario"].__setitem__(2, "99"), "general", "horario-2")
        self.falla(lambda f: f.update(excepciones=[{"fecha": "31/2", "horas": ""}]), "general", "fecha-0")
        self.falla(lambda f: f.update(excepciones=[{"fecha": "", "horas": "5"}]), "general", "fecha-0")
        self.falla(lambda f: f.update(excepciones=[{"fecha": "24/12", "horas": "x"}]), "general", "horas-0")
        self.falla(lambda f: f.update(excepciones=[{"fecha": "24/12", "horas": "5"}, {"fecha": "24-12", "horas": ""}]),
                   "general", "fecha-1")
        self.falla(lambda f: f["cfg"]["hitos"][1].update(valor="x"), "avisos", "hito-1")
        self.falla(lambda f: f["cfg"].update(celebracion="imagen", imagen_ruta="no.png"), "celebracion", "imagen")
        self.falla(lambda f: f["cfg"].update(celebracion="emojis_propios", emojis_propios=" "), "celebracion", "emojis")
        self.falla(lambda f: f["gastos"]["sueldo"].update(por_hora=""), "gastos", "por_hora")
        self.falla(lambda f: f.update(horario=[""] * 7), "general", "horario-0")      # con Mis gastos
        self.falla(lambda f: f["gastos"]["gastos"][0].update(precio="mucho"), "gastos", "importe-g")
        self.falla(lambda f: f["gastos"]["metas"][0].update(nombre=" "), "gastos", "nombre-m")

    def test_las_filas_vacias_se_ignoran(self):
        f = iniciales(datos=DATOS)["formulario"]
        f["cfg"]["hitos"].append({"tipo": "porcentaje", "valor": "", "mensaje": ""})
        f["gastos"]["gastos"].append({"id": "z", "nombre": "", "precio": "", "periodicidad": "mensual"})
        r = formulario.validar(f, f["cfg"], HOY)
        self.assertEqual(len(r["cfg"]["hitos"]), len(config.HITOS_DEF))
        self.assertEqual(len(r["gastos"]["gastos"]), 1)

    def test_apagado_no_exige_sueldo(self):
        f = iniciales()["formulario"]
        self.assertFalse(formulario.validar(f, f["cfg"], HOY)["gastos"]["activo"])

    def test_aparecer_con_cada_salto_necesita_saltos(self):
        f = iniciales()["formulario"]
        f["cfg"].update(visibilidad="salto", saltos=False)
        self.assertEqual(formulario.leer_cfg(f, f["cfg"], HOY)["visibilidad"], "auto")
        f["cfg"].update(saltos=True, brillo=True, brillo_modo="minutos")
        self.assertEqual(formulario.leer_cfg(f, f["cfg"], HOY)["visibilidad"], "salto")

    def test_la_vista_previa_aguanta_un_horario_a_medias(self):
        f = iniciales()["formulario"]
        for texto in ("x", "99", "8:"):
            f["horario"][0] = texto
            cfg = formulario.leer_cfg(f, f["cfg"], HOY)
            self.assertEqual(cfg["horario"], [480 if texto == "8:" else 510, 510, 510, 510, 510, 0, 0])


class Recordatorios(unittest.TestCase):
    """HOY es miércoles, 15 de mayo de 2030."""
    UNO = {"id": "u", "nombre": "Reunión", "hora": "13:00", "antelaciones": [10, 1], "repite": "una",
           "fecha": "2030-05-20", "dias": [], "activo": True}
    OTRO = {**UNO, "id": "o", "repite": "dias", "dias": [0, 2], "fecha": None, "activo": False}

    def formulario(self, *lista, **cambios):
        f = iniciales(agenda={"marcas": False, "recordatorios": list(lista or (self.UNO, self.OTRO))})["formulario"]
        if cambios:
            f["agenda"]["recordatorios"][0].update(cambios)
        return f

    def validar(self, f, previos=()):
        return formulario.validar(f, f["cfg"], HOY, HOY, previos)["agenda"]

    def test_ida_y_vuelta(self):
        f = self.formulario()
        self.assertEqual((f["agenda"]["recordatorios"][0]["fecha"], f["agenda"]["recordatorios"][0]["antelaciones"]),
                         ("20/5", "10, 1"))
        self.assertEqual(self.validar(f), {"marcas": False, "recordatorios": [self.UNO, self.OTRO]})

    def test_lo_que_se_escribe(self):
        r = self.validar(self.formulario(hora="9", fecha="14/5", antelaciones="5;60 0"))["recordatorios"][0]
        self.assertEqual((r["hora"], r["fecha"], r["antelaciones"]), ("09:00", "2031-05-14", [60, 5, 0]))
        self.assertEqual(self.validar(self.formulario(antelaciones=""))["recordatorios"][0]["antelaciones"], [0])
        f = self.formulario()
        f["agenda"]["recordatorios"].append({"id": "z", "nombre": "", "hora": "", "repite": "una"})
        self.assertEqual(len(self.validar(f)["recordatorios"]), 2)

    def test_dice_donde_esta_el_error(self):
        for cambios, campo in (
            ({"hora": "25"}, "hora-u"), ({"hora": ""}, "hora-u"), ({"nombre": " "}, "nombre-u"),
            ({"antelaciones": "diez"}, "antelaciones-u"), ({"antelaciones": "-1"}, "antelaciones-u"),
            ({"antelaciones": "2000"}, "antelaciones-u"), ({"fecha": "31/2"}, "fecha-u"),
            ({"fecha": "14/5/2030"}, "fecha-u"), ({"repite": "dias"}, "dias-u"),
        ):
            with self.assertRaises(formulario.NoValido, msg=cambios) as e:
                self.validar(self.formulario(**cambios))
            self.assertEqual((e.exception.pagina, e.exception.campo), ("recordatorios", campo))

    def test_uno_de_ayer_que_ya_estaba_no_impide_guardar(self):
        ayer = {**self.UNO, "fecha": "2030-05-14"}
        f = self.formulario(ayer)
        self.assertEqual(f["agenda"]["recordatorios"][0]["fecha"], "14/5/2030")
        self.assertEqual(self.validar(f, [ayer])["recordatorios"], [ayer])

    def test_que_hara_cada_uno(self):
        f = self.formulario(self.UNO, self.OTRO, {**self.UNO, "id": "m"})
        f["agenda"]["recordatorios"][2]["hora"] = "a medias"
        self.assertEqual(formulario.proximos_avisos(f["agenda"], datetime(2030, 5, 15, 9)), {
            "u": "Próximo aviso: 20 de mayo a las 12:50", "o": "Apagado"})


class HorasDeHoy(unittest.TestCase):
    """HOY es miércoles, con 8:30 en el horario de fábrica."""

    def validar(self, f):
        r = formulario.validar(f, f["cfg"], HOY)
        return r["duracion"], r["cfg"]["horario"][2]

    def test_siguen_al_horario_mientras_no_se_escriban(self):
        f = iniciales()["formulario"]
        self.assertEqual((f["duracion"], f["solo_hoy"]), ("8:30", False))
        f["horario"][2] = "6"
        self.assertEqual(self.validar(f), (360, 360))
        f["excepciones"] = [{"fecha": "15/5", "horas": "4:00"}]
        self.assertEqual(self.validar(f), (240, 360))

    def test_solo_hoy_no_toca_el_horario(self):
        f = iniciales()["formulario"]
        f.update(duracion="5:00", solo_hoy=True)
        self.assertEqual(self.validar(f), (300, 510))

    def test_una_jornada_en_curso_con_otra_duracion_la_conserva(self):
        f = iniciales(duracion=420)["formulario"]
        self.assertEqual((f["duracion"], f["solo_hoy"]), ("7:00", True))
        self.assertEqual(self.validar(f), (420, 510))
        self.assertFalse(iniciales(duracion=510)["formulario"]["solo_hoy"])

    def test_en_un_dia_sin_horas_propone_las_del_ultimo_que_las_tuvo(self):
        cfg = config.normalizar_config({"horario": [510] * 4 + [360, 0, 0]})
        f = iniciales(cfg, hoy=date(2030, 5, 18))["formulario"]         # sábado
        self.assertEqual(f["duracion"], "6:00")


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
        return formulario.calcular_gastos(f, ["8"] * 5 + ["", ""], gastos.Cuentas().estado, HOY)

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
