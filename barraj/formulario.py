"""
Lo que hace la ventana de ajustes detrás de la página: qué enseña, cómo se valida
y qué devuelve. No abre ventanas, así que se puede probar sin ellas.
"""

import copy
import os
from datetime import date

from . import config, gastos, temas, tiempo
from .azar import estilo_del_dia
from .color import Degradado
from .emojis import separar_emojis
from .generador import colores_burbuja
from .monitores import MODOS_MONITOR, Monitor, buscar, ficha, ordenados
from .textos import ES, tx
from .version import NOMBRE_APP, VERSION

MUESTRAS = 25                       # colores con los que la página pinta un degradado

# Lo que la barra enseña mientras se elige, sin esperar a guardar
CLAVES_VISUALES = (
    "estilo_trabajo", "estilo_descanso", "color_extra", "altura", "marcas_hora",
    "tema_barra", "tema_app", "atenuacion", "brillo", "brillo_modo", "saltos",
    "preaviso_s", "tema_propio", "burbuja_color", "burbuja_fondo",
    "monitor_modo", "monitor_fijo", "monitores_cadena",
)


class NoValido(ValueError):
    """Algo del formulario no vale: qué decir y en qué página y campo está."""

    def __init__(self, mensaje: str, pagina: str, campo: str = "") -> None:
        super().__init__(mensaje)
        self.mensaje, self.pagina, self.campo = mensaje, pagina, campo


# ------------------------------------------------------------------- arranque
def datos_iniciales(
    cfg: dict, azar: dict | None, inicio: str, con_windows: bool, monitores: list[Monitor],
    cuentas: gastos.Cuentas, pagina: str, empezar: bool, en_curso: bool, hoy: date,
) -> dict:
    """Lo primero que manda la barra a la ventana, listo para JSON."""
    return {
        "tipo": "datos", "pagina": pagina, "hoy": hoy.isoformat(),
        "empezar": empezar,                 # guardar empieza la jornada (o corrige la de hoy)
        "en_curso": en_curso,
        "formulario": {
            "inicio": inicio, "duracion": tiempo.formatear_hhmm(cfg["duracion_min"]),
            "cfg": cfg, "azar": azar, "con_windows": con_windows, "recordar": False,
            "gastos": gastos_a_formulario(cuentas.datos),
        },
        "gastos_estado": cuentas.estado,
        "monitores": describir_monitores(monitores, cfg),
    }


def opciones() -> dict:
    """Lo que la página necesita saber y no cambia."""
    return {
        "textos": ES, "nombre": NOMBRE_APP, "version": VERSION,
        "estilos": config.ESTILOS_COLOR, "origenes": config.ORIGENES_COLOR,
        "visibilidades": config.VISIBILIDADES, "curvas": tiempo.ORDEN_CURVAS,
        "tipos_hito": config.TIPOS_HITO, "hitos": config.HITOS_DEF,
        "celebraciones": config.CELEBRACIONES, "modos_brillo": config.MODOS_BRILLO,
        "temas_app": config.TEMAS_APP, "temas_barra": config.TEMAS_BARRA,
        "burbujas": config.COLORES_BURBUJA, "posiciones": config.POSICIONES_AVISO,
        "modos_monitor": MODOS_MONITOR,
        "paletas": temas.PALETAS,
        "altura": [config.ALTURA_MIN, config.ALTURA_MAX],
        "colores": [config.COLORES_MIN, config.COLORES_MAX],
        "favoritos_max": config.FAVORITOS_MAX,
        "fabrica": {k: v for k, v in config.config_por_defecto().items()
                    if k in ("estilo_trabajo", "estilo_descanso", "color_extra")},
        "periodicidades": gastos.PERIODICIDADES, "sueldos": gastos.TIPOS_SUELDO,
        "repartos": gastos.REPARTOS,
    }


