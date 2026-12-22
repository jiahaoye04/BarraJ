"""Mis gastos: importes, periodos, sorteo, bolsas de horas, metas y avisos. Datos inventados."""

import json
import os
import random
import tempfile
import unittest
from datetime import date, datetime, timedelta

from barraj import gastos as g, rutas

LUNES = date(2026, 6, 1)            # junio de 2026 empieza en lunes: 22 laborables, 176 h


def datos(**cambios) -> dict:
    """10 €/h y 8 h de lunes a viernes: 1.760 € en junio."""
    base = {
        "activo": True, "sueldo": {"tipo": "hora", "por_hora": 1000},
        "gastos": [
            {"id": "a", "nombre": "Alquiler", "precio": 40000, "periodicidad": "mensual"},
            {"id": "b", "nombre": "Bono", "precio": 2000, "periodicidad": "mensual"},
            {"id": "c", "nombre": "Cuota", "precio": 6000, "periodicidad": "trimestral"},
        ],
    }
    return {**base, **cambios}


def meta(ident="m", importe=12000, fecha=None, nombre="Cascos") -> dict:
    return {"id": ident, "nombre": nombre, "importe": importe, "fecha": fecha}


def cuentas(semilla=1, **cambios) -> g.Cuentas:
    return g.Cuentas(datos(**cambios), None, random.Random(semilla))


def trabajar(c: g.Cuentas, dia: date, horas: float, desde: int = 9) -> list[dict]:
    inicio = int(datetime(dia.year, dia.month, dia.day, desde).timestamp())
    c.registrar(dia, [[inicio, inicio + int(horas * 3600)]])
    return c.avanzar(dia)


def tipos(avisos: list[dict]) -> list[str]:
    return [a["tipo"] for a in avisos]


class Importes(unittest.TestCase):
    def test_leer(self):
        for texto, centimos in (
            ("12", 1200), ("12,5", 1250), ("12.50", 1250), ("1.600", 160000), ("1.600,50 €", 160050),
            ("1.234.567", 123456700 if 123456700 <= g.IMPORTE_MAX else None), ("0,1", 10), ("8,995", 900),
        ):
            if centimos is None:
                with self.assertRaises(ValueError):
                    g.leer_importe(texto)
            else:
                self.assertEqual(g.leer_importe(texto), centimos, texto)
        for malo in ("", "-3", "abc", "1,2,3", "inf", "1e5", "."):
            with self.assertRaises(ValueError, msg=malo):
                g.leer_importe(malo)

    def test_formatear(self):
        self.assertEqual(g.formatear_importe(160050), "1.600,50 €")
        self.assertEqual(g.formatear_importe(1200), "12 €")
        self.assertEqual(g.formatear_importe(-5), "-0,05 €")

    def test_ida_y_vuelta(self):
        for c in (1, 99, 100, 123456, 99999999):
            self.assertEqual(g.leer_importe(g.formatear_importe(c)), c)


