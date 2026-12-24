"""Configuración: valores por defecto, validación, migración, lectura y escritura. Sin Tk ni Windows."""

import copy
import json
import os
import shutil
import time

from . import rutas
from .azar import leer_receta
from .color import color_valido, reparto_valido
from .horario import HORARIO_DEF, entre_semana, excepciones_validas, horario_valido
from .monitores import MODOS_MONITOR, ficha_valida
from .textos import tx
from .tiempo import CURVAS

COLOR_TRABAJO_DEF = "#2f81f7"       # azul
COLOR_TRABAJO2_DEF = "#a371f7"      # violeta (segundo color de degradados)
COLOR_DESCANSO_DEF = "#2ea043"      # verde
COLOR_DESCANSO2_DEF = "#56d4dd"     # turquesa
COLOR_EXTRA_DEF = "#d29922"         # ámbar para horas extra

ALTURA_DEF = 4
ALTURA_MIN, ALTURA_MAX = 2, 8

ESTILOS_COLOR = ("plano", "degradado", "cambiante", "movimiento")
VISIBILIDADES = ("siempre", "auto", "asomar", "salto")
POSICIONES_AVISO = ("cursor", "barra")
TEMAS_APP = (
    "sistema", "claro", "oscuro", "medianoche", "sakura", "bosque", "terminal", "cafe",
    "contraste", "propio",
)
TEMAS_BARRA = ("app", "sistema", "claro", "oscuro", "ninguno")
COLORES_BURBUJA = ("tema", "modo", "propio")
ORIGENES_COLOR = ("fijo", "aleatorio", "favoritos")
COLORES_MIN, COLORES_MAX = 2, 5
FAVORITOS_MAX = 24
MODOS_BRILLO = ("continuo", "pixeles", "minutos")
CELEBRACIONES = ("emojis", "emojis_propios", "imagen", "texto", "minimalista", "ninguna")
TIPOS_HITO = ("porcentaje", "trabajado", "restante")

HITOS_DEF = [
    {"tipo": "porcentaje", "valor": "25", "mensaje": tx("fabrica.hito_25")},
    {"tipo": "porcentaje", "valor": "33", "mensaje": tx("fabrica.hito_33")},
    {"tipo": "porcentaje", "valor": "50", "mensaje": tx("fabrica.hito_50")},
    {"tipo": "porcentaje", "valor": "75", "mensaje": tx("fabrica.hito_75")},
    {"tipo": "restante", "valor": "0:30", "mensaje": tx("fabrica.quedan_30")},
    {"tipo": "restante", "valor": "0:10", "mensaje": tx("fabrica.quedan_10")},
]

# Solo tienen sentido para otros días: se recuerdan siempre, aunque lo demás sea «solo hoy»
PERMANENTES = ("horario", "excepciones", "empezar_sola", "margen_min", "favoritos")
MARGEN_MAX = 60                     # min desde que se ficha hasta estar en el PC

# Avance por saltos: preaviso y aparición
PREAVISO_DEF = 2                    # s con la cabeza encendida antes de saltar
RECTA_FINAL_DEF = 10                # min finales en los que se avanza sin saltos


