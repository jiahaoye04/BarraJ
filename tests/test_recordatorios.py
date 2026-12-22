"""Cuándo avisa cada recordatorio, qué se recuerda y dónde se marca. Datos inventados."""

import json
import os
import unittest
from datetime import date, datetime, timedelta

from barraj import recordatorios as rec, rutas
from tests.test_estado import ConCarpeta, ocupado

DIA = datetime(2026, 3, 11)         # miércoles
MANIANA = "2026-03-12"


def h(hora: int, minuto: int = 0, segundo: int = 0, dia: int = 11) -> datetime:
    return datetime(2026, 3, dia, hora, minuto, segundo)


def uno(**cambios) -> dict:
    return {
        "id": "r", "nombre": "Reunión", "hora": "13:00", "antelaciones": [10, 1], "repite": "una",
        "fecha": "2026-03-11", "activo": True, **cambios,
    }


def agenda(*lista, mirado=h(8)) -> rec.Agenda:
    return rec.Agenda({"recordatorios": list(lista or [uno()])}, {"mirado": mirado.isoformat()})


def avisos(a: rec.Agenda, ahora: datetime) -> tuple[list[str], list[str]]:
    ventanas, perdidas = a.avanzar(ahora)
    return [rec.texto_aviso(c, ahora) for c in ventanas], [c.nombre for c in perdidas]


def reiniciar(a: rec.Agenda) -> rec.Agenda:
    return rec.Agenda(a.datos, json.loads(json.dumps(a.estado_a_json())))


class Avisos(unittest.TestCase):
    def test_cada_antelacion_una_vez_segundo_a_segundo(self):
        a, vistos = agenda(uno(antelaciones=[10, 1, 0])), []
        ahora = h(12, 45)
        while ahora < h(13, 20):
            for texto in avisos(a, ahora)[0]:
                vistos.append((f"{ahora:%H:%M:%S}", texto))
            ahora += timedelta(seconds=1)
        self.assertEqual(vistos, [
            ("12:50:00", "Reunión en 10 min"), ("12:59:00", "Reunión en 1 min"), ("13:00:00", "Reunión: ahora")])

    def test_el_texto_va_con_el_reloj(self):
        cita = rec.Cita("r", "Reunión", h(13))
        for ahora, texto in (
            (h(11, 30), "Reunión en 1 h 30 min"), (h(12, 50, 59), "Reunión en 10 min"),
            (h(12, 59, 59), "Reunión en 1 min"), (h(13, 0, 59), "Reunión: ahora"),
            (h(13, 5, 1), "Reunión: empezó hace 5 min"),
        ):
            self.assertEqual(rec.texto_aviso(cita, ahora), texto)

    def test_apagado_no_avisa(self):
        self.assertEqual(avisos(agenda(uno(activo=False)), h(12, 55)), ([], []))

    def test_repeticiones(self):
        dias = agenda(uno(repite="dias", dias=[0, 4], antelaciones=[0]), mirado=h(8, dia=9))
        diario = agenda(uno(repite="diario", antelaciones=[0]), mirado=h(8, dia=9))
        for a, esperados in ((dias, [9, 13, 16]), (diario, list(range(9, 17)))):
            salen = [d for d in range(9, 17) if (a.avanzar(h(12, dia=d)), a.avanzar(h(13, dia=d)))[1][0]]
            self.assertEqual(salen, esperados)

    def test_la_antelacion_puede_caer_el_dia_anterior(self):
        a = agenda(uno(hora="0:05", fecha=MANIANA), mirado=h(23))
        self.assertEqual(avisos(a, h(23, 55))[0], ["Reunión en 10 min"])
        a = agenda(uno(fecha=MANIANA, antelaciones=[1440]))
        self.assertEqual(avisos(a, h(13))[0], ["Reunión en 24 h"])

    def test_uno_recien_puesto_no_reclama_lo_que_ya_ha_pasado(self):
        a = rec.Agenda({"recordatorios": [uno(repite="diario")]})       # sin estado anterior
        self.assertEqual(avisos(a, h(17)), ([], []))
        self.assertEqual(avisos(a, h(12, 50, dia=12))[0], ["Reunión en 10 min"])