class Periodos(unittest.TestCase):
    def test_dia_de_inicio(self):
        self.assertEqual(g.periodo_de(date(2026, 6, 10), 1), (date(2026, 6, 1), date(2026, 7, 1)))
        self.assertEqual(g.periodo_de(date(2026, 1, 10), 25), (date(2025, 12, 25), date(2026, 1, 25)))
        self.assertEqual(g.periodo_de(date(2026, 12, 25), 25), (date(2026, 12, 25), date(2027, 1, 25)))

    def test_dia_31_en_meses_cortos(self):
        self.assertEqual(g.periodo_de(date(2026, 2, 28), 31), (date(2026, 2, 28), date(2026, 3, 31)))
        self.assertEqual(g.periodo_de(date(2026, 2, 27), 31), (date(2026, 1, 31), date(2026, 2, 28)))

    def test_encadenan_sin_huecos(self):
        for inicio in (1, 15, 29, 30, 31):
            p = g.periodo_de(date(2024, 1, 1), inicio)
            for _ in range(40):
                siguiente = g.periodo_de(p[1], inicio)
                self.assertEqual(siguiente[0], p[1])
                self.assertEqual(g.periodo_de(p[1] - timedelta(days=1), inicio), p)
                p = siguiente

    def test_tarifa(self):
        p = g.periodo_de(LUNES, 1)
        self.assertAlmostEqual(g.tarifa(g.normalizar_gastos(datos()), p) * 3600, 1000)
        neto = g.normalizar_gastos(datos(sueldo={"tipo": "periodo", "neto": 176000}))
        self.assertAlmostEqual(g.tarifa(neto, p) * 3600, 1000)
        self.assertAlmostEqual(g.ingreso_previsto(neto, p), 176000)

    def test_parte_proporcional(self):
        p = g.periodo_de(LUNES, 1)
        costes = {x: g.coste_periodo({"precio": 1200, "periodicidad": x}, p) for x in g.PERIODICIDADES}
        self.assertEqual(costes, {"semanal": 5143, "mensual": 1200, "trimestral": 400, "anual": 100})

    def test_periodos_hasta(self):
        diciembre = g.periodo_de(date(2026, 12, 7), 1)
        self.assertEqual(g.periodos_hasta(diciembre, "2027-03", 1), 3)
        self.assertEqual(g.periodos_hasta(diciembre, "2026-01", 1), 1)      # ya pasó
        self.assertEqual(g.mes_tras(diciembre, 3, 1), "2027-03")


class Horas(unittest.TestCase):
    def test_los_descansos_no_cuentan(self):
        d = datetime(2026, 6, 1, 9)
        tramos = [(d, "trabajo"), (d + timedelta(hours=2), "descanso"), (d + timedelta(hours=3), "trabajo")]
        t = g.tramos_trabajo(tramos, d + timedelta(hours=5))
        self.assertEqual(sum(b - a for a, b in t), 4 * 3600)

    def test_reabrir_con_la_misma_hora_no_cuenta_dos_veces(self):
        c = cuentas()
        trabajar(c, LUNES, 2)
        c.cerrar_dia()                  # Terminar, y vuelta a empezar a las 9
        trabajar(c, LUNES, 3)
        self.assertEqual(c.directo(LUNES), 3 * 3600)
        c.cerrar_dia()
        trabajar(c, LUNES, 1, desde=15)
        self.assertEqual(c.directo(LUNES), 4 * 3600)

    def test_se_autocompleta_lo_que_falta(self):
        c = cuentas(horario=[510] * 4 + [360, 0, 0])
        viernes = date(2026, 6, 5)
        for i in range(4):
            trabajar(c, LUNES + timedelta(days=i), 8.5)
        trabajar(c, viernes, 4)
        self.assertEqual(c.resumen(viernes)["auto_s"], 0)           # el día en curso no
        c.avanzar(viernes + timedelta(days=3))
        self.assertEqual(c.resumen(viernes + timedelta(days=3))["auto_s"], 2 * 3600)

    def test_las_autocompletadas_no_pagan(self):
        c = cuentas()
        c.avanzar(LUNES)
        c.avanzar(LUNES + timedelta(days=4))
        r = c.resumen(LUNES + timedelta(days=4))
        self.assertAlmostEqual(r["ganado"], 4 * 8000)
        self.assertEqual(r["pagado"], 0)


