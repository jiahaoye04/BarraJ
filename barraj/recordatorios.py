"""
Recordatorios: qué avisa y cuándo. Sin Tk ni Windows.

Hay dos ficheros: `recordatorios.json`, con lo que escribe el usuario, y
`recordatorios_estado.json`, con lo que ya se ha avisado o pospuesto.

Una cita es un recordatorio en un día concreto. Todas las horas son las del reloj
de pared, sin zona: un cambio de hora no mueve la reunión.
"""

import math
import os
import re
import uuid
from datetime import date, datetime, timedelta
from typing import NamedTuple

from . import config, rutas, tiempo
from .config import escribir_json, leer_json, leer_o_apartar
from .textos import tx

REPETICIONES = ("una", "diario", "dias")
ANTELACIONES_DEF = [10, 1]          # min antes; 0 es a su hora
ANTELACION_MAX = 24 * 60
NOMBRE_MAX = 60
POSPONER = timedelta(minutes=5)
TARDE = timedelta(minutes=60)       # si empezó hace más, ya no sale la ventana
MIRAR_ATRAS = timedelta(days=60)    # tras mucho tiempo apagado, no se busca más allá
GUARDAR_CITAS = timedelta(days=2)   # lo avisado se recuerda por si el reloj va hacia atrás


class Cita(NamedTuple):
    id: str                         # el del recordatorio
    nombre: str
    inicio: datetime

    @property
    def clave(self) -> str:
        return f"{self.id}|{self.inicio:%Y-%m-%dT%H:%M}"


# ----------------------------------------------------------------- validación
def leer_hora(texto) -> str:
    """«13:00», a partir de «13», «13:00» o «13.00». ValueError si no es una hora."""
    h, m = tiempo.parsear_hhmm(str(texto))
    if not (0 <= h < 24 and 0 <= m < 60):
        raise ValueError("fuera de rango")
    return f"{h:02d}:{m:02d}"


def _recordatorio(valor) -> dict | None:
    if not isinstance(valor, dict) or not isinstance(valor.get("nombre"), str):
        return None
    nombre = " ".join(valor["nombre"].split())[:NOMBRE_MAX]
    repite = valor.get("repite", "una")
    fecha, dias = None, []
    try:
        hora = leer_hora(valor.get("hora", ""))
        if repite == "una":
            fecha = date.fromisoformat(valor.get("fecha")).isoformat()
    except (TypeError, ValueError):
        return None
    if repite == "dias" and isinstance(valor.get("dias"), list):
        dias = sorted({d for d in valor["dias"] if type(d) is int and 0 <= d <= 6})
    if not nombre or repite not in REPETICIONES or (repite == "dias" and not dias):
        return None
    antelaciones = valor.get("antelaciones", ANTELACIONES_DEF)
    if not isinstance(antelaciones, list):
        antelaciones = ANTELACIONES_DEF
    validas = {a for a in antelaciones if type(a) is int and 0 <= a <= ANTELACION_MAX}
    ident = valor.get("id")
    return {
        "id": ident if isinstance(ident, str) and ident else f"{nombre} {hora}",
        "nombre": nombre, "hora": hora, "antelaciones": sorted(validas, reverse=True) or [0],
        "repite": repite, "fecha": fecha, "dias": dias, "activo": bool(valor.get("activo", True)),
    }


class NoEntendido(ValueError):
    """Lo escrito en el recordatorio rápido no vale. El mensaje es para el usuario."""


_MIN = r"m(?:in(?:utos?)?)?\.?"
_A_LAS = re.compile(r"(?:a\s+las?\s+)?(\d{1,2})[:.](\d{2})\s*h?(?!\w|:\d)", re.I)
_DENTRO_DE = re.compile(
    rf"(?:en\s+|dentro\s+de\s+)?(?:(\d+)\s*h(?:oras?)?(?:(\d+)(?:\s*{_MIN})?|\s*(\d+)\s*{_MIN})?|(\d+)\s*{_MIN})(?!\w)",
    re.I)
