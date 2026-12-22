"""El horario semanal, las fechas sueltas y el paso desde la 4.0. Datos inventados."""

import copy
import json
import os
import shutil
import unittest
from datetime import date, datetime, timedelta
from unittest import mock

from barraj import config, estado, gastos, horario as h, migracion, rutas
from tests.test_estado import ConCarpeta, ocupado

REFERENCIA = os.path.join(os.path.dirname(__file__), "referencia", "4.0.0")
LUNES, VIERNES, SABADO = date(2026, 3, 9), date(2026, 3, 13), date(2026, 3, 14)


def cfg(semana=(510, 510, 510, 510, 360, 0, 0), **excepciones) -> dict:
    return {"horario": list(semana), "excepciones": {k[1:].replace("_", "-"): v for k, v in excepciones.items()}}


class CadaDia(unittest.TestCase):
    def test_la_de_su_dia(self):
        self.assertEqual([h.minutos_de(cfg(), LUNES + timedelta(days=i)) for i in range(7)],
                         [510, 510, 510, 510, 360, 0, 0])

    def test_otra_fecha_manda_sobre_el_dia_de_la_semana(self):
        c = cfg(f2026_03_09=300, f2026_03_10=0, f2026_03_14=120)
        self.assertEqual([h.minutos_de(c, d) for d in (LUNES, date(2026, 3, 10), SABADO)], [300, 0, 120])

    def test_sin_horas_propone_las_del_ultimo_dia_que_las_tuvo(self):
        self.assertEqual(h.duracion_propuesta(cfg(), SABADO), 360)
        self.assertEqual(h.duracion_propuesta(cfg(f2026_03_09=0), LUNES), 360)
        self.assertEqual(h.duracion_propuesta(cfg([0] * 7), LUNES), h.DURACION_DE_RESERVA)

    def test_las_de_la_bandeja_incluyen_el_horario_y_la_puesta(self):
        self.assertEqual(h.duraciones_para_hoy(cfg(), 405), [240, 300, 360, 405, 420, 480, 510])


class Fechas(unittest.TestCase):
    HOY = date(2026, 12, 22)

    def test_leer(self):
        for texto, fecha in (
            ("24/12", date(2026, 12, 24)), (" 24-12 ", date(2026, 12, 24)), ("6.1", date(2027, 1, 6)),
            ("1/11", date(2026, 11, 1)), ("1/10", date(2027, 10, 1)), ("24/12/27", date(2027, 12, 24)),
            ("24/12/2025", date(2025, 12, 24)), ("29/2", date(2028, 2, 29)),
        ):
            self.assertEqual(h.leer_fecha(texto, self.HOY), fecha, texto)
        for malo in ("", "24", "31/2", "0/5", "24/13", "a/b", "1/2/3/4", "24/12/20266", "24/12/-5", "1/1/99999999999", "99999999999/1"):
            with self.assertRaises(ValueError, msg=malo):
                h.leer_fecha(malo, self.HOY)

    def test_lo_que_se_ensena_se_lee_igual_cualquier_dia(self):
        for salto in range(0, 400, 7):
            hoy = self.HOY + timedelta(days=salto)
            for dias in range(-120, 900, 11):
                fecha = hoy + timedelta(days=dias)
                self.assertEqual(h.leer_fecha(h.formatear_fecha(fecha, hoy), hoy), fecha)
        self.assertEqual(h.formatear_fecha(date(2026, 12, 24), self.HOY), "24/12")
        self.assertEqual(h.formatear_fecha(date(2028, 2, 29), self.HOY), "29/2/2028")

    def test_caducan_a_los_60_dias(self):
        justas = {(self.HOY - timedelta(days=d)).isoformat(): 0 for d in (61, 60, 1, -300)}
        self.assertEqual(list(h.sin_caducadas(justas, self.HOY)), list(justas)[1:])