class Sorteo(unittest.TestCase):
    def test_cambia_de_un_periodo_a_otro_y_dentro_no(self):
        ordenes = set()
        for semilla in range(30):
            c = cuentas(semilla)
            trabajar(c, LUNES, 1)
            orden = list(c.estado["orden"])
            trabajar(c, LUNES, 8)
            self.assertEqual(c.estado["orden"], orden)
            ordenes.add(tuple(orden))
        self.assertEqual(len(ordenes), 6)

    def test_un_gasto_nuevo_no_mueve_lo_pagado(self):
        for semilla in range(30):
            c = cuentas(semilla)
            trabajar(c, LUNES, 3)
            con_dinero = [p["id"] for p in c.partidas() if p["pagado"] > 0]
            nuevos = datos()["gastos"] + [
                {"id": "z", "nombre": "Nuevo", "precio": 1000, "periodicidad": "mensual"}]
            c.cambiar_datos(datos(gastos=nuevos))
            c.avanzar(LUNES)
            self.assertEqual(c.estado["orden"][:len(con_dinero)], con_dinero)
            self.assertIn("z", c.estado["orden"])

    def test_lo_pagado_es_lo_ganado_en_directo(self):
        c = cuentas()
        trabajar(c, LUNES, 5)
        self.assertAlmostEqual(sum(p["pagado"] for p in c.partidas()), 5000)
        self.assertAlmostEqual(c.resumen(LUNES)["partidas"]["b"]["segundos"], 2 * 3600)


class Avisos(unittest.TestCase):
    def simular_mes(self, c: g.Cuentas, dias: int = 22, paso: float = 0.25) -> list[dict]:
        avisos, dia = [], LUNES
        while dias:
            if dia.weekday() < 5:
                for i in range(1, int(8 / paso) + 1):
                    avisos += trabajar(c, dia, i * paso)
                c.cerrar_dia()
                dias -= 1
            dia += timedelta(days=1)
        return avisos

    def test_un_mes_entero(self):
        avisos = self.simular_mes(cuentas())
        self.assertEqual(tipos(avisos).count("todo"), 1)
        self.assertEqual(sorted(p["id"] for a in avisos if a["tipo"] == "pagado" for p in a["partidas"]),
                         ["a", "b", "c"])
        self.assertEqual(sorted(a["partidas"][0]["id"] for a in avisos if a["tipo"] == "empieza"),
                         ["a", "b", "c"])
        self.assertNotIn("fuera", tipos(avisos))

    def test_uno_de_menos_de_cinco_minutos_solo_avisa_al_final(self):
        c = cuentas(gastos=[{"id": "x", "nombre": "Chicle", "precio": 50, "periodicidad": "mensual"}])
        self.assertEqual(c.avanzar(LUNES), [])
        self.assertEqual(tipos(trabajar(c, LUNES, 0.1)), ["pagado", "todo"])

    def test_el_aviso_de_empezar_dice_lo_que_queda(self):
        c = cuentas(gastos=[{"id": "x", "nombre": "Bono", "precio": 2000, "periodicidad": "mensual"}])
        avisos = c.avanzar(LUNES)
        self.assertEqual(tipos(avisos), ["empieza"])
        self.assertAlmostEqual(avisos[0]["segundos"], 2 * 3600)
        self.assertEqual(trabajar(c, LUNES, 1), [])

    def test_descanso_retroactivo_no_repite_avisos(self):
        c = cuentas(gastos=[{"id": "x", "nombre": "Bono", "precio": 2000, "periodicidad": "mensual"}])
        c.avanzar(LUNES)
        self.assertEqual(tipos(trabajar(c, LUNES, 2)), ["pagado", "todo"])
        self.assertEqual(trabajar(c, LUNES, 1.9), [])
        self.assertEqual(trabajar(c, LUNES, 2.1), [])