class AlVolver(unittest.TestCase):
    """Equipo suspendido, sesión bloqueada o BarraJ cerrada: para la agenda es lo mismo."""

    def test_solo_el_ultimo_que_tocaba(self):
        self.assertEqual(avisos(agenda(uno(antelaciones=[30, 10, 1])), h(12, 55)), (["Reunión en 5 min"], []))
        a = agenda()
        self.assertEqual(avisos(a, h(13, 5)), (["Reunión: empezó hace 5 min"], []))
        self.assertEqual(avisos(a, h(13, 6)), ([], []))

    def test_a_partir_de_una_hora_ya_no_sale_la_ventana(self):
        self.assertEqual(avisos(agenda(), h(14)), (["Reunión: empezó hace 1 h"], []))
        self.assertEqual(avisos(agenda(), h(14, 0, 1)), ([], ["Reunión"]))

    def test_tras_un_fin_de_semana_uno_por_recordatorio(self):
        a = agenda(uno(repite="diario"), uno(id="d", nombre="Dentista", hora="8:58", fecha="2026-03-16"),
                   mirado=h(18, dia=13))
        ventanas, perdidas = a.avanzar(h(9, dia=16))
        self.assertEqual([c.nombre for c in ventanas], ["Dentista"])
        self.assertEqual([c.inicio for c in perdidas], [h(13, dia=15)])
        self.assertEqual(rec.texto_perdidas(perdidas, h(9, dia=16)), "Mientras no estabas: Reunión (ayer, 13:00)")

    def test_texto_de_los_perdidos(self):
        citas = [rec.Cita("b", "Médico", h(9, 5)), rec.Cita("a", "Reunión", h(13)), rec.Cita("c", "Cena", h(21, dia=9))]
        self.assertEqual(rec.texto_perdidas(citas[1:2], h(15)), "Mientras no estabas: Reunión (13:00)")
        self.assertEqual(rec.texto_perdidas(citas, h(15)),
                         "Mientras no estabas: Cena (9 de marzo, 21:00), Médico (9:05) y Reunión (13:00)")


class Memoria(unittest.TestCase):
    def test_reiniciar_no_repite_lo_avisado(self):
        a = agenda()
        a.avanzar(h(12, 50))
        a = reiniciar(a)
        self.assertEqual(avisos(a, h(12, 52)), ([], []))
        self.assertEqual(avisos(a, h(12, 59))[0], ["Reunión en 1 min"])
        self.assertEqual(avisos(reiniciar(a), h(13, 30)), ([], []))

    def test_posponer_repite_aunque_haya_pasado_la_hora_y_sobrevive_a_reiniciar(self):
        a = agenda()
        cita = a.avanzar(h(12, 59))[0][0]
        a.posponer(cita, h(12, 59, 30))
        a = reiniciar(a)
        self.assertEqual(avisos(a, h(13, 4, 29)), ([], []))
        self.assertEqual(avisos(a, h(13, 4, 30))[0], ["Reunión: empezó hace 4 min"])
        self.assertEqual(avisos(a, h(13, 30)), ([], []))
        a.posponer(cita, h(14, 10))         # mucho después sigue siendo una ventana
        self.assertEqual(avisos(a, h(14, 15))[0], ["Reunión: empezó hace 1 h 15 min"])

    def test_otra_antelacion_quita_la_pospuesta(self):
        a = agenda()
        cita = a.avanzar(h(12, 50))[0][0]
        a.posponer(cita, h(12, 57))
        self.assertEqual(avisos(a, h(12, 59))[0], ["Reunión en 1 min"])
        self.assertEqual(avisos(a, h(13, 2)), ([], []))

    def test_pospuesta_y_apagado_el_equipo(self):
        a = agenda()
        a.posponer(a.avanzar(h(12, 59))[0][0], h(12, 59))
        self.assertEqual(avisos(reiniciar(a), h(16)), ([], ["Reunión"]))

    def test_cambiar_la_hora_vuelve_a_avisar(self):
        a = agenda()
        cita = a.avanzar(h(12, 59))[0][0]
        a.datos = rec.normalizar({"recordatorios": [uno(hora="14:00")]})
        self.assertFalse(a.vigente(cita))
        self.assertEqual(avisos(a, h(13, 50))[0], ["Reunión en 10 min"])

    def test_un_cambio_de_hora_no_repite_ni_se_atasca(self):
        a = agenda(uno(hora="2:30", repite="diario", antelaciones=[0]), mirado=h(1))
        self.assertEqual(len(a.avanzar(h(2, 30))[0]), 1)
        self.assertEqual(avisos(a, h(2, 0)), ([], []))      # a las 3:00 vuelven a ser las 2:00
        self.assertEqual(avisos(a, h(2, 30)), ([], []))
        self.assertEqual(len(a.avanzar(h(2, 30, dia=12))[0]), 1)
        a = agenda(uno(antelaciones=[0]))                   # el reloj estaba un año adelantado
        a.estado["mirado"] = datetime(2027, 3, 11)
        a.avanzar(h(12))
        self.assertEqual(avisos(a, h(13))[0], ["Reunión: ahora"])

    def test_los_de_una_vez_se_borran_al_dia_siguiente(self):
        a = agenda(uno(), uno(id="d", repite="diario"))
        a.avanzar(h(23, 59))
        self.assertFalse(a.limpiar(h(23, 59)))
        self.assertFalse(a.limpiar(h(0, dia=12), abiertas={"r"}))       # su ventana sigue ahí
        self.assertTrue(a.limpiar(h(0, dia=12)))
        self.assertEqual([r["id"] for r in a.datos["recordatorios"]], ["d"])

    def test_no_se_borra_uno_pospuesto_a_medianoche(self):
        a = agenda(uno(hora="23:58", antelaciones=[0]))
        a.posponer(a.avanzar(h(23, 58))[0][0], h(23, 58))
        self.assertFalse(a.limpiar(h(0, 1, dia=12)))
        self.assertEqual(avisos(a, h(0, 3, dia=12))[0], ["Reunión: empezó hace 5 min"])
        self.assertTrue(a.limpiar(h(0, 3, dia=12)))

    def test_lo_avisado_no_se_acumula(self):
        a = agenda(uno(repite="diario"))
        for d in range(11, 25):
            a.avanzar(h(13, dia=d))
            a.limpiar(h(13, dia=d))
        self.assertLessEqual(len(a.estado["citas"]), 3)

    def test_quedan_avisos_hoy(self):
        a = agenda()
        self.assertTrue(a.quedan(h(12)))
        self.assertFalse(a.quedan(h(12, 59)))
        a.posponer(rec.Cita("r", "Reunión", h(13)), h(13))
        self.assertTrue(a.quedan(h(13)))
        self.assertFalse(agenda(uno(fecha=MANIANA)).quedan(h(12)))


