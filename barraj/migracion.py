"""
Paso de la 2.x a la 3.0 (la carpeta de datos con el nombre nuevo) y de la 4.0 a la 4.1
(un solo horario para la barra y Mis gastos).

Es el único módulo que conoce los nombres antiguos. Sin Tk ni Windows.
"""

import filecmp
import json
import os
import shutil

from . import config, rutas
from .gastos import HORARIO_FABRICA
from .horario import horario_valido
from .tiempo import curva_recomendada

CARPETA_ANTIGUA = "barra_jornada"
MUTEX_ANTIGUO = "Local\\BarraJornada_instancia_unica"
GUION_ANTIGUO = "barra_jornada.py"
COPIA_40 = "4.0"                    # preferencias.4.0.json


def _copia_exacta(origen: str, destino: str) -> bool:
    for raiz, _, ficheros in os.walk(origen):
        for nombre in ficheros:
            a = os.path.join(raiz, nombre)
            b = os.path.join(destino, os.path.relpath(a, origen))
            if not os.path.isfile(b) or not filecmp.cmp(a, b, shallow=False):
                return False
    return True


def _corregir_imagen(ruta_json: str, antigua: str, nueva: str) -> None:
    """Si la imagen de la celebración estaba en la carpeta de datos, la sigue."""
    try:
        with open(ruta_json, encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError):
        return                              # dañado: se deja como estaba
    if not isinstance(datos, dict):
        return
    cambiado = False
    for cfg in (datos, datos.get("config")):
        imagen = cfg.get("imagen_ruta") if isinstance(cfg, dict) else None
        if isinstance(imagen, str) and os.path.normcase(imagen).startswith(
            os.path.normcase(antigua + os.sep)
        ):
            cfg["imagen_ruta"] = nueva + imagen[len(antigua):]
            cambiado = True
    if cambiado:
        with open(ruta_json, "w", encoding="utf-8") as f:
            json.dump(datos, f, ensure_ascii=False, indent=1)


def migrar() -> str:
    """
    Copia los datos de la 2.x a la carpeta nueva. La antigua no se toca: queda
    como respaldo. La nueva aparece de golpe y completa, o no aparece.

    Devuelve "nada" (no hacía falta), "hecha" o "fallo". Si falla, esta sesión
    sigue con la carpeta antigua y se reintenta en el próximo arranque.
    """
    nueva = rutas.carpeta()
    antigua = os.path.join(rutas.base_datos(), CARPETA_ANTIGUA)
    if os.path.exists(nueva) or not os.path.isdir(antigua):
        return "nada"
    temporal = nueva + ".migrando"
    try:
        if os.path.exists(temporal):
            shutil.rmtree(temporal)
        shutil.copytree(antigua, temporal)
        if not _copia_exacta(antigua, temporal):
            raise OSError("la copia no coincide")
        for nombre in ("preferencias.json", "estado.json"):
            _corregir_imagen(os.path.join(temporal, nombre), antigua, nueva)
        os.rename(temporal, nueva)
        return "hecha"
    except OSError:
        shutil.rmtree(temporal, ignore_errors=True)
        rutas.usar_carpeta(antigua)
        return "fallo"


# ------------------------------------------------------- 4.1: un solo horario
def cargar_preferencias() -> dict:
    """
    Las preferencias y, si son de la 4.0 o anteriores, con el horario semanal: el de Mis
    gastos si se había cambiado; si no, la duración de siempre de lunes a viernes.
    """
    ruta = rutas.preferencias()
    datos = config.leer_o_apartar(ruta)
    if isinstance(datos, dict) and "horario" in datos:
        return config.normalizar_config(datos)
    gastos = config.leer_json(rutas.gastos())
    preferencias = _con_horario(datos, gastos)
    if not isinstance(datos, dict) and os.path.exists(ruta):
        preferencias["aviso_horario"] = False   # el horario es el de fábrica: no hay nada que contar
    # Un fichero que está pero no se ha podido leer (dañado, u ocupado un instante) no se
    # pisa: se repetirá en el próximo arranque. Sin ficheros no hay nada que migrar.
    leidos = [
        isinstance(d, dict) for d, r in ((datos, ruta), (gastos, rutas.gastos())) if os.path.exists(r)
    ]
    # Antes de pisarlo queda una copia, por si se vuelve a la 4.0: allí no se entienden ni el
    # horario ni los favoritos nuevos. Sin ella no se guarda, y también se repetirá.
    if leidos and all(leidos) and (not os.path.exists(ruta) or config.apartar(ruta, COPIA_40)):
        config.guardar_preferencias(preferencias)
    return preferencias


def _con_horario(datos, gastos) -> dict:
    preferencias = config.normalizar_config(datos)
    if isinstance(datos, dict) and "duracion_min" in datos:
        # Al recordar los ajustes, la 4.0 guardaba la curva ya calculada para esa duración.
        # Si coincide es la automática, que ahora depende de las horas de cada día.
        duracion = config.entero(datos["duracion_min"], 1, 24 * 60, 0)
        if duracion and preferencias["curva"] == curva_recomendada(duracion):
            preferencias["curva"] = None
    if isinstance(gastos, dict):
        suyo = horario_valido(gastos.get("horario"))
        if suyo and any(suyo) and suyo != HORARIO_FABRICA:
            preferencias["horario"] = suyo
        elif gastos.get("activo") and preferencias["horario"] != HORARIO_FABRICA:
            preferencias["aviso_horario"] = True    # el sueldo por hora sale del horario
    return preferencias