class Vacaciones(unittest.TestCase):
    def test_paga_solo_lo_que_no_da_tiempo(self):
        # 440 € al mes = 44 h. Vuelve el lunes 29: quedan 16 h por delante.
        c = cuentas()
        c.avanzar(LUNES)
        vuelta = date(2026, 6, 29)
        avisos = c.avanzar(vuelta)
        self.assertAlmostEqual(c.estado["auto_usado"], 28 * 3600, delta=1)
        self.assertLessEqual(tipos(avisos).count("fuera"), 1)
        self.assertAlmostEqual(c.resumen(vuelta)["pagado"], 28000, delta=1)
        self.assertNotIn("fuera", tipos(c.avanzar(vuelta)))         # una sola vez

    def test_si_da_tiempo_no_toca_la_bolsa(self):
        c = cuentas()
        c.avanzar(LUNES)
        c.avanzar(date(2026, 6, 15))
        self.assertEqual(c.estado["auto_usado"], 0)

    def test_mes_entero_fuera(self):
        c = cuentas()
        c.avanzar(LUNES)
        avisos = c.avanzar(date(2026, 7, 1))
        fuera = [a for a in avisos if a["tipo"] == "fuera"]
        self.assertEqual(len(fuera), 1)
        self.assertEqual({p["id"] for p in fuera[0]["partidas"]}, {"a", "b", "c"})
        self.assertEqual(c.resumen(date(2026, 7, 1))["pagado"], 0)

    def test_estrenarlo_a_fin_de_mes_no_avisa_de_vacaciones(self):
        self.assertLessEqual(set(tipos(cuentas().avanzar(date(2026, 6, 29)))), {"empieza"})


class Metas(unittest.TestCase):
    def test_cuota_con_fecha(self):
        c = cuentas(metas=[meta(fecha="2026-09")])
        avisos = []
        for dia in (date(2026, 6, 1), date(2026, 7, 1), date(2026, 8, 3), date(2026, 9, 1)):
            avisos += c.avanzar(dia)
            if dia.month < 9:
                p = next(p for p in c.partidas() if p["tipo"] == "meta")
                self.assertEqual((p["coste"], p["k"], p["n"]), (4000, dia.month - 5, 3))
        self.assertEqual(tipos(avisos).count("conseguida"), 1)
        self.assertEqual(c.estado["metas"]["m"]["ahorrado"], 12000)
        self.assertNotIn("m", [p["id"] for p in c.partidas()])

    def test_la_ultima_cuota_en_directo(self):
        c = cuentas(gastos=[], metas=[meta(importe=3000, fecha="2026-07")])
        c.avanzar(LUNES)
        self.assertEqual(tipos(trabajar(c, LUNES, 3)), ["conseguida", "todo"])
        self.assertEqual(trabajar(c, LUNES, 4), [])

    def test_no_cabe(self):
        # Sobran 1.320 € al mes y pide 5.000 € para julio.
        c = cuentas(metas=[meta(importe=500000, fecha="2026-07")])
        c.avanzar(LUNES)
        m = c.resumen(LUNES)["metas"]["m"]
        self.assertFalse(m["cabe"])
        self.assertEqual(m["cuota"], 176000 - 44000)
        self.assertEqual(m["estimada"], "2026-10")                  # 4 periodos

    def test_una_meta_no_quita_a_los_gastos(self):
        c = cuentas(gastos=[{"id": "a", "nombre": "Alquiler", "precio": 200000, "periodicidad": "mensual"}],
                    metas=[meta(fecha="2026-09")])
        c.avanzar(LUNES)
        r = c.resumen(LUNES)
        self.assertTrue(r["deficit"])
        self.assertEqual(list(r["partidas"]), ["a"])
        self.assertEqual((r["metas"]["m"]["cabe"], r["metas"]["m"]["estimada"]), (False, None))

    def test_sin_fecha(self):
        # Sobran 1.320 €; el 25 % son 330 €.
        c = cuentas(metas=[meta(importe=90000)])
        c.avanzar(LUNES)
        self.assertEqual(c.resumen(LUNES)["metas"]["m"]["estimada"], "2026-09")
        c.avanzar(date(2026, 7, 1))
        self.assertEqual(c.estado["metas"]["m"]["ahorrado"], 33000)

    def test_repartos(self):
        self.assertEqual(g.repartir(100, [80, 80], "prioridad"), [80, 20])
        self.assertEqual(g.repartir(100, [80, 80], "igual"), [50, 50])
        self.assertEqual(g.repartir(100, [10, 200, 200], "igual"), [10, 45, 45])
        self.assertEqual(g.repartir(-5, [10], "igual"), [0])
        self.assertEqual(g.repartir(1000, [10, 20], "igual"), [10, 20])