# Lo que cambia la hora que va delante: «13:00 mañana Dentista», «1 h y media Pan»
_MAS_HORA = re.compile(
    r"(?:(?:pasado\s+)?mañana|hoy|[ap]\s?\.?\s?m\b\.?|y\s+(?:media|cuarto|pico|\d+)|menos\s+(?:cuarto|\d+)"
    r"|(?:de|por)\s+la\s+(?:mañana|tarde|noche|madrugada)|(?:el\s+)?(?:lunes|martes|miércoles|jueves|viernes|sábado|domingo))"
    r"(?!\w)", re.I)
HORAS_SUELTAS_MAX = 8               # «2h Llamar» es dentro de 2 h; «15h Llamar» no está claro


def leer_rapido(texto: str, ahora: datetime) -> dict:
    """
    Un recordatorio de una vez, a partir de «13:00 Reunión» o «20m Llamar». Una hora que ya ha
    pasado es la de mañana. NoEntendido si no vale.
    """
    texto = " ".join(texto.split())
    a_las, dentro_de = _A_LAS.match(texto), _DENTRO_DE.match(texto)
    if a_las:
        try:
            h, m = map(int, leer_hora(f"{a_las[1]}:{a_las[2]}").split(":"))
        except ValueError:
            raise NoEntendido(tx("rapido.hora", valor=a_las[0])) from None
        inicio = ahora.replace(hour=h, minute=m, second=0, microsecond=0)
        if inicio <= ahora:
            inicio += timedelta(days=1)
    elif dentro_de:
        horas, pegados, sueltos, solos = (int(g or 0) for g in dentro_de.groups())
        minutos = horas * 60 + (pegados or sueltos or solos)
        if horas > HORAS_SUELTAS_MAX and minutos == horas * 60 or not 0 < minutos <= ANTELACION_MAX:
            raise NoEntendido(tx("rapido.no_entiendo"))
        # Al minuto más cercano: los recordatorios no tienen segundos
        inicio = (ahora + timedelta(minutes=minutos, seconds=30)).replace(second=0, microsecond=0)
    else:
        raise NoEntendido(tx("rapido.no_entiendo"))
    nombre = texto[(a_las or dentro_de).end():].lstrip(" ,;:.-–·")
    if not nombre:
        raise NoEntendido(tx("rapido.sin_nombre"))
    if _MAS_HORA.match(nombre):
        raise NoEntendido(tx("rapido.solo_hora"))
    if len(nombre) > NOMBRE_MAX:
        raise NoEntendido(tx("rapido.largo", maximo=NOMBRE_MAX))
    # Las antelaciones de fábrica; si ya no queda ninguna por delante, que avise a su hora
    llega = any(inicio - timedelta(minutes=a) > ahora for a in ANTELACIONES_DEF)
    return _recordatorio({
        "id": uuid.uuid4().hex, "nombre": nombre, "hora": f"{inicio:%H:%M}", "repite": "una",
        "fecha": inicio.date().isoformat(), "antelaciones": ANTELACIONES_DEF if llega else [0],
    })


def normalizar(datos) -> dict:
    """Lo que se entiende del fichero. Cada recordatorio, con un identificador que no se repite."""
    datos = datos if isinstance(datos, dict) else {}
    lista = datos.get("recordatorios")
    validos, vistos = [], set()
    for r in map(_recordatorio, lista if isinstance(lista, list) else []):
        if r is None:
            continue
        base, n = r["id"], 2
        while r["id"] in vistos:
            r["id"], n = f"{base} {n}", n + 1
        vistos.add(r["id"])
        validos.append(r)
    return {"marcas": bool(datos.get("marcas", True)), "recordatorios": validos}


def _sobra_algo(datos) -> bool:
    """¿Hay en el fichero algo que no se entiende y se perdería al guardar?"""
    if not isinstance(datos, dict):
        return True
    lista = datos.get("recordatorios", [])
    return not isinstance(lista, list) or len(lista) != len(normalizar(datos)["recordatorios"])