def config_por_defecto() -> dict:
    return {
        "horario": list(HORARIO_DEF),       # minutos, de lunes a domingo
        "excepciones": {},                  # "2026-12-24" -> minutos; 0 = festivo
        "aviso_horario": False,             # falta contar que Mis gastos ha cambiado de horario
        "progreso": "real",
        "curva": None,                      # None = la recomendada para las horas de hoy
        "al_completar": "cerrar",
        "color_extra": COLOR_EXTRA_DEF,
        "inactividad": False,
        "inactividad_min": 10,
        "empezar_sola": False,
        "margen_min": 0,
        "visibilidad": "siempre",
        "asomar_cada_min": 15,
        "asomar_seg": 5,
        "altura": ALTURA_DEF,
        "marcas_hora": False,
        "monitor_modo": "fijo",
        "monitor_fijo": None,               # None = el principal
        "monitores_cadena": [],             # vacía = todos, de izquierda a derecha
        "estilo_trabajo": {"tipo": "plano", "colores": [COLOR_TRABAJO_DEF, COLOR_TRABAJO2_DEF]},
        "estilo_descanso": {"tipo": "plano", "colores": [COLOR_DESCANSO_DEF, COLOR_DESCANSO2_DEF]},
        "origen_color": "fijo",             # o uno nuevo al azar cada jornada
        "favoritos": [],                    # recetas, no colores
        "brillo": True,
        "brillo_modo": "minutos",
        "brillo_px_min": 20,
        "brillo_px_max": 20,
        "brillo_min_min": 5,
        "brillo_min_max": 5,
        "saltos": False,
        "preaviso_s": PREAVISO_DEF,
        "recta_final_min": RECTA_FINAL_DEF,
        "aviso_posicion": "cursor",
        "aviso_segundos": 0,                # 0 = automática según el texto
        "tema_app": "sistema",
        "tema_propio": {"base": "oscuro", "acento": COLOR_TRABAJO2_DEF, "tinte": COLOR_TRABAJO2_DEF},
        "tema_barra": "app",
        "burbuja_color": "tema",
        "burbuja_fondo": COLOR_TRABAJO_DEF,
        "atenuacion": 15,
        "avisos": True,
        "hitos": [dict(h) for h in HITOS_DEF],
        "no_molestar": True,
        "escritorio_remoto": True,          # a pantalla completa, cuenta como trabajo normal
        "descanso_largo": False,
        "descanso_largo_min": 20,
        "descanso_largo_msg": tx("fabrica.descanso_largo"),
        "celebracion": "emojis",
        "emojis_propios": "🍕🎮☕🚀",
        "imagen_ruta": "",
        "texto_celebracion": tx("fabrica.celebracion"),
        "segundos_celebracion": 10,
    }


def entero(valor, minimo: int, maximo: int, defecto: int) -> int:
    if isinstance(valor, bool):
        return defecto
    try:
        valor = int(valor)
    except (TypeError, ValueError):
        return defecto
    return max(minimo, min(maximo, valor))


def _opcion(valor, validas, defecto):
    return valor if valor in validas else defecto


def _texto(valor, defecto: str) -> str:
    return valor if isinstance(valor, str) else defecto


def _estilo(valor, defecto: dict) -> dict:
    if not isinstance(valor, dict):
        return copy.deepcopy(defecto)
    colores = valor.get("colores")
    if isinstance(colores, list):
        colores = [c for c in (color_valido(c, "") for c in colores) if c][:COLORES_MAX]
    else:                                   # hasta la 3.0: c1 y c2
        c1, c2 = defecto["colores"][:2]
        colores = [color_valido(valor.get("c1"), c1), color_valido(valor.get("c2"), c2)]
    if len(colores) < COLORES_MIN:
        colores = list(defecto["colores"])
    estilo = {"tipo": _opcion(valor.get("tipo"), ESTILOS_COLOR, defecto["tipo"]), "colores": colores}
    if reparto_valido(valor.get("reparto"), len(colores)):      # unos del azar retocados a mano
        estilo["reparto"] = copy.deepcopy(valor["reparto"])
    return estilo


def _tema_propio(valor, defecto: dict) -> dict:
    if not isinstance(valor, dict):
        return dict(defecto)
    acento = color_valido(valor.get("acento"), defecto["acento"])
    return {
        "base": _opcion(valor.get("base"), ("claro", "oscuro"), defecto["base"]),
        "acento": acento,
        "tinte": color_valido(valor.get("tinte"), acento),
    }


def _hitos(valor, defecto: list) -> list:
    if not isinstance(valor, list):
        return [dict(h) for h in defecto]
    resultado = []
    for h in valor:
        if (
            isinstance(h, dict)
            and h.get("tipo") in TIPOS_HITO
            and isinstance(h.get("valor"), str)
            and isinstance(h.get("mensaje"), str)
        ):
            resultado.append({"tipo": h["tipo"], "valor": h["valor"], "mensaje": h["mensaje"]})
    return resultado