def describir_monitores(monitores: list[Monitor], cfg: dict) -> list[dict]:
    """Los conectados, de izquierda a derecha, y los elegidos que ahora no están."""
    fichas = [ficha(m) for m in ordenados(monitores)]
    for f in [cfg["monitor_fijo"], *cfg["monitores_cadena"]]:
        if f and f not in fichas:
            fichas.append(f)
    resultado = []
    for f in fichas:
        m = buscar(monitores, f)
        datos = {"n": f["nombre"].rpartition("DISPLAY")[2], "ancho": f["ancho"], "alto": f["alto"]}
        if m is None:
            texto = tx("monitores.nombre_ausente", **datos)
        elif m.principal:
            texto = tx("monitores.nombre_principal", **datos)
        else:
            texto = tx("monitores.nombre", **datos)
        resultado.append({"ficha": f, "nombre": texto, "numero": datos["n"],
                          "limites": m.limites if m else None})
    return resultado


# ------------------------------------------------------------------- aspecto
def _tira(estilo: dict) -> list[str]:
    """Colores repartidos a lo largo de la barra, para un linear-gradient."""
    if estilo["tipo"] == "plano":
        return [estilo["colores"][0]] * 2
    degradado = Degradado(estilo["colores"], ciclico=estilo["tipo"] == "movimiento")
    if estilo["tipo"] == "cambiante":
        return ["#%02x%02x%02x" % tuple(degradado.en(0.6))] * 2
    return ["#%02x%02x%02x" % tuple(degradado.en(i / (MUESTRAS - 1))) for i in range(MUESTRAS)]


def aspecto(cfg: dict, azar: dict | None) -> dict:
    """Colores de la ventana y de la barra de muestra con esa configuración."""
    tema, tema_barra = temas.tema_efectivo_app(cfg), temas.tema_efectivo_barra(cfg)
    estilos = {m: estilo_del_dia(cfg[f"estilo_{m}"], azar, m) for m in ("trabajo", "descanso")}
    barra = {"fondo": temas.fondo_barra(tema_barra)}
    for modo, estilo in estilos.items():
        barra[modo] = {
            "tipo": estilo["tipo"],
            "tira": _tira(temas.estilo_en_tema(estilo, tema_barra, cfg["atenuacion"])),
        }
    if cfg["burbuja_color"] == "modo":
        burbuja = colores_burbuja(estilos["trabajo"]["colores"][0])
    else:
        burbuja = temas.tokens_burbuja(cfg, tema, cfg["burbuja_fondo"])
    return {
        "tema": tema, "base": temas.base_tema(tema), "tokens": temas.TEMAS[tema], "barra": barra,
        "burbuja": {k: v for k, v in burbuja.items() if k.startswith("burbuja_")},
        "estilos": estilos,                 # los de hoy: con colores al azar, los del azar
    }


def muestras_temas(cfg: dict) -> dict[str, dict]:
    """Tres colores de cada tema, para elegirlo viéndolo."""
    temas.usar_tema_propio(cfg["tema_propio"])
    resultado = {}
    for nombre in config.TEMAS_APP:
        tokens = temas.TEMAS[temas.tema_efectivo_app({**cfg, "tema_app": nombre})]
        resultado[nombre] = {k: tokens[k] for k in ("fondo", "superficie", "texto", "acento", "borde")}
    return resultado


# ---------------------------------------------------------------------- leer
def leer_cfg(formulario: dict, base: dict) -> dict:
    """La configuración del formulario, corregida. Para la vista previa: no protesta."""
    cfg = config.normalizar_config(formulario.get("cfg"), base=base)
    if cfg["visibilidad"] == "salto" and not (
        cfg["saltos"] and cfg["brillo"] and cfg["brillo_modo"] != "continuo"
    ):
        cfg["visibilidad"] = "auto"         # sin saltos no hay con qué aparecer
    try:
        duracion = tiempo.minutos_hhmm(formulario["duracion"])
        if 0 < duracion <= 24 * 60:
            cfg["duracion_min"] = duracion
    except (KeyError, ValueError, AttributeError):
        pass
    return cfg