class Ficheros(ConCarpeta):
    def setUp(self):
        super().setUp()
        os.makedirs(self.carpeta)

    def escribir(self, texto) -> None:
        with open(rutas.recordatorios(), "w", encoding="utf-8") as f:
            f.write(texto if isinstance(texto, str) else json.dumps(texto))

    def leer(self, ruta: str) -> dict:
        with open(ruta, encoding="utf-8") as f:
            return json.load(f)

    def danado(self) -> str:
        return os.path.join(self.carpeta, "recordatorios.danado.json")

    def test_sin_ficheros_no_se_crea_nada(self):
        a = rec.AgendaGuardada()
        self.assertEqual(a.datos, {"marcas": True, "recordatorios": []})
        self.assertFalse(a.recargar(h(9)))
        self.assertEqual(os.listdir(self.carpeta), [])

    def test_ida_y_vuelta(self):
        a = rec.AgendaGuardada()
        a.cambiar({"marcas": False, "recordatorios": [uno(), uno(id="s", repite="dias", dias=[1, 3])]}, h(9))
        cita = a.avanzar(h(12, 50))[0][0]
        a.posponer(cita, h(12, 50))
        a.guardar_estado()
        b = rec.AgendaGuardada()
        self.assertEqual((b.datos, b.estado), (a.datos, a.estado))
        self.assertFalse(b.recargar(h(12, 51)))

    def test_recarga_en_caliente(self):
        self.escribir({"recordatorios": [uno()]})
        a = rec.AgendaGuardada()
        self.escribir({"recordatorios": [uno(nombre="Otra cosa distinta", repite="diario")]})
        self.assertTrue(a.recargar(h(17)))
        self.assertEqual(a.datos["recordatorios"][0]["nombre"], "Otra cosa distinta")
        # Puesto a las 17:00, tras un reinicio no reclama el de las 13:00
        self.assertEqual(avisos(rec.AgendaGuardada(), h(17, 5)), ([], []))
        self.escribir('{"recordatorios": [')
        self.assertFalse(a.recargar(h(17)))
        self.assertEqual(len(a.datos["recordatorios"]), 1)

    def test_un_fichero_danado_deja_copia_antes_de_guardar(self):
        self.escribir('{"recordatorios": [')
        a = rec.AgendaGuardada()
        self.assertTrue(os.path.exists(self.danado()))
        os.remove(self.danado())
        a.cambiar({"recordatorios": [uno()]}, h(9))
        with open(self.danado(), encoding="utf-8") as f:
            self.assertEqual(f.read(), '{"recordatorios": [')
        self.assertEqual(len(self.leer(rutas.recordatorios())["recordatorios"]), 1)

    def test_lo_que_no_se_entiende_tambien_deja_copia(self):
        self.escribir({"recordatorios": [uno(), uno(id="x", hora="25:00")]})
        self.assertEqual(len(rec.AgendaGuardada().datos["recordatorios"]), 1)
        self.assertEqual(len(self.leer(self.danado())["recordatorios"]), 2)

    def test_lo_que_no_se_entiende_al_recargar_tambien_deja_copia(self):
        malo = uno(id="x", nombre="Dentista", fecha="24/12/2026")
        for nuevo in ({"recordatorios": [uno(), malo]}, [uno(), malo]):     # y sin el envoltorio
            with self.subTest(type(nuevo).__name__):
                self.escribir({"recordatorios": [uno()]})
                a = rec.AgendaGuardada()
                self.escribir(nuevo)
                self.assertFalse(a.recargar(h(9)))          # lo que se entiende es lo mismo
                self.assertTrue(a.cambiar({**a.datos, "marcas": False}, h(9)))
                self.assertEqual(self.leer(self.danado()), nuevo)
                self.assertEqual(len(self.leer(rutas.recordatorios())["recordatorios"]), 1)
                os.remove(self.danado())

    def test_escrito_a_mano_sin_que_de_tiempo_a_recargar(self):
        self.escribir({"recordatorios": [uno()]})
        a = rec.AgendaGuardada()
        self.escribir({"recordatorios": [uno(), uno(id="x", hora="25:00")]})
        with ocupado("recordatorios.json"):
            self.assertFalse(a.guardar_datos())
        a.guardar_datos()
        self.assertEqual(len(self.leer(self.danado())["recordatorios"]), 2)

    def test_lo_que_cambia_en_el_fichero_con_configurar_abierto(self):
        def de(*lista, marcas=True):
            return rec.normalizar({"marcas": marcas, "recordatorios": list(lista)})
        a, b, c = uno(id="a"), uno(id="b"), uno(id="c")
        a2, b2 = uno(id="a", hora="15:00"), uno(id="b", hora="16:00")
        # En la ventana se cambia uno; en el fichero, el otro, se añade c y se apagan las marcas
        self.assertEqual(rec.fundir(de(a, b), de(a2, b), de(a, b2, c, marcas=False)), de(a2, b2, c, marcas=False))
        # Si los dos tocan el mismo, manda la ventana, y lo borrado en cualquiera de los dos no vuelve
        self.assertEqual(rec.fundir(de(a, b), de(a2, b), de(b2, uno(id="a", hora="9:00"))), de(a2, b2))
        self.assertEqual(rec.fundir(de(a, b, c), de(a, b), de(a, c)), de(a))
        self.assertEqual(rec.fundir(de(a), de(c, a, marcas=False), de(a)), de(c, a, marcas=False))

    def test_normalizar(self):
        def leido(**cambios):
            lista = rec.normalizar({"recordatorios": [uno(**cambios)]})["recordatorios"]
            return lista[0] if lista else None
        for mal in ({"nombre": " "}, {"nombre": 3}, {"hora": "24:00"}, {"hora": None}, {"fecha": "31/2"},
                    {"fecha": None}, {"repite": "nunca"}, {"repite": "dias", "dias": [7]}, {"repite": "dias"}):
            self.assertIsNone(leido(**mal), mal)
        self.assertEqual(leido(hora="9.05")["hora"], "09:05")
        self.assertEqual(leido(antelaciones=[1, 60, 1, -5, "x"])["antelaciones"], [60, 1])
        self.assertEqual(leido(antelaciones=[])["antelaciones"], [0])
        self.assertEqual(leido(antelaciones=None)["antelaciones"], [10, 1])
        self.assertEqual(leido(repite="dias", dias=[4, 0, 4])["dias"], [0, 4])
        repetidos = rec.normalizar({"recordatorios": [uno(), uno(), uno(id=None), uno(id=None)]})["recordatorios"]
        self.assertEqual(len({r["id"] for r in repetidos}), 4)
        for nada in (None, [], {"recordatorios": 3}, {"recordatorios": [1, None]}):
            self.assertEqual(rec.normalizar(nada), {"marcas": True, "recordatorios": []})
        self.assertEqual(rec.normalizar_estado({"mirado": "x", "citas": {"r": {}, "r|2026": 1}}),
                         {"mirado": None, "citas": {}})


