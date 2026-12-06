"""
Casos de referencia: lo que calculaba la 2.1.1, para comprobar que la 3.0 da
exactamente lo mismo.

`calcular(api)` recibe un objeto con las funciones que se comparan y devuelve
un diccionario serializable. `referencia/2.1.1.json` se generó pasándole las
funciones de la 2.1.1; `test_referencia.py` le pasa las del paquete actual.
"""

import hashlib
import math
from datetime import datetime, timedelta

DIA = datetime(2026, 3, 10)


def _h(h: int, m: int = 0, s: int = 0) -> datetime:
    return DIA.replace(hour=h, minute=m, second=s)


T, D = "trabajo", "descanso"

# nombre -> (inicio, tramos, duración en min, momentos)
JORNADAS = {
    "seguida": (_h(9), [(_h(9), T)], 510, [_h(8, 50), _h(9), _h(9, 0, 1), _h(13, 7), _h(17, 29, 59), _h(17, 30), _h(19)]),
    "con_comida": (
        _h(8, 30), [(_h(8, 30), T), (_h(14), D), (_h(15, 5), T)], 480,
        [_h(10), _h(14), _h(14, 40), _h(15, 5), _h(16), _h(17, 25), _h(17, 35), _h(18)],
    ),
    "en_descanso": (
        _h(9), [(_h(9), T), (_h(11), D), (_h(11, 20), T), (_h(14), D)], 360,
        [_h(11, 10), _h(13), _h(14, 30), _h(20)],
    ),
    "corta": (_h(9), [(_h(9), T), (_h(9, 5), D), (_h(9, 6), T)], 20, [_h(9, 3), _h(9, 5, 30), _h(9, 20), _h(9, 21)]),
    "empieza_en_descanso": (_h(9), [(_h(9), D), (_h(9, 30), T)], 60, [_h(9, 10), _h(9, 45), _h(10, 30)]),
}

HITOS = [
    {"tipo": "porcentaje", "valor": "25"}, {"tipo": "porcentaje", "valor": "33,3 %"},
    {"tipo": "porcentaje", "valor": "100"}, {"tipo": "trabajado", "valor": "2:00"},
    {"tipo": "restante", "valor": "0:30"}, {"tipo": "restante", "valor": "0:10"},
    {"tipo": "porcentaje", "valor": "nada"}, {"tipo": "trabajado", "valor": "x"},
]

CONFIGS = {
    "nada": None,
    "lista": [],
    "vacia": {},
    "v1": {"duracion_min": 480, "color_trabajo": "#FF0000", "color_descanso": "#00ff00", "visibilidad": "auto"},
    "v1_color_malo": {"color_trabajo": "rojo"},
    "v2": {
        "version": 2, "duracion_min": 450, "progreso": "curva", "curva": "Fuerte", "al_completar": "extra",
        "color_extra": "#123456", "inactividad": True, "inactividad_min": 7, "visibilidad": "salto",
        "altura": 6, "marcas_hora": True,
        "estilo_trabajo": {"tipo": "movimiento", "c1": "#ABCDEF", "c2": "#010101"},
        "estilo_descanso": {"tipo": "cambiante", "c1": "#111111", "c2": "#222222"},
        "brillo_modo": "pixeles", "brillo_px_min": 90, "brillo_px_max": 30, "saltos": True,
        "preaviso_s": 4, "recta_final_min": 20, "aviso_posicion": "barra", "aviso_segundos": 8,
        "tema_app": "oscuro", "tema_barra": "sistema", "atenuacion": 33,
        "hitos": [{"tipo": "restante", "valor": "1:00", "mensaje": "Una hora | Sales a las {salida}"}],
        "celebracion": "texto", "texto_celebracion": "¡Fuera!", "segundos_celebracion": 5,
    },
    "fuera_de_rango": {
        "duracion_min": 99999, "altura": 50, "preaviso_s": -3, "atenuacion": "40", "aviso_segundos": 61,
        "brillo_min_min": 9, "brillo_min_max": 2, "inactividad_min": True, "segundos_celebracion": None,
    },
    "basura": {
        "curva": "Brutal", "estilo_trabajo": "azul", "estilo_descanso": {"tipo": "raro", "c1": 5},
        "hitos": [1, {"tipo": "porcentaje"}, {"tipo": "otro", "valor": "1", "mensaje": ""},
                  {"tipo": "trabajado", "valor": "1:00", "mensaje": "ok", "sobra": 1}],
        "tema_app": "rosa", "imagen_ruta": 7, "clave_desconocida": True,
    },
}