class Configuracion(unittest.TestCase):
    def test_valida_clave_a_clave(self):
        base = config.normalizar_config({"horario": [60] * 7, "excepciones": {"2026-12-24": 300}})
        for malo in (None, "x", [480] * 6, [480] * 6 + ["8"], [480] * 6 + [1441], [True] * 7):
            self.assertEqual(config.normalizar_config({"horario": malo}, base)["horario"], [60] * 7, malo)
        c = config.normalizar_config({"excepciones": {"2026-12-25": 0, "ayer": 5, "2026-12-26": "x"}}, base)
        self.assertEqual(c["excepciones"], {"2026-12-25": 0})
        a_mano = {"24/12/2026": "5:00", "2026-12-25": "", "24/12": 300, "26/12/2026": "25:00"}
        c = config.normalizar_config({"excepciones": a_mano}, base)
        self.assertEqual(c["excepciones"], {"2026-12-24": 300, "2026-12-25": 0})
        self.assertEqual(config.normalizar_config({"excepciones": 3}, base)["excepciones"], {"2026-12-24": 300})

    def test_una_duracion_de_antes_es_de_lunes_a_viernes(self):
        self.assertEqual(config.normalizar_config({"duracion_min": 450})["horario"], [450] * 5 + [0, 0])
        self.assertEqual(config.normalizar_config({"duracion_min": 450, "horario": [60] * 7})["horario"], [60] * 7)