class Marcas(unittest.TestCase):
    def marcas(self, tramos, ahora, hora="13:00", horas=8, **cambios):
        datos = rec.normalizar({"recordatorios": [uno(hora=hora)], **cambios})
        return [px for px, _ in rec.marcas(datos, tramos[0][0], tramos, horas * 3600, 1.0, 1000, ahora)]

    def test_donde_cae_sin_descansos(self):
        self.assertEqual(self.marcas([(h(9), "trabajo")], h(10)), [500])
        self.assertEqual(self.marcas([(h(9), "trabajo")], h(15)), [500])     # y se queda donde estaba

    def test_se_mueve_con_los_descansos(self):
        tramos = [(h(9), "trabajo"), (h(10), "descanso")]
        self.assertEqual(self.marcas(tramos, h(11)), [444])                 # 4 de 9 horas
        self.assertEqual(self.marcas(tramos, h(12)), [400])                 # 4 de 10

    def test_fuera_de_la_jornada_no_hay_marca(self):
        t = [(h(9), "trabajo")]
        self.assertEqual(self.marcas(t, h(10), "8:59"), [])
        self.assertEqual(self.marcas(t, h(10), "17:01"), [])
        # Con una hora de descanso, la salida es a las 18:00 y ya cabe
        self.assertEqual(len(self.marcas([*t, (h(10), "descanso"), (h(11), "trabajo")], h(12), "17:01")), 1)

    def test_se_pueden_apagar(self):
        self.assertEqual(self.marcas([(h(9), "trabajo")], h(10), marcas=False), [])

    def test_pasada_la_medianoche(self):
        datos = rec.normalizar({"recordatorios": [uno(hora="1:00", repite="diario")]})
        t = [(h(21), "trabajo")]
        self.assertEqual([px for px, _ in rec.marcas(datos, h(21), t, 8 * 3600, 1.0, 1000, h(22))], [500])