def fundir(base: dict, elegidos: dict, actuales: dict) -> dict:
    """
    Lo elegido en Configurar, que se abrió con `base`, sin perder lo que haya cambiado
    mientras tanto en el fichero: solo manda en lo que se ha tocado en la ventana.
    """
    antes = {r["id"]: r for r in base["recordatorios"]}
    ahora = {r["id"]: r for r in actuales["recordatorios"]}
    lista = [
        ahora.get(r["id"]) if antes.get(r["id"]) == r else r for r in elegidos["recordatorios"]
    ]
    vistos = {*antes, *(r["id"] for r in elegidos["recordatorios"])}
    lista += [r for r in actuales["recordatorios"] if r["id"] not in vistos]
    de = actuales if elegidos["marcas"] == base["marcas"] else elegidos
    return {"marcas": de["marcas"], "recordatorios": [r for r in lista if r]}


def _momento(valor) -> datetime | None:
    try:
        return datetime.fromisoformat(valor).replace(tzinfo=None)
    except (TypeError, ValueError):
        return None


def normalizar_estado(datos) -> dict:
    datos = datos if isinstance(datos, dict) else {}
    citas = {}
    for clave, c in (datos["citas"] if isinstance(datos.get("citas"), dict) else {}).items():
        if isinstance(c, dict) and _momento(clave.rpartition("|")[2]):
            avisada = c.get("avisada")
            citas[clave] = {
                "avisada": avisada if type(avisada) is int else None,
                "pospuesta": _momento(c.get("pospuesta")),
            }
    return {"mirado": _momento(datos.get("mirado")), "citas": citas}


# --------------------------------------------------------------------- fechas
def _toca(r: dict, dia: date) -> bool:
    if r["repite"] == "una":
        return dia.isoformat() == r["fecha"]
    return r["repite"] == "diario" or dia.weekday() in r["dias"]


def citas_de(r: dict, desde: date, hasta: date) -> list[Cita]:
    """Las de ese recordatorio entre dos días, los dos incluidos."""
    h, m = tiempo.parsear_hhmm(r["hora"])
    dias = (desde + timedelta(days=i) for i in range((hasta - desde).days + 1))
    return [
        Cita(r["id"], r["nombre"], datetime(d.year, d.month, d.day, h, m)) for d in dias if _toca(r, d)
    ]