def validar(formulario: dict, base: dict) -> dict:
    """Lo que se manda a la barra al guardar. NoValido si hay algo mal."""
    inicio = str(formulario.get("inicio", "")).strip()
    try:
        h, m = tiempo.parsear_hhmm(inicio)
        if not (0 <= h < 24 and 0 <= m < 60):
            raise ValueError
    except ValueError:
        raise NoValido(tx("error.inicio"), "general", "inicio") from None
    try:
        if not 0 < tiempo.minutos_hhmm(str(formulario.get("duracion", ""))) <= 24 * 60:
            raise ValueError
    except ValueError:
        raise NoValido(tx("error.duracion"), "general", "duracion") from None

    cfg = leer_cfg(formulario, base)
    hitos = []
    for i, hito in enumerate(cfg["hitos"]):
        hito = {k: v.strip() for k, v in hito.items()}
        if not hito["valor"] and not hito["mensaje"]:
            continue                        # filas vacías: se ignoran
        if not tiempo.valor_hito_valido(hito["tipo"], hito["valor"]):
            valor = hito["valor"] or tx("error.hito_vacio")
            raise NoValido(tx("error.hito", valor=valor), "avisos", f"hito-{i}")
        hitos.append(hito)
    cfg["hitos"] = hitos
    cfg["imagen_ruta"] = cfg["imagen_ruta"].strip().strip('"')
    if cfg["celebracion"] == "imagen" and not os.path.isfile(cfg["imagen_ruta"]):
        raise NoValido(tx("error.imagen"), "celebracion", "imagen")
    if cfg["celebracion"] == "emojis_propios" and not separar_emojis(cfg["emojis_propios"]):
        raise NoValido(tx("error.emojis"), "celebracion", "emojis")

    datos, errores = leer_gastos(formulario.get("gastos") or {})
    if errores:
        raise NoValido(errores[0]["mensaje"], "gastos", errores[0]["campo"])
    return {
        "tipo": "aceptar", "inicio": inicio, "cfg": cfg, "azar": formulario.get("azar"),
        "recordar": bool(formulario.get("recordar")),
        "con_windows": bool(formulario.get("con_windows")), "gastos": datos,
    }


def visual(cfg: dict, azar: dict | None) -> dict:
    return {**{k: copy.deepcopy(cfg[k]) for k in CLAVES_VISUALES}, "azar": azar}


# ---------------------------------------------------------------- Mis gastos
def _importe(centimos: int) -> str:
    return gastos.formatear_importe(centimos)[:-2] if centimos else ""      # sin « €»


def gastos_a_formulario(datos: dict) -> dict:
    """Importes y horas como texto: es lo que se escribe en la página."""
    d = copy.deepcopy(datos)
    for clave in ("por_hora", "neto"):
        d["sueldo"][clave] = _importe(d["sueldo"][clave])
    d["horario"] = [tiempo.formatear_hhmm(m) if m else "" for m in d["horario"]]
    for g in d["gastos"]:
        g["precio"] = _importe(g["precio"])
    for m in d["metas"]:
        m["importe"], m["fecha"] = _importe(m["importe"]), m["fecha"] or ""
    return d


def leer_gastos(formulario: dict) -> tuple[dict, list[dict]]:
    """(datos con lo que se entiende, errores). Cada error lleva el campo en el que está."""
    d, errores = copy.deepcopy(formulario), []

    def error(mensaje: str, campo: str) -> None:
        errores.append({"mensaje": mensaje, "campo": campo})

    sueldo = d.get("sueldo") or {}
    for clave in ("por_hora", "neto"):
        texto, sueldo[clave] = str(sueldo.get(clave, "")).strip(), 0
        if texto:
            try:
                sueldo[clave] = gastos.leer_importe(texto)
            except ValueError:
                error(tx("error.importe", valor=texto), clave)
    elegido = "por_hora" if sueldo.get("tipo") == "hora" else "neto"
    if d.get("activo") and not sueldo[elegido] and not errores:
        error(tx("error.sueldo"), elegido)

    horario = []
    for i, texto in enumerate(d.get("horario") or []):
        minutos = 0
        if str(texto).strip():
            try:
                minutos = tiempo.minutos_hhmm(str(texto))
                if minutos > 24 * 60:
                    raise ValueError
            except ValueError:
                minutos = 0
                error(tx("error.duracion"), f"horario-{i}")
        horario.append(minutos)
    d["horario"] = horario
    if d.get("activo") and not any(horario) and not errores:
        error(tx("error.horario"), "horario-0")

    for lista, importe in (("gastos", "precio"), ("metas", "importe")):
        leidas = []
        for p in d.get(lista) or []:
            nombre, texto = str(p.get("nombre", "")).strip(), str(p.get(importe, "")).strip()
            if not nombre and not texto:
                continue                    # filas vacías: se ignoran
            if not nombre:
                error(tx("error.sin_nombre"), f"nombre-{p.get('id')}")
                continue
            try:
                centimos = gastos.leer_importe(texto)
                if not centimos:
                    raise ValueError
            except ValueError:
                error(tx("error.importe", valor=texto or tx("error.hito_vacio")), f"importe-{p.get('id')}")
                continue
            leidas.append({**p, "nombre": nombre, importe: centimos})
        d[lista] = leidas
    return gastos.normalizar_gastos(d), errores