class Sitio(unittest.TestCase):
    LIMITES = (0, 0, 1000, 500)

    def test_apiladas_de_abajo_arriba(self):
        self.assertEqual(rec.apilar([(200, 90), (300, 90)], 500, 490, self.LIMITES, 10), [(400, 400), (350, 300)])

    def test_no_se_salen_del_monitor(self):
        self.assertEqual(rec.apilar([(200, 90)], 5, 490, self.LIMITES, 10), [(10, 400)])
        self.assertEqual(rec.apilar([(200, 90)], 995, 490, self.LIMITES, 10), [(790, 400)])
        self.assertEqual(rec.apilar([(200, 90)], -500, 490, (-1000, 0, 0, 500), 10), [(-600, 400)])

    def test_si_no_caben_siguen_al_lado(self):
        sitios = rec.apilar([(200, 90)] * 7, 300, 490, self.LIMITES, 10)
        self.assertEqual(sitios[4:], [(200, 0), (410, 400), (410, 300)])

    def test_las_burbujas_las_esquivan(self):
        pila = (400, 300, 600, 490)
        self.assertEqual(rec.esquivar((0, 400, 100, 40), pila, self.LIMITES, 22), (0, 400))
        self.assertEqual(rec.esquivar((450, 430, 100, 40), pila, self.LIMITES, 22), (450, 238))
        self.assertEqual(rec.esquivar((450, 430, 100, 40), None, self.LIMITES, 22), (450, 430))
        self.assertEqual(rec.esquivar((450, 430, 100, 40), (400, 30, 700, 490), self.LIMITES, 22), (278, 430))


class Proximo(unittest.TestCase):
    def texto(self, ahora, **cambios):
        r = rec.normalizar({"recordatorios": [uno(**cambios)]})["recordatorios"][0]
        return rec.texto_proximo(r, ahora)

    def test_dice_cuando_sale_el_siguiente(self):
        self.assertEqual(self.texto(h(9)), "Próximo aviso: hoy a las 12:50")
        self.assertEqual(self.texto(h(12, 55)), "Próximo aviso: hoy a las 12:59")
        self.assertEqual(self.texto(h(13)), "Ya no avisará: esa hora ha pasado")
        self.assertEqual(self.texto(h(13), repite="diario"), "Próximo aviso: mañana a las 12:50")
        self.assertEqual(self.texto(h(13), repite="dias", dias=[2]), "Próximo aviso: 18 de marzo a las 12:50")
        self.assertEqual(self.texto(h(9), fecha=date(2026, 6, 1).isoformat()), "Próximo aviso: 1 de junio a las 12:50")


if __name__ == "__main__":
    unittest.main()