def normalizar_config(datos, base: dict | None = None) -> dict:
    """
    Valida un diccionario de configuración clave a clave; lo que falte o no
    sea válido se toma de `base`. Migra los formatos de la v1.x y de la 2.0 a la 4.0.
    """
    base = copy.deepcopy(base) if base else config_por_defecto()
    if not isinstance(datos, dict):
        return base
    d = dict(datos)

    # Migración v1.x: colores planos sueltos -> estilos por modo
    if "estilo_trabajo" not in d and "color_trabajo" in d:
        d["estilo_trabajo"] = {
            "tipo": "plano", "c1": d.get("color_trabajo"), "c2": base["estilo_trabajo"]["colores"][1],
        }
    if "estilo_descanso" not in d and "color_descanso" in d:
        d["estilo_descanso"] = {
            "tipo": "plano", "c1": d.get("color_descanso"), "c2": base["estilo_descanso"]["colores"][1],
        }

    # Hasta la 4.0: la misma duración todos los días. Mis gastos aparte (ver migracion.py)
    if "horario" not in d:
        duracion = entero(d.get("duracion_min"), 1, 24 * 60, 0)
        if duracion:
            d["horario"] = entre_semana(duracion)

    c = {}
    c["horario"] = horario_valido(d.get("horario")) or base["horario"]
    excepciones = excepciones_validas(d.get("excepciones"))
    c["excepciones"] = base["excepciones"] if excepciones is None else excepciones
    c["aviso_horario"] = bool(d.get("aviso_horario", base["aviso_horario"]))
    c["progreso"] = _opcion(d.get("progreso"), ("real", "curva"), base["progreso"])
    c["curva"] = d["curva"] if d.get("curva") in CURVAS else base["curva"]
    c["al_completar"] = _opcion(d.get("al_completar"), ("cerrar", "extra"), base["al_completar"])
    c["color_extra"] = color_valido(d.get("color_extra"), base["color_extra"])
    c["inactividad"] = bool(d.get("inactividad", base["inactividad"]))
    c["inactividad_min"] = entero(d.get("inactividad_min"), 1, 240, base["inactividad_min"])
    c["empezar_sola"] = bool(d.get("empezar_sola", base["empezar_sola"]))
    c["margen_min"] = entero(d.get("margen_min"), 0, MARGEN_MAX, base["margen_min"])
    c["visibilidad"] = _opcion(d.get("visibilidad"), VISIBILIDADES, base["visibilidad"])
    c["asomar_cada_min"] = entero(d.get("asomar_cada_min"), 1, 240, base["asomar_cada_min"])
    c["asomar_seg"] = entero(d.get("asomar_seg"), 1, 120, base["asomar_seg"])
    c["altura"] = entero(d.get("altura"), ALTURA_MIN, ALTURA_MAX, base["altura"])
    c["marcas_hora"] = bool(d.get("marcas_hora", base["marcas_hora"]))
    c["monitor_modo"] = _opcion(d.get("monitor_modo"), MODOS_MONITOR, base["monitor_modo"])
    c["monitor_fijo"] = base["monitor_fijo"]
    if "monitor_fijo" in d and (d["monitor_fijo"] is None or ficha_valida(d["monitor_fijo"])):
        c["monitor_fijo"] = ficha_valida(d["monitor_fijo"])
    cadena = d.get("monitores_cadena")
    c["monitores_cadena"] = base["monitores_cadena"]
    if isinstance(cadena, list):
        fichas = [f for f in map(ficha_valida, cadena) if f]
        c["monitores_cadena"] = [f for i, f in enumerate(fichas) if f not in fichas[:i]]
    c["estilo_trabajo"] = _estilo(d.get("estilo_trabajo"), base["estilo_trabajo"])
    c["estilo_descanso"] = _estilo(d.get("estilo_descanso"), base["estilo_descanso"])
    c["origen_color"] = _opcion(d.get("origen_color"), ORIGENES_COLOR, base["origen_color"])
    favoritos = d.get("favoritos", base["favoritos"])
    c["favoritos"] = (
        [r for r in map(leer_receta, favoritos) if r][-FAVORITOS_MAX:]     # convierte los de la 4.0
        if isinstance(favoritos, list) else base["favoritos"]
    )
    c["brillo"] = bool(d.get("brillo", base["brillo"]))
    c["brillo_modo"] = _opcion(d.get("brillo_modo"), MODOS_BRILLO, base["brillo_modo"])
    c["saltos"] = bool(d.get("saltos", base["saltos"]))
    c["preaviso_s"] = entero(d.get("preaviso_s"), 0, 5, base["preaviso_s"])
    c["recta_final_min"] = entero(d.get("recta_final_min"), 0, 120, base["recta_final_min"])
    c["aviso_posicion"] = _opcion(d.get("aviso_posicion"), POSICIONES_AVISO, base["aviso_posicion"])
    c["aviso_segundos"] = entero(d.get("aviso_segundos"), 0, 60, base["aviso_segundos"])
    for clave, maximo in (
        ("brillo_px_min", 2000), ("brillo_px_max", 2000),
        ("brillo_min_min", 240), ("brillo_min_max", 240),
    ):
        c[clave] = entero(d.get(clave), 1, maximo, base[clave])
    if c["brillo_px_min"] > c["brillo_px_max"]:
        c["brillo_px_min"], c["brillo_px_max"] = c["brillo_px_max"], c["brillo_px_min"]
    if c["brillo_min_min"] > c["brillo_min_max"]:
        c["brillo_min_min"], c["brillo_min_max"] = c["brillo_min_max"], c["brillo_min_min"]
    c["tema_app"] = _opcion(d.get("tema_app"), TEMAS_APP, base["tema_app"])
    c["tema_propio"] = _tema_propio(d.get("tema_propio"), base["tema_propio"])
    c["burbuja_color"] = _opcion(d.get("burbuja_color"), COLORES_BURBUJA, base["burbuja_color"])
    c["burbuja_fondo"] = color_valido(d.get("burbuja_fondo"), base["burbuja_fondo"])
    c["tema_barra"] = _opcion(d.get("tema_barra"), TEMAS_BARRA, base["tema_barra"])
    c["atenuacion"] = entero(d.get("atenuacion"), 0, 40, base["atenuacion"])
    c["avisos"] = bool(d.get("avisos", base["avisos"]))
    c["hitos"] = _hitos(d.get("hitos"), base["hitos"])
    c["no_molestar"] = bool(d.get("no_molestar", base["no_molestar"]))
    c["escritorio_remoto"] = bool(d.get("escritorio_remoto", base["escritorio_remoto"]))
    c["descanso_largo"] = bool(d.get("descanso_largo", base["descanso_largo"]))
    c["descanso_largo_min"] = entero(
        d.get("descanso_largo_min"), 1, 480, base["descanso_largo_min"]
    )
    c["descanso_largo_msg"] = _texto(d.get("descanso_largo_msg"), base["descanso_largo_msg"])
    c["celebracion"] = _opcion(d.get("celebracion"), CELEBRACIONES, base["celebracion"])
    c["emojis_propios"] = _texto(d.get("emojis_propios"), base["emojis_propios"])
    c["imagen_ruta"] = _texto(d.get("imagen_ruta"), base["imagen_ruta"])
    c["texto_celebracion"] = _texto(d.get("texto_celebracion"), base["texto_celebracion"])
    c["segundos_celebracion"] = entero(
        d.get("segundos_celebracion"), 2, 60, base["segundos_celebracion"]
    )
    return c