def _intentar(f, *a):
    try:
        return f(*a)
    except ValueError:
        return "ValueError"


def _plano(x):
    """Pasa a algo que sobreviva a un viaje por JSON sin cambiar."""
    if isinstance(x, dict):
        return {str(k): _plano(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_plano(v) for v in x]
    if isinstance(x, datetime):
        return x.isoformat()
    if isinstance(x, float):
        return round(x, 9)
    return x


def _huella(img) -> str:
    return f"{img.size[0]}x{img.size[1]}:{hashlib.sha256(img.tobytes()).hexdigest()[:20]}"


def trazo(tramos, periodo=0.004, escala=1.0):
    """Muestras (x, y, t) de una lista de tramos (dx, dy, segundos)."""
    x = y = 500.0
    t = 10.0
    muestras = [(int(x), int(y), t)]
    for dx, dy, dur in tramos:
        n = max(1, int(dur / periodo))
        for i in range(1, n + 1):
            muestras.append((
                int(math.floor(x + dx * escala * i / n + 0.5)),
                int(math.floor(y + dy * escala * i / n + 0.5)), t + dur * i / n,
            ))
        x, y, t = x + dx * escala, y + dy * escala, t + dur
    return muestras


ZIGZAGS = {
    "corto": ([(25, 0, .08), (-25, 0, .08), (25, 0, .08)], 1.0),
    "minimo": ([(16, 0, .06), (-16, 0, .06), (16, 0, .06)], 1.0),
    "grande": ([(80, 0, .12), (-80, 0, .12), (80, 0, .12)], 1.0),
    "tras_parado": ([(0, 0, .6), (25, 0, .08), (-25, 0, .08), (25, 0, .08)], 1.0),
    "al_125": ([(25, 0, .08), (-25, 0, .08), (25, 0, .08)], 1.25),
    "solo_ida_y_vuelta": ([(60, 0, .1), (-60, 0, .1)], 1.0),
    "lento": ([(40, 0, .4), (-40, 0, .4), (40, 0, .4)], 1.0),
    "temblor": ([(6, 0, .05), (-6, 0, .05), (6, 0, .05), (-6, 0, .05)], 1.0),
    "vertical": ([(5, 60, .1), (-5, -60, .1), (5, 60, .1)], 1.0),
    "normal": ([(300, 80, .4), (0, 0, .3), (-120, 200, .5)], 1.0),
}


def calcular(api) -> dict:
    r: dict = {}

    textos_hora = ["9", "9:30", "9.30", "9,15", " 8 ", "7:", "", "a", "1:2:3", "25:00", "8:75", "-1"]
    r["parsear_hhmm"] = {t: _intentar(api.parsear_hhmm, t) for t in textos_hora}
    r["minutos_hhmm"] = {t: _intentar(api.minutos_hhmm, t) for t in textos_hora}
    r["formatos"] = [
        [api.formatear_hhmm(abs(s) // 60), api.formatear_duracion(s), api.formatear_corto(s)]
        for s in (-5, 0, 29, 30, 90, 3569, 3570, 3600, 3900, 30600, 100000)
    ]
    r["emojis"] = [api.separar_emojis(t) for t in ("🎉🛋️😴", "👨‍💻 1️⃣🇪🇸🇫🇷", "👍🏽a b", "", "   ")]
    r["valor_hito"] = [
        api.valor_hito_valido(t, v) for t in ("porcentaje", "trabajado", "restante")
        for v in ("25", "25 %", "0", "101", "0:30", "", "x", "33,3")
    ]
    r["curva_recomendada"] = [api.curva_recomendada(m) for m in (60, 360, 361, 540, 541, 1440)]

    colores = ["#000000", "#ffffff", "#2f81f7", "#a371f7", "#d29922", "#010203"]
    r["mezclar"] = [api.mezclar(a, b, t) for a in colores for b in colores for t in (-1, 0, .25, .5, .77, 1, 2)]
    r["mezclar_lineal"] = [
        api.mezclar_lineal(api.hex_a_rgb(a), api.hex_a_rgb(b), t)
        for a in colores for b in colores for t in (0, .25, .5, 1)
    ]
    r["atenuar"] = [api.atenuar(c, f) for c in colores for f in (0, .15, .4)]
    r["contraste"] = [api.color_contraste(c) for c in colores]
    r["color_valido"] = [api.color_valido(v, "#000000") for v in ("#ABCDEF", "#xyzxyz", "#fff", None, 3)]

    pasos = [i / 10 for i in range(-5, 60)]
    r["envolvente"] = [[api.envolvente_brillo(s), api.envolvente_brillo(s, .4, 2.0)] for s in pasos]
    r["respiracion"] = [[api.respiracion(s, 0), api.respiracion(s, 2.0)] for s in pasos]
    r["pop"] = [api.escala_pop(s) for s in pasos]
    r["duracion_salto"] = [api.duracion_salto(s) for s in (-1, 0, 10, 300, 1800, 10000)]
    r["suavizar"] = [api.suavizar_salida(s) for s in pasos]
    r["duracion_aviso"] = [api.duracion_aviso("hola " * n, f) for n in (0, 1, 10, 50) for f in (0, 7)]

    r["config"] = {n: api.normalizar_config(d) for n, d in CONFIGS.items()}
    r["config_sobre_v2"] = {
        n: api.normalizar_config(d, api.normalizar_config(CONFIGS["v2"])) for n, d in CONFIGS.items()
    }

    r["temas"] = api.temas()
    r["paletas"] = api.paletas()

    estilos = [
        {"tipo": tipo, "c1": "#2f81f7", "c2": "#a371f7"}
        for tipo in ("plano", "degradado", "cambiante", "movimiento")
    ]
    plano = {"tipo": "plano", "c1": "#2ea043", "c2": "#56d4dd"}
    pintor = api.PintorBarra()
    r["pintor"] = []
    for ancho, alto in ((200, 4), (1920, 1), (2560, 6)):
        for estilo in estilos:
            for brillo, marcas in ((0, []), (.6, [ancho // 4, ancho - 10]), (1, [])):
                borde = int(ancho * .7)
                segmentos = [(0, ancho // 3, estilo), (ancho // 3, ancho // 2, plano), (ancho // 2, borde, estilo)]
                r["pintor"].append(_huella(pintor.pintar(
                    ancho, alto, "#1c1c1c", segmentos, .63, 13.7, brillo, borde, marcas,
                )))
    r["recortar"] = api.recortar_segmentos([(0, 10, "a"), (10, 30, "b"), (30, 40, "c")], 20)
    r["estilo_para_tema"] = [
        api.estilo_para_tema(estilos[1], t, a) for t in ("claro", "oscuro", "ninguno") for a in (0, 15, 40)
    ]

    r["jornadas"] = {}
    for nombre, (inicio, tramos, duracion, momentos) in JORNADAS.items():
        for progreso, curva in (("real", "Media"), ("curva", "Suave"), ("curva", "Fuerte")):
            cfg = api.normalizar_config({
                "duracion_min": duracion, "progreso": progreso, "curva": curva, "marcas_hora": True,
            })
            for momento in momentos:
                r["jornadas"][f"{nombre}/{progreso}/{curva}/{momento:%H%M%S}"] = api.jornada(
                    inicio, tramos, cfg, momento, HITOS
                )

    r["zigzag"] = {}
    for nombre, (tramos, escala) in ZIGZAGS.items():
        detector = api.DetectorZigzag(escala)
        cuando = None
        for x, y, t in trazo(tramos, escala=escala):
            if detector.alimentar(x, y, t):
                cuando = t - 10.0
                break
        r["zigzag"][nombre] = cuando

    r["tramos"] = api.normalizar_tramos([
        (_h(12), T), (_h(9), T), (_h(10), D), (_h(10) + timedelta(minutes=5), D), (_h(13), T),
    ])
    return _plano(r)