def proximo_aviso(r: dict, ahora: datetime) -> datetime | None:
    """Cuándo sale el siguiente, o None si ya no va a salir ninguno."""
    hoy = ahora.date()
    desde, hasta = hoy, hoy + timedelta(days=8 + ANTELACION_MAX // 1440)
    if r["repite"] == "una":
        desde = hasta = date.fromisoformat(r["fecha"])
    avisos = [
        c.inicio - timedelta(minutes=a) for c in citas_de(r, desde, hasta) for a in r["antelaciones"]
    ]
    return min((x for x in avisos if x > ahora), default=None)


def marcas(
    datos: dict, inicio: datetime, tramos: list, objetivo: float, exp: float, ancho: int, ahora: datetime,
) -> list[tuple[int, Cita]]:
    """
    Dónde cae cada cita en la barra, como si desde ahora se trabajara sin parar. Lo de
    antes de la jornada y lo de después de la salida no se marca.
    """
    if not datos["marcas"]:
        return []
    total = objetivo + tiempo.descanso_acumulado(tramos, ahora)
    salida = inicio + timedelta(seconds=total)
    return [
        (tiempo.posicion(inicio, c.inicio, total, exp, ancho), c)
        for r in datos["recordatorios"] if r["activo"]
        for c in citas_de(r, inicio.date(), salida.date()) if inicio <= c.inicio <= salida
    ]


# --------------------------------------------------------------------- textos
def texto_aviso(cita: Cita, ahora: datetime) -> str:
    """«Reunión en 10 min», «Reunión: ahora» o «Reunión: empezó hace 5 min»."""
    faltan = (cita.inicio - ahora.replace(second=0, microsecond=0)).total_seconds()
    if not faltan:
        return tx("recordatorio.ahora", nombre=cita.nombre)
    clave = "recordatorio.en" if faltan > 0 else "recordatorio.hace"
    return tx(clave, nombre=cita.nombre, tiempo=tiempo.formatear_corto(abs(faltan)))


def texto_dia(dia: date, hoy: date) -> str:
    cerca = {-1: "dia.ayer", 0: "dia.hoy", 1: "dia.manana"}.get((dia - hoy).days)
    return tx(cerca) if cerca else tx("gastos.dia", dia=dia.day, mes=tx(f"mes.{dia.month}"))


def hora_corta(momento: datetime) -> str:
    return f"{momento.hour}:{momento:%M}"


def enumerar(partes: list[str]) -> str:
    """«Pan», «Pan y Tren» o «Pan, Reunión y Tren»."""
    if len(partes) == 1:
        return partes[0]
    return tx("comun.y", lista=", ".join(partes[:-1]), ultimo=partes[-1])


def texto_perdidas(citas: list[Cita], ahora: datetime) -> str:
    """«Mientras no estabas: Reunión (13:00) y Dentista (ayer, 17:00)»."""
    partes = []
    for c in sorted(citas, key=lambda c: c.inicio):
        cuando = hora_corta(c.inicio)
        if c.inicio.date() != ahora.date():
            cuando = f"{texto_dia(c.inicio.date(), ahora.date())}, {cuando}"
        partes.append(f"{c.nombre} ({cuando})")
    return tx("recordatorio.perdidas", lista=enumerar(partes))


def texto_proximo(r: dict, ahora: datetime) -> str:
    cuando = proximo_aviso(r, ahora)
    if cuando is None:
        return tx("recordatorio.no_avisara")
    return tx("recordatorio.proximo", dia=texto_dia(cuando.date(), ahora.date()), hora=hora_corta(cuando))


def texto_apuntado(r: dict, ahora: datetime) -> str:
    """«Apuntado: Reunión, hoy a las 13:00»."""
    dia = texto_dia(date.fromisoformat(r["fecha"]), ahora.date())
    return tx("rapido.apuntado", nombre=r["nombre"], dia=dia, hora=r["hora"].removeprefix("0"))


def texto_marca(cita: Cita) -> str:
    return tx("recordatorio.marca", nombre=cita.nombre, hora=hora_corta(cita.inicio))


# --------------------------------------------------------------------- agenda
class Agenda:
    """
    Los recordatorios y lo que se ha avisado de cada cita. `avanzar` da los avisos que
    han vencido desde la última vez que se miró, sea hace un segundo o un fin de semana.
    """

    def __init__(self, datos=None, estado=None) -> None:
        self.datos = normalizar(datos)
        self.estado = normalizar_estado(estado)

    def _apuntar(self, cita: Cita, **cambios) -> None:
        anterior = self.estado["citas"].get(cita.clave, {"avisada": None, "pospuesta": None})
        self.estado["citas"][cita.clave] = {**anterior, **cambios}

    def _no_posponer(self, ident: str) -> None:
        for clave, c in self.estado["citas"].items():
            if clave.rpartition("|")[0] == ident:
                c["pospuesta"] = None

    def avanzar(self, ahora: datetime) -> tuple[list[Cita], list[Cita]]:
        """
        (las que sacan ventana, las que empezaron hace demasiado). Como mucho una por
        recordatorio: la última que tocaba.
        """
        desde = min(self.estado["mirado"] or ahora, ahora)
        # Un reloj que va hacia atrás no repite nada: lo avisado queda apuntado por cita.
        self.estado["mirado"] = ahora
        desde = max(desde, ahora - MIRAR_ATRAS)
        ventanas, perdidas = [], []
        for r in self.datos["recordatorios"]:
            if not r["activo"]:
                continue
            vencidas = []                   # (cuándo tocaba, cita, antelación o None si se pospuso)
            for cita in citas_de(r, desde.date(), ahora.date() + timedelta(days=ANTELACION_MAX // 1440)):
                avisada = self.estado["citas"].get(cita.clave, {}).get("avisada")
                for a in r["antelaciones"]:
                    cuando = cita.inicio - timedelta(minutes=a)
                    if desde < cuando <= ahora and (avisada is None or a < avisada):
                        vencidas.append((cuando, cita, a))
            for cita in self._pospuestas(r):
                cuando = self.estado["citas"][cita.clave]["pospuesta"]
                if cuando <= ahora:
                    vencidas.append((cuando, cita, None))
            if not vencidas:
                continue
            cuando, cita, _ = max(vencidas, key=lambda v: (v[0], -v[1].inicio.timestamp()))
            for _, c, a in vencidas:
                previa = self.estado["citas"].get(c.clave, {}).get("avisada")
                self._apuntar(c, avisada=min((x for x in (previa, a) if x is not None), default=None))
            self._no_posponer(r["id"])
            tarde = ahora - max(cuando, cita.inicio) > TARDE
            (perdidas if tarde else ventanas).append(cita)
        return ventanas, perdidas

    def _pospuestas(self, r: dict) -> list[Cita]:
        """Las que están esperando, si el recordatorio sigue teniendo esa cita."""
        citas = []
        for clave, c in self.estado["citas"].items():
            ident, _, inicio = clave.rpartition("|")
            if ident == r["id"] and c["pospuesta"]:
                cita = Cita(r["id"], r["nombre"], datetime.fromisoformat(inicio))
                if self.vigente(cita):
                    citas.append(cita)
        return citas

    def vigente(self, cita: Cita) -> bool:
        """¿Sigue estando? Se puede haber borrado, apagado o cambiado de hora."""
        return any(
            r["id"] == cita.id and r["activo"]
            and any(c.inicio == cita.inicio for c in citas_de(r, cita.inicio.date(), cita.inicio.date()))
            for r in self.datos["recordatorios"]
        )

    def nombre(self, cita: Cita) -> str:
        return next((r["nombre"] for r in self.datos["recordatorios"] if r["id"] == cita.id), cita.nombre)

    def posponer(self, cita: Cita, ahora: datetime) -> None:
        self._apuntar(cita, pospuesta=ahora + POSPONER)

    def quedan(self, ahora: datetime) -> bool:
        """¿Falta algún aviso hoy, o hay alguno pospuesto?"""
        for r in self.datos["recordatorios"]:
            if r["activo"]:
                proximo = proximo_aviso(r, ahora)
                if self._pospuestas(r) or (proximo and proximo.date() == ahora.date()):
                    return True
        return False

    def limpiar(self, ahora: datetime, abiertas=()) -> bool:
        """Borra los de una vez que ya han pasado. True si ha cambiado algo."""
        def sirve(r: dict) -> bool:
            return (
                r["repite"] != "una" or date.fromisoformat(r["fecha"]) >= ahora.date()
                or r["id"] in abiertas or (r["activo"] and bool(self._pospuestas(r)))
            )
        quedan = [r for r in self.datos["recordatorios"] if sirve(r)]
        limite = ahora - GUARDAR_CITAS
        self.estado["citas"] = {
            k: c for k, c in self.estado["citas"].items()
            if (c["pospuesta"] or datetime.fromisoformat(k.rpartition("|")[2])) >= limite
        }
        if len(quedan) == len(self.datos["recordatorios"]):
            return False
        self.datos = {**self.datos, "recordatorios": quedan}
        return True

    def estado_a_json(self) -> dict:
        mirado = self.estado["mirado"]
        return {
            "version": 1, "mirado": mirado.isoformat() if mirado else None,
            "citas": {
                k: {**c, "pospuesta": c["pospuesta"].isoformat() if c["pospuesta"] else None}
                for k, c in self.estado["citas"].items()
            },
        }


# ------------------------------------------------------------------- ficheros
class AgendaGuardada(Agenda):
    """La agenda con sus ficheros: los lee, los guarda y se entera de los cambios de fuera."""

    def __init__(self) -> None:
        self._vigia = config.Vigia(rutas.recordatorios())       # antes de leer
        datos = leer_o_apartar(rutas.recordatorios())
        if not isinstance(datos, dict):
            self._vigia.olvidar()           # si estaba cogido por otro programa, se reintenta
        super().__init__(datos, leer_json(rutas.recordatorios_estado()))
        self._avisar_si_sobra(datos)

    def _avisar_si_sobra(self, datos) -> None:
        if datos is not None and _sobra_algo(datos):
            config.apartar(rutas.recordatorios())

    def recargar(self, ahora: datetime) -> bool:
        """Aplica lo que se haya cambiado en el fichero. True si hay algo distinto."""
        datos = self._vigia.leer()
        if datos is None:
            return False
        # Antes de comparar: una fila mal escrita no cambia nada, pero se perdería al guardar
        self._avisar_si_sobra(datos)
        nuevos = normalizar(datos)
        if nuevos == self.datos:
            return False
        self.datos = nuevos
        self.guardar_estado(ahora)
        return True

    def cambiar(self, datos: dict, ahora: datetime) -> bool:
        """Lo que llega de los ajustes. False si no se ha podido guardar."""
        self.datos = normalizar(datos)
        return self.guardar_datos() and self.guardar_estado(ahora)

    def anadir(self, r: dict) -> bool:
        """Uno más. Si no se puede guardar no se queda a medias: False y todo como estaba."""
        if self._vigia.sin_ver():
            return False                    # otro programa lo tiene cogido: no se sabe qué hay dentro
        antes = self.datos
        self.datos = {**antes, "recordatorios": [*antes["recordatorios"], r]}
        if self.guardar_datos():
            return True
        self.datos = antes
        return False

    def guardar_datos(self) -> bool:
        """Lo que se haya escrito a mano y no se entienda no se pisa sin dejar copia."""
        ruta = rutas.recordatorios()
        sobra = _sobra_algo(leer_json(ruta)) and os.path.exists(ruta)
        if sobra and not config.apartar(ruta):
            return False
        return escribir_json(ruta, {"version": 1, **self.datos})

    def guardar_estado(self, ahora: datetime | None = None) -> bool:
        """
        Con `ahora`, se da por mirado todo lo anterior: a un recordatorio recién puesto no
        se le reclama lo que ya había pasado.
        """
        if ahora:
            self.estado["mirado"] = max(self.estado["mirado"] or ahora, ahora)
        return escribir_json(rutas.recordatorios_estado(), self.estado_a_json())


def apilar(
    tamanos: list[tuple[int, int]], centro: float, base: int, limites, hueco: int,
) -> list[tuple[int, int]]:
    """
    Esquina de cada ventana, una encima de otra desde `base`. Si no caben a lo alto,
    siguen en otra columna, hacia donde haya más sitio.
    """
    izq, arriba, der, _ = limites
    sentido = 1 if centro < (izq + der) / 2 else -1
    posiciones, y, ancho = [], base, 0
    for w, h in tamanos:
        if y - h < arriba and y != base:
            centro, y, ancho = centro + sentido * (ancho + hueco), base, 0
        x = math.floor(max(izq + hueco, min(der - w - hueco, centro - w / 2)) + 0.5)
        posiciones.append((x, y - h))
        y, ancho = y - h - hueco, max(ancho, w)
    return posiciones


def esquivar(caja, obstaculo, limites, hueco: int) -> tuple[float, float]:
    """
    Dónde poner una burbuja (x, y, ancho, alto) para que no se cruce con las ventanas de
    los recordatorios: encima y, si no cabe, al lado con más sitio.
    """
    x, y, w, h = caja
    if obstaculo is None:
        return x, y
    o_izq, o_arriba, o_der, o_abajo = obstaculo
    if x + w <= o_izq or x >= o_der or y + h + hueco <= o_arriba or y >= o_abajo:
        return x, y
    izq, arriba, der, _ = limites
    if o_arriba - hueco - h > arriba:
        return x, o_arriba - hueco - h
    if o_izq - izq >= der - o_der:
        return o_izq - hueco - w, y
    return o_der + hueco, y
