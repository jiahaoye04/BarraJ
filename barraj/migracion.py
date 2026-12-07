"""
Paso de la 2.x a la 3.0: carpeta de datos con el nombre nuevo.

Es el único módulo que conoce los nombres antiguos. Sin Tk ni Windows.
"""

import filecmp
import json
import os
import shutil

from . import rutas

CARPETA_ANTIGUA = "barra_jornada"
MUTEX_ANTIGUO = "Local\\BarraJornada_instancia_unica"
GUION_ANTIGUO = "barra_jornada.py"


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