ESPERA_OCUPADO_S = 0.04             # entre intentos, si otro programa tiene cogido el fichero

# Ficheros que están pero que otro programa no ha dejado leer. No se sabe lo que hay
# dentro, así que `escribir_json` no los pisa sin copiarlos antes.
_sin_leer: set[str] = set()


def leer_json(ruta: str, intentos: int = 5):
    """
    Contenido del fichero, o None si no existe, está dañado o no se deja leer. Si está
    cogido un instante (antivirus, copia en la nube), reintenta.
    """
    for intento in range(intentos):
        if intento:
            time.sleep(ESPERA_OCUPADO_S)
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                datos = json.load(f)
        except (FileNotFoundError, ValueError):
            datos = None
        except OSError:
            continue
        _sin_leer.discard(ruta)
        return datos
    _sin_leer.add(ruta)
    return None


def sin_leer(*ficheros: str) -> bool:
    """¿Queda alguno por leer de los que estaban ocupados?"""
    return not _sin_leer.isdisjoint(ficheros)


def se_deja_leer(ruta: str) -> bool:
    """Un solo intento, sin esperas: para mirarlo cada segundo. Uno que no existe, también."""
    try:
        with open(ruta, "rb") as f:
            f.read(1)
    except FileNotFoundError:
        pass
    except OSError:
        return False
    return True