def _mes(fecha: str) -> str:
    anio, mes = fecha.split("-")
    return tx("gastos.mes", mes=tx(f"mes.{int(mes)}"), anio=anio)


def _dia(fecha: str) -> str:
    d = date.fromisoformat(fecha)
    return tx("gastos.dia", dia=d.day, mes=tx(f"mes.{d.month}"))


def _nota_meta(m: dict) -> str:
    if m["conseguida"]:
        return tx("gastos.meta_conseguida")
    cuota = gastos.formatear_importe(m["cuota"])
    if not m["cabe"]:
        if m["estimada"]:
            return tx("gastos.meta_no_cabe", mes=_mes(m["estimada"]))
        return tx("gastos.meta_imposible")
    if m["fecha"]:
        return tx("gastos.meta_cuota", cuota=cuota)
    if m["estimada"]:
        return tx("gastos.meta_estimada", cuota=cuota, mes=_mes(m["estimada"]))
    return tx("gastos.meta_sin_sobra")


def calcular_gastos(formulario: dict, estado: dict, hoy: date) -> dict:
    """Lo que enseña Mis gastos con lo que hay escrito en este momento, ya en texto."""
    datos, errores = leer_gastos(formulario)
    r = gastos.simular(datos, estado, hoy)
    if r is None:
        return {"errores": errores, "resumen": None}
    euros = gastos.formatear_importe
    ultimo = date.fromordinal(date.fromisoformat(r["periodo"][1]).toordinal() - 1).isoformat()
    sobra = r["previsto"] - r["total"]
    ahora = r["ahora"]
    return {
        "errores": errores,
        "resumen": {
            "periodo": tx("gastos.periodo", desde=_dia(r["periodo"][0]), hasta=_dia(ultimo)),
            "ganado": euros(r["ganado"]), "pagado": euros(r["pagado"]), "total": euros(r["total"]),
            "previsto": euros(r["previsto"]), "sobra": euros(abs(sobra)),
            "por_hora": euros(r["por_hora"]),
            "directo": tiempo.formatear_corto(r["directo_s"]), "auto": tiempo.formatear_corto(r["auto_s"]),
            "fraccion": r["pagado"] / r["total"] if r["total"] else 0.0,
            "ahora": gastos.texto_pagando(ahora) if ahora else (
                tx("gastos.cubiertos") if r["total"] else tx("gastos.sin_gastos")),
            "deficit": tx("gastos.deficit", falta=euros(-sobra)) if r["deficit"] else "",
        },
        "partidas": {
            i: {"tiempo": tiempo.formatear_corto(p["segundos"]), "coste": euros(p["coste"]),
                "fraccion": p["pagado"] / p["coste"], "hecho": p["hecho"]}
            for i, p in r["partidas"].items()
        },
        "metas": {
            i: {"ahorrado": tx("gastos.meta_ahorrado", ahorrado=euros(m["ahorrado"]),
                               importe=euros(m["importe"])),
                "fraccion": m["ahorrado"] / m["importe"], "nota": _nota_meta(m),
                "alerta": not m["cabe"] and not m["conseguida"], "hecho": m["conseguida"]}
            for i, m in r["metas"].items()
        },
    }