class Desde40(ConCarpeta):
    """Con los ficheros que escribe la 4.0.0 de verdad (datos inventados)."""

    def setUp(self):
        super().setUp()
        shutil.copytree(REFERENCIA, self.carpeta)

    def leer(self, nombre) -> dict:
        with open(os.path.join(self.carpeta, nombre), encoding="utf-8") as f:
            return json.load(f)

    def contenido(self) -> dict:
        r = {}
        for nombre in os.listdir(REFERENCIA):
            with open(os.path.join(self.carpeta, nombre), "rb") as f:
                r[nombre] = f.read()
        return r

    def cambiar(self, nombre, **cambios) -> None:
        with open(os.path.join(self.carpeta, nombre), "w", encoding="utf-8") as f:
            json.dump({**self.leer_original(nombre), **cambios}, f)

    @staticmethod
    def leer_original(nombre) -> dict:
        with open(os.path.join(REFERENCIA, nombre), encoding="utf-8") as f:
            return json.load(f)

    def test_manda_el_horario_de_mis_gastos_si_se_cambio(self):
        p = migracion.cargar_preferencias()
        self.assertEqual(p["horario"], [510, 510, 510, 510, 360, 0, 0])
        self.assertFalse(p["aviso_horario"])            # la tarifa es la misma
        guardadas = self.leer("preferencias.json")
        self.assertEqual((guardadas["version"], guardadas["horario"]), (4, p["horario"]))
        self.assertNotIn("duracion_min", guardadas)
        self.assertEqual(migracion.cargar_preferencias(), p)

    def test_no_se_pierde_nada_mas(self):
        antes, p = self.leer_original("preferencias.json"), migracion.cargar_preferencias()
        for clave, valor in antes.items():
            if clave not in ("version", "duracion_min", "curva", "favoritos"):
                self.assertEqual(p[clave], valor, clave)
        self.assertIsNone(p["curva"])                   # era la automática de 8:00
        cuentas = gastos.cargar(p["horario"])
        for clave, valor in self.leer_original("gastos.json").items():
            if clave != "version":
                self.assertEqual(cuentas.datos[clave], valor, clave)
        self.assertEqual(self.leer("gastos_estado.json"), self.leer_original("gastos_estado.json"))

    def test_si_era_el_de_fabrica_la_duracion_de_lunes_a_viernes(self):
        self.cambiar("gastos.json", horario=[480] * 5 + [0, 0])
        self.cambiar("preferencias.json", duracion_min=450)
        p = migracion.cargar_preferencias()
        self.assertEqual(p["horario"], [450] * 5 + [0, 0])
        self.assertTrue(p["aviso_horario"])             # el sueldo por hora sale de ahí
        self.assertTrue(migracion.cargar_preferencias()["aviso_horario"])       # hasta que se cuente

    def test_sin_cambio_de_tarifa_o_sin_mis_gastos_no_hay_aviso(self):
        self.cambiar("gastos.json", horario=[480] * 5 + [0, 0])
        self.assertFalse(migracion.cargar_preferencias()["aviso_horario"])      # 8:00, como antes
        self.cambiar("gastos.json", horario=[480] * 5 + [0, 0], activo=False)
        self.cambiar("preferencias.json", duracion_min=450)
        self.assertFalse(migracion.cargar_preferencias()["aviso_horario"])

    def test_una_curva_elegida_a_mano_se_queda(self):
        self.cambiar("preferencias.json", curva="Fuerte")
        self.assertEqual(migracion.cargar_preferencias()["curva"], "Fuerte")

    def test_la_jornada_en_curso_no_se_mueve(self):
        p = migracion.cargar_preferencias()             # los viernes, 6:00
        jornada, dia = estado.cargar(p, VIERNES)
        self.assertEqual(jornada.duracion_min, 420)     # hoy se había puesto a mano 7:00
        self.assertEqual((dia["altura"], dia["curva"], dia["horario"]), (8, None, p["horario"]))        # Media, la de 7:00
        self.assertEqual(jornada.trabajado(datetime(2026, 3, 13, 12, 30)), 220 * 60)
        self.assertTrue(estado.guardar(jornada, dia))
        self.assertEqual(estado.cargar(p, VIERNES), (jornada, dia))

    def test_los_favoritos_se_convierten_todos(self):
        self.assertEqual(
            migracion.cargar_preferencias()["favoritos"],
            [{"esquema": "acento", "tono": 205, "giro": 150, "croma": 0.16}],
        )
        viejos = [
            {"esquema": e, "tono": 15 * i, "n": n, "luz": 0.5, "croma": 0.11 + 0.01 * (i % 8)}
            for i, (e, n) in enumerate(
                (("analogos", 2), ("analogos", 3), ("analogos", 4), ("triadico", 2), ("triadico", 3),
                 ("dividido", 3), ("dividido", 4)) * 3 + (("analogos", 2),) * 3)
        ]
        self.assertEqual(len(viejos), config.FAVORITOS_MAX)
        shutil.copytree(REFERENCIA, self.carpeta, dirs_exist_ok=True)
        self.cambiar("preferencias.json", favoritos=viejos)
        nuevos = migracion.cargar_preferencias()["favoritos"]
        self.assertEqual([f["tono"] for f in nuevos], [f["tono"] for f in viejos])
        self.assertEqual({(v["esquema"], n["esquema"]) for v, n in zip(viejos, nuevos)},
                         {("analogos", "vecinos"), ("triadico", "acento"), ("dividido", "acento")})
        self.assertEqual(self.leer("preferencias.json")["favoritos"], nuevos)
        self.assertEqual(migracion.cargar_preferencias()["favoritos"], nuevos)

    def test_los_colores_de_hoy_no_cambian(self):
        p, antes = migracion.cargar_preferencias(), self.leer_original("estado.json")["azar"]
        hoy = estado.cargar(p, VIERNES)[0].azar
        self.assertEqual((hoy["trabajo"], hoy["descanso"]), (antes["trabajo"], antes["descanso"]))
        self.assertNotIn("reparto", hoy)                # se sigue pintando como en la 4.0
        self.assertEqual(hoy["receta"], p["favoritos"][0])

    def test_solo_mis_gastos_sin_haber_recordado_nunca_los_ajustes(self):
        os.remove(rutas.preferencias())
        self.assertEqual(migracion.cargar_preferencias()["horario"], [510, 510, 510, 510, 360, 0, 0])
        self.assertEqual(self.leer("preferencias.json")["version"], 4)

    def test_un_fichero_que_no_se_puede_leer_no_se_pisa(self):
        for nombre in ("preferencias.json", "gastos.json"):
            with self.subTest(nombre):
                shutil.copytree(REFERENCIA, self.carpeta, dirs_exist_ok=True)
                with open(os.path.join(self.carpeta, nombre), "w", encoding="utf-8") as f:
                    f.write("{a medias")
                antes = self.contenido()
                migracion.cargar_preferencias()
                self.assertEqual(self.contenido(), antes)

    def test_queda_copia_de_las_preferencias_de_la_4_0(self):
        migracion.cargar_preferencias()
        self.assertEqual(self.leer("preferencias.4.0.json"), self.leer_original("preferencias.json"))
        self.cambiar("preferencias.json", altura=3)     # se ha vuelto a la 4.0 y otra vez a la 4.1
        migracion.cargar_preferencias()
        self.assertEqual(self.leer("preferencias.4.0.json")["altura"], 3)
        os.remove(os.path.join(self.carpeta, "preferencias.4.0.json"))
        migracion.cargar_preferencias()                 # ya no hay nada que migrar
        self.assertFalse(os.path.exists(os.path.join(self.carpeta, "preferencias.4.0.json")))

    def test_sin_poder_copiarlas_no_se_pisan(self):
        with mock.patch("barraj.config.shutil.copy2", side_effect=PermissionError):
            p = migracion.cargar_preferencias()
        self.assertEqual(self.leer("preferencias.json"), self.leer_original("preferencias.json"))
        self.assertEqual(migracion.cargar_preferencias(), p)

    def test_sin_haberlas_leido_no_hay_cambio_de_horario_que_contar(self):
        self.cambiar("gastos.json", horario=[480] * 5 + [0, 0])
        with open(rutas.preferencias(), "w", encoding="utf-8") as f:
            f.write("{a medias")
        self.assertFalse(migracion.cargar_preferencias()["aviso_horario"])
        with ocupado("preferencias.json"):
            self.assertFalse(migracion.cargar_preferencias()["aviso_horario"])
        os.remove(rutas.preferencias())                 # nunca se recordaron los ajustes: eran 8:30
        self.assertTrue(migracion.cargar_preferencias()["aviso_horario"])

    def test_la_curva_automatica_de_hoy_sigue_a_las_horas_de_hoy(self):
        p = migracion.cargar_preferencias()
        self.assertIsNone(estado.cargar(p, VIERNES)[1]["curva"])
        original = self.leer_original("estado.json")
        self.cambiar("estado.json", config={**original["config"], "curva": "Fuerte"})
        self.assertEqual(estado.cargar(p, VIERNES)[1]["curva"], "Fuerte")       # elegida a mano
        jornada, dia = estado.cargar(p, VIERNES)
        estado.guardar(jornada, {**dia, "curva": "Media"})                      # y ya en la 4.1
        self.assertEqual(estado.cargar(p, VIERNES)[1]["curva"], "Media")

    def test_si_no_se_puede_guardar_se_repite_igual(self):
        with mock.patch("barraj.config.os.replace", side_effect=PermissionError):
            p = migracion.cargar_preferencias()
        self.assertEqual(self.leer("preferencias.json"), self.leer_original("preferencias.json"))
        cuentas = gastos.cargar(p["horario"])
        gastos.guardar_datos(cuentas)                   # lo de Mis gastos sí se guardó
        self.assertEqual(migracion.cargar_preferencias(), p)

    def test_instalacion_nueva(self):
        shutil.rmtree(self.carpeta)
        self.assertEqual(migracion.cargar_preferencias(), config.config_por_defecto())
        self.assertFalse(os.path.exists(self.carpeta))


class Permanentes(ConCarpeta):
    def test_el_horario_de_la_jornada_guardada_no_pisa_el_de_ahora(self):
        vieja = config.config_por_defecto()
        jornada = estado.Jornada(duracion_min=300)
        jornada.fijar_inicio(datetime(2026, 3, 9, 9))
        estado.guardar(jornada, vieja)
        nueva = config.normalizar_config({"horario": [420] * 5 + [0, 0], "excepciones": {"2026-12-24": 300}})
        leida, dia = estado.cargar(copy.deepcopy(nueva), LUNES)
        self.assertEqual((dia["horario"], dia["excepciones"]), (nueva["horario"], nueva["excepciones"]))
        self.assertEqual(leida.duracion_min, 300)


if __name__ == "__main__":
    unittest.main()