def escribir_json(ruta: str, datos, intentos: int = 5) -> bool:
    """
    Escritura atómica: un cierre brusco nunca deja el fichero a medias. Si otro
    proceso lo tiene abierto un instante (antivirus, copia en la nube), reintenta.
    Uno que no se ha podido leer se copia antes; si tampoco se puede, no se toca.
    """
    if ruta in _sin_leer and os.path.exists(ruta) and not apartar(ruta):
        return False
    temporal = ruta + ".tmp"
    for intento in range(intentos):
        if intento:
            time.sleep(ESPERA_OCUPADO_S)
        try:
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            with open(temporal, "w", encoding="utf-8") as f:
                json.dump(datos, f, ensure_ascii=False, indent=1)
            os.replace(temporal, ruta)
            _sin_leer.discard(ruta)
            return True
        except OSError:
            continue
    return False


def apartar(ruta: str, sufijo: str = "danado") -> bool:
    """Copia el fichero a `.danado.json`, para que el próximo guardado no borre lo que hubiera dentro."""
    try:
        shutil.copy2(ruta, f"{os.path.splitext(ruta)[0]}.{sufijo}.json")
        return True
    except OSError:
        return False


def leer_o_apartar(ruta: str):
    """Como `leer_json`, pero si el fichero está dañado guarda antes una copia."""
    datos = leer_json(ruta)
    if not isinstance(datos, dict) and not sin_leer(ruta) and os.path.exists(ruta):
        apartar(ruta)
    return datos


def guardar_preferencias(cfg: dict) -> bool:
    return escribir_json(rutas.preferencias(), dict(cfg, version=4))


class Vigia:
    """
    Detecta cuándo cambia un fichero por fuera (a mano o desde otro proceso)
    comparando fecha y tamaño.
    """

    def __init__(self, ruta: str) -> None:
        self.ruta = ruta
        self._marca = self._leer_marca()

    def _leer_marca(self) -> tuple[int, int] | None:
        try:
            info = os.stat(self.ruta)
            return info.st_mtime_ns, info.st_size
        except OSError:
            return None

    def olvidar(self) -> None:
        """El fichero está sin leer: la próxima vez se mira aunque no haya cambiado."""
        self._marca = None

    def sin_ver(self) -> bool:
        """¿Hay algo en el fichero que todavía no se ha leído?"""
        marca = self._leer_marca()
        return marca is not None and marca != self._marca

    def leer(self) -> dict | None:
        """
        El contenido si ha cambiado. Un fichero borrado, dañado o a medio escribir
        se ignora; si otro programa lo tiene cogido, se vuelve a intentar.
        """
        marca = self._leer_marca()
        if marca is None or marca == self._marca:
            return None
        try:
            with open(self.ruta, "r", encoding="utf-8") as f:
                datos = json.load(f)
        except OSError:
            return None
        except ValueError:
            datos = None
        self._marca = marca
        return datos if isinstance(datos, dict) else None


class VigiaPreferencias(Vigia):
    def __init__(self) -> None:
        super().__init__(rutas.preferencias())

    def cambios(self, actuales: dict) -> dict:
        """
        Claves que han cambiado respecto a `actuales`, ya validadas. Vacío si no hay
        cambios. Una clave que falte o no valga conserva su valor actual.
        """
        datos = self.leer()
        if datos is None:
            return {}
        nuevas = normalizar_config(datos, base=actuales)
        return {k: v for k, v in nuevas.items() if v != actuales[k]}