class Robustez(unittest.TestCase):
    def test_apagado_o_sin_sueldo(self):
        self.assertEqual(cuentas(activo=False).avanzar(LUNES), [])
        self.assertFalse(g.Cuentas({"activo": True}).activo)
        self.assertIsNone(g.simular({}, None, LUNES))

    def test_apagarlo_unos_meses_no_ahorra_solo(self):
        c = cuentas(metas=[meta(importe=900000)])
        c.avanzar(LUNES)
        c.cambiar_datos(datos(activo=False, metas=[meta(importe=900000)]))
        c.cambiar_datos(datos(metas=[meta(importe=900000)]))
        c.avanzar(date(2026, 10, 1))
        self.assertEqual(c.estado["metas"]["m"]["ahorrado"], 0)

    def test_cambiar_el_dia_de_inicio(self):
        c = cuentas()
        trabajar(c, date(2026, 6, 10), 2)
        c.cambiar_datos(datos(dia_inicio=5))
        c.avanzar(date(2026, 6, 10))
        self.assertEqual(c.estado["periodo"], ["2026-06-05", "2026-07-05"])
        self.assertEqual(c.directo(date(2026, 6, 10)), 2 * 3600)

    def test_datos_que_no_valen(self):
        n = g.normalizar_gastos({
            "horario": [1], "dia_inicio": 99, "sueldo": 3, "metas": "x",
            "gastos": [{"nombre": " ", "precio": 1}, {"nombre": "A", "precio": 0}, 7,
                       {"id": "i", "nombre": "B", "precio": 5}, {"id": "i", "nombre": "C", "precio": 5}],
        })
        self.assertEqual((n["dia_inicio"], n["horario"][0], n["metas"]), (31, 480, []))
        self.assertEqual([x["nombre"] for x in n["gastos"]], ["B", "C"])
        self.assertNotEqual(n["gastos"][0]["id"], n["gastos"][1]["id"])

    def test_un_estado_roto_conserva_lo_que_vale(self):
        e = g.normalizar_estado({
            "periodo": "x", "directo": {"2026-06-01": [[1, 5], "y"]}, "orden": 3,
            "metas": {"m": {"ahorrado": 500}}, "cuotas": {"m": {}}, "auto_usado": None,
        })
        self.assertIsNone(e["periodo"])
        self.assertEqual(e["directo"], {"2026-06-01": [[1, 5]]})
        self.assertEqual(e["metas"]["m"]["ahorrado"], 500)

    def test_guardar_y_cargar(self):
        with tempfile.TemporaryDirectory() as carpeta:
            rutas.usar_carpeta(carpeta)
            try:
                c = cuentas(metas=[meta(fecha="2026-09"), meta("n")])
                trabajar(c, LUNES, 3)
                self.assertTrue(g.guardar_datos(c) and g.guardar_estado(c))
                otra = g.cargar(c.datos["horario"])
                self.assertEqual((otra.datos, otra.estado), (c.datos, c.estado))
                self.assertEqual(otra.avanzar(LUNES), [])
                with open(rutas.gastos(), "w", encoding="utf-8") as f:
                    f.write("{roto")
                self.assertFalse(g.cargar([480] * 7).activo)
                self.assertTrue(os.path.exists(os.path.join(carpeta, "gastos.danado.json")))
            finally:
                rutas.usar_carpeta(None)

    def test_simular_no_toca_nada(self):
        c = cuentas()
        trabajar(c, LUNES, 3)
        antes = json.dumps(c.estado)
        r = g.simular(datos(gastos=[]), c.estado, LUNES)
        self.assertEqual(r["total"], 0)
        self.assertEqual(json.dumps(c.estado), antes)
        json.dumps(r)


if __name__ == "__main__":
    unittest.main()
