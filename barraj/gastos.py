"""
Mis gastos: qué se paga con lo que se va ganando. Sin Tk ni Windows.

El dinero va en céntimos enteros y el tiempo, en segundos. Hay dos ficheros:
`gastos.json`, con lo que escribe el usuario, y `gastos_estado.json`, con las
horas, el sorteo del periodo y lo ahorrado para las metas.

Solo pagan las horas EN DIRECTO (con la barra encendida). Las AUTOCOMPLETADAS
son las que faltan en los días ya pasados hasta llegar al horario: cuentan como
ganadas, pero no pagan nada, salvo lo que ya no dé tiempo a pagar en directo.
"""

import calendar
import copy
import math
import random
import uuid
from datetime import date, datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal

from . import rutas
from .config import entero, escribir_json, leer_o_apartar
from .textos import ES, tx
from .tiempo import formatear_corto

PERIODICIDADES = ("semanal", "mensual", "trimestral", "anual")
TIPOS_SUELDO = ("hora", "periodo")
REPARTOS = ("igual", "prioridad")
IMPORTE_MAX = 100_000_000           # céntimos: un millón de euros
AVISO_MINIMO_S = 5 * 60             # por debajo, un gasto solo avisa al terminar
PERIODOS_MAX = 600                  # al estimar fechas: más allá, «nunca»
CASI = 1e-6
HORARIO_FABRICA = [480] * 5 + [0, 0]     # el que traía hasta la 4.0, cuando era suyo


# ------------------------------------------------------------------- importes
def leer_importe(texto) -> int:
    """
    Céntimos de «12», «12,5», «12.50», «1.600» o «1.600,50 €». ValueError si no
    es un importe. Un punto seguido de tres cifras separa los miles.
    """
    limpio = "".join(str(texto).replace("€", "").split())
    if "," in limpio:
        limpio = limpio.replace(".", "").replace(",", ".")
    elif limpio.count(".") > 1 or len(limpio.partition(".")[2]) == 3:
        limpio = limpio.replace(".", "")
    if not limpio.replace(".", "", 1).isdecimal():
        raise ValueError("no es un importe")
    centimos = int((Decimal(limpio) * 100).quantize(Decimal(1), ROUND_HALF_UP))
    if centimos > IMPORTE_MAX:
        raise ValueError("demasiado grande")
    return centimos


def formatear_importe(centimos: float) -> str:
    centimos = math.floor(centimos + 0.5)
    euros, resto = divmod(abs(centimos), 100)
    decimales = f",{resto:02d}" if resto else ""
    return ("-" if centimos < 0 else "") + f"{euros:,}".replace(",", ".") + decimales + " €"


# --------------------------------------------------------- lo que pone el usuario
def gastos_por_defecto() -> dict:
    return {
        "activo": False,
        "avisos": True,
        "sueldo": {"tipo": "periodo", "por_hora": 0, "neto": 0},
        "horario": list(HORARIO_FABRICA),   # copia del de General, que es el que manda
        "dia_inicio": 1,
        "gastos": [],                       # {"id", "nombre", "precio", "periodicidad"}
        "metas": [],                        # {"id", "nombre", "importe", "fecha": "2027-03" o None}
        "parte_libre": 25,                  # % de lo que sobra para las metas sin fecha
        "reparto": "igual",
    }


def _mes(valor) -> str | None:
    try:
        return datetime.strptime(valor, "%Y-%m").strftime("%Y-%m")
    except (TypeError, ValueError):
        return None


def _partidas(valor, importe: str, extra) -> list[dict]:
    """Gastos o metas válidos, cada uno con su identificador, que no se repite."""
    resultado, vistos = [], set()
    for p in valor if isinstance(valor, list) else []:
        if not isinstance(p, dict) or not isinstance(p.get("nombre"), str):
            continue
        nombre = " ".join(p["nombre"].split())[:60]
        cantidad = entero(p.get(importe), 0, IMPORTE_MAX, 0)
        if not nombre or not cantidad:
            continue
        ident = p.get("id")
        if not isinstance(ident, str) or not ident or ident in vistos:
            ident = uuid.uuid4().hex[:12]
        vistos.add(ident)
        resultado.append({"id": ident, "nombre": nombre, importe: cantidad, **extra(p)})
    return resultado


def normalizar_gastos(datos) -> dict:
    base = gastos_por_defecto()
    if not isinstance(datos, dict):
        return base
    sueldo = datos.get("sueldo") if isinstance(datos.get("sueldo"), dict) else {}
    horario = datos.get("horario")
    if not isinstance(horario, list) or len(horario) != 7:
        horario = base["horario"]
    return {
        "activo": bool(datos.get("activo", False)),
        "avisos": bool(datos.get("avisos", True)),
        "sueldo": {
            "tipo": sueldo["tipo"] if sueldo.get("tipo") in TIPOS_SUELDO else "periodo",
            "por_hora": entero(sueldo.get("por_hora"), 0, IMPORTE_MAX, 0),
            "neto": entero(sueldo.get("neto"), 0, IMPORTE_MAX, 0),
        },
        "horario": [entero(m, 0, 24 * 60, 0) for m in horario],
        "dia_inicio": entero(datos.get("dia_inicio"), 1, 31, 1),
        "gastos": _partidas(datos.get("gastos"), "precio", lambda g: {
            "periodicidad": g["periodicidad"] if g.get("periodicidad") in PERIODICIDADES else "mensual",
        }),
        "metas": _partidas(datos.get("metas"), "importe", lambda m: {"fecha": _mes(m.get("fecha"))}),
        "parte_libre": entero(datos.get("parte_libre"), 0, 100, 25),
        "reparto": datos["reparto"] if datos.get("reparto") in REPARTOS else "igual",
    }


# ------------------------------------------------------------------- periodos
Periodo = tuple[date, date]         # [inicio, fin)


def _empieza(anio: int, mes: int, dia: int) -> date:
    """El día de inicio de ese mes; si el mes es más corto, su último día."""
    anio, mes = anio + (mes - 1) // 12, (mes - 1) % 12 + 1
    return date(anio, mes, min(dia, calendar.monthrange(anio, mes)[1]))


def periodo_de(dia: date, dia_inicio: int) -> Periodo:
    mes = dia.month if dia >= _empieza(dia.year, dia.month, dia_inicio) else dia.month - 1
    return _empieza(dia.year, mes, dia_inicio), _empieza(dia.year, mes + 1, dia_inicio)


def dias(desde: date, hasta: date) -> list[date]:
    return [desde + timedelta(days=i) for i in range((hasta - desde).days)]


def segundos_horario(datos: dict, desde: date, hasta: date) -> int:
    return 60 * sum(datos["horario"][d.weekday()] for d in dias(desde, hasta))


def tarifa(datos: dict, periodo: Periodo) -> float:
    """Céntimos por segundo trabajado."""
    if datos["sueldo"]["tipo"] == "hora":
        return datos["sueldo"]["por_hora"] / 3600
    segundos = segundos_horario(datos, *periodo)
    return datos["sueldo"]["neto"] / segundos if segundos else 0.0


def ingreso_previsto(datos: dict, periodo: Periodo) -> float:
    return tarifa(datos, periodo) * segundos_horario(datos, *periodo)


def coste_periodo(gasto: dict, periodo: Periodo) -> int:
    """La parte del gasto que toca en el periodo, que siempre es de un mes."""
    precio = gasto["precio"]
    coste = {
        "semanal": precio * (periodo[1] - periodo[0]).days / 7,
        "mensual": precio, "trimestral": precio / 3, "anual": precio / 12,
    }[gasto["periodicidad"]]
    return max(1, math.floor(coste + 0.5))


def periodos_hasta(periodo: Periodo, fecha: str, dia_inicio: int) -> int:
    """Periodos, con el actual, que acaban antes de que empiece ese mes. Uno como mínimo."""
    limite = datetime.strptime(fecha, "%Y-%m").date()
    n, fin = 0, periodo[1]
    while fin <= limite and n < PERIODOS_MAX:
        n += 1
        fin = periodo_de(fin, dia_inicio)[1]
    return max(1, n)


def mes_tras(periodo: Periodo, n: int, dia_inicio: int) -> str:
    """Primer mes que empieza cuando ya han acabado n periodos, contando el actual."""
    fin = periodo[1]
    for _ in range(n - 1):
        fin = periodo_de(fin, dia_inicio)[1]
    return (fin if fin.day == 1 else _empieza(fin.year, fin.month + 1, 1)).strftime("%Y-%m")


# --------------------------------------------------------------------- tramos
def unir(tramos) -> list[list[int]]:
    """Une los tramos que se pisan: un rato trabajado no cuenta dos veces."""
    resultado: list[list[int]] = []
    for desde, hasta in sorted(tramos):
        if hasta <= desde:
            continue
        if resultado and desde <= resultado[-1][1]:
            resultado[-1][1] = max(resultado[-1][1], hasta)
        else:
            resultado.append([desde, hasta])
    return resultado


def tramos_trabajo(tramos: list[tuple[datetime, str]], ahora: datetime) -> list[list[int]]:
    """Los ratos de trabajo de una jornada, en segundos desde 1970."""
    finales = [d for d, _ in tramos[1:]] + [ahora]
    return unir(
        (int(desde.timestamp()), int(min(hasta, ahora).timestamp()))
        for (desde, modo), hasta in zip(tramos, finales) if modo == "trabajo"
    )


# -------------------------------------------------------------------- reparto
def repartir(total: float, huecos: list[float], reparto: str) -> list[float]:
    """
    Reparte `total` sin pasar de lo que cabe en cada hueco: por orden, o a
    partes iguales (lo que no cabe en uno pasa a los demás).
    """
    partes = [0.0] * len(huecos)
    quedan = max(0.0, total)
    if reparto == "prioridad":
        for i, hueco in enumerate(huecos):
            partes[i] = min(float(hueco), quedan)
            quedan -= partes[i]
        return partes
    abiertos = [i for i, h in enumerate(huecos) if h > 0]
    while abiertos and quedan > CASI:
        parte = quedan / len(abiertos)
        for i in abiertos:
            mas = min(parte, huecos[i] - partes[i])
            partes[i] += mas
            quedan -= mas
        abiertos = [i for i in abiertos if huecos[i] - partes[i] > CASI]
    return partes


# --------------------------------------------------------------------- estado
def estado_vacio() -> dict:
    return {
        "periodo": None,                    # ["2026-12-01", "2027-01-01"]
        "orden": [],                        # el sorteo del periodo
        "directo": {},                      # día -> tramos de jornadas ya cerradas
        "actual": None,                     # {"dia", "tramos"} de la jornada en curso
        "auto_usado": 0.0,                  # segundos autocompletados que han pagado algo
        "auto_dia": None,                   # último día en que se miró si hacían falta
        "avisado": [],
        "cuotas": {},                       # meta -> {"cuota", "n", "importe", "fecha"}
        "metas": {},                        # meta -> {"ahorrado", "aportes", "conseguida"}
    }


def _tramos_validos(valor) -> list[list[int]]:
    return unir(
        (t[0], t[1]) for t in valor
        if isinstance(t, list) and len(t) == 2 and all(type(v) is int for v in t)
    )


def _dia(valor) -> str:
    return date.fromisoformat(valor).isoformat()


def _textos(valor) -> list[str]:
    return [v for v in valor if isinstance(v, str)]


def _cuota(c: dict) -> dict:
    if not all(type(c[k]) is int for k in ("cuota", "n", "importe")) or c["n"] < 1 or not _mes(c["fecha"]):
        raise ValueError("cuota no válida")
    return {k: c[k] for k in ("cuota", "n", "importe", "fecha")}


def _ahorro(m: dict) -> dict:
    return {
        "ahorrado": entero(m.get("ahorrado"), 0, IMPORTE_MAX, 0),
        "aportes": entero(m.get("aportes"), 0, PERIODOS_MAX, 0),
        "conseguida": bool(m.get("conseguida", False)),
    }


def normalizar_estado(datos) -> dict:
    """Clave a clave: una dañada se queda vacía y no se lleva por delante las demás."""
    e = estado_vacio()
    if not isinstance(datos, dict):
        return e
    lectores = {
        "periodo": lambda v: [_dia(v[0]), _dia(v[1])] if v else None,
        "orden": _textos,
        "directo": lambda v: {_dia(d): _tramos_validos(t) for d, t in v.items()},
        "actual": lambda v: {"dia": _dia(v["dia"]), "tramos": _tramos_validos(v["tramos"])} if v else None,
        "auto_usado": lambda v: max(0.0, float(v)),
        "auto_dia": lambda v: _dia(v) if v else None,
        "avisado": _textos,
        "cuotas": lambda v: {i: _cuota(c) for i, c in v.items()},
        "metas": lambda v: {i: _ahorro(m) for i, m in v.items()},
    }
    for clave, leer in lectores.items():
        try:
            e[clave] = leer(datos[clave])
        except (KeyError, IndexError, TypeError, ValueError, AttributeError):
            pass
    if e["periodo"] and e["periodo"][0] >= e["periodo"][1]:
        e["periodo"] = None
    return e


class Cuentas:
    """Los datos del usuario, las horas y el sorteo, y lo que sale de juntarlos."""

    def __init__(self, datos=None, estado=None, azar: random.Random | None = None) -> None:
        self.datos = normalizar_gastos(datos)
        self.estado = normalizar_estado(estado)
        self.azar = azar or random.Random()

    @property
    def activo(self) -> bool:
        """Encendido y con lo mínimo para calcular: sueldo y horario."""
        sueldo = self.datos["sueldo"]
        importe = sueldo["por_hora" if sueldo["tipo"] == "hora" else "neto"]
        return self.datos["activo"] and importe > 0 and any(self.datos["horario"])

    @property
    def periodo(self) -> Periodo:
        desde, hasta = self.estado["periodo"]
        return date.fromisoformat(desde), date.fromisoformat(hasta)

    def cambiar_datos(self, datos) -> None:
        self.datos = normalizar_gastos(datos)
        if not self.activo:
            # Los meses apagado no cuentan. Lo ahorrado para las metas se queda.
            self.estado["periodo"] = None
        ids = {m["id"] for m in self.datos["metas"]}
        self.estado["metas"] = {i: m for i, m in self.estado["metas"].items() if i in ids}

    # ----------------------------------------------------------------- horas
    def directo(self, dia: date) -> int:
        clave, actual = dia.isoformat(), self.estado["actual"]
        tramos = list(self.estado["directo"].get(clave, []))
        if actual and actual["dia"] == clave:
            tramos += actual["tramos"]
        return sum(b - a for a, b in unir(tramos))

    def _directo_total(self) -> int:
        return sum(self.directo(d) for d in dias(*self.periodo))

    def _auto_total(self, hoy: date) -> int:
        """Lo que falta hasta el horario en los días ya pasados del periodo."""
        return sum(
            max(0, 60 * self.datos["horario"][d.weekday()] - self.directo(d))
            for d in dias(self.periodo[0], min(hoy, self.periodo[1]))
        )

    def registrar(self, dia: date, tramos: list[list[int]]) -> None:
        """Los ratos de trabajo de la jornada en curso, enteros: sustituyen a los de antes."""
        actual = self.estado["actual"]
        if actual and actual["dia"] != dia.isoformat():
            self.cerrar_dia()
        self.estado["actual"] = {"dia": dia.isoformat(), "tramos": unir(tramos)}

    def cerrar_dia(self) -> None:
        actual = self.estado["actual"]
        if actual:
            previos = self.estado["directo"].get(actual["dia"], [])
            self.estado["directo"][actual["dia"]] = unir([*previos, *actual["tramos"]])
            self.estado["actual"] = None

    # ----------------------------------------------------------------- metas
    def _meta(self, ident: str) -> dict:
        return self.estado["metas"].setdefault(
            ident, {"ahorrado": 0, "aportes": 0, "conseguida": False}
        )

    def _pendiente(self, meta: dict) -> int:
        """Lo que falta, sin contar lo que se lleve ganado en este periodo."""
        return max(0, meta["importe"] - self._meta(meta["id"])["ahorrado"])

    def _sobra(self) -> float:
        """Lo que se espera que sobre este periodo tras los gastos."""
        return ingreso_previsto(self.datos, self.periodo) - sum(
            coste_periodo(g, self.periodo) for g in self.datos["gastos"]
        )

    def _fijar_cuotas(self) -> None:
        """
        Cuota de cada meta con fecha: lo pendiente al empezar el periodo entre
        los que faltan. Juntas nunca pasan de lo que sobra: una meta no deja un
        gasto sin pagar.
        """
        metas = [m for m in self.datos["metas"] if m["fecha"] and self._pendiente(m)]
        faltan = [periodos_hasta(self.periodo, m["fecha"], self.datos["dia_inicio"]) for m in metas]
        pedidas = [math.ceil(self._pendiente(m) / n) for m, n in zip(metas, faltan)]
        partes = repartir(self._sobra(), pedidas, self.datos["reparto"])
        self.estado["cuotas"] = {
            m["id"]: {"cuota": int(parte + CASI), "n": n, "importe": m["importe"], "fecha": m["fecha"]}
            for m, n, parte in zip(metas, faltan, partes)
        }

    def _aporte_libre(self, sobrante: float) -> dict[str, float]:
        """Qué parte de lo que ha sobrado se lleva cada meta sin fecha."""
        metas = [m for m in self.datos["metas"] if not m["fecha"] and self._pendiente(m)]
        partes = repartir(
            max(0.0, sobrante) * self.datos["parte_libre"] / 100,
            [self._pendiente(m) for m in metas], self.datos["reparto"],
        )
        return {m["id"]: p for m, p in zip(metas, partes)}

    # ---------------------------------------------------------------- sorteo
    def partidas(self) -> list[dict]:
        """Gastos y cuotas del periodo en el orden del sorteo, con lo pagado de cada uno."""
        lista = {
            g["id"]: {"id": g["id"], "nombre": g["nombre"], "tipo": "gasto",
                      "coste": coste_periodo(g, self.periodo)}
            for g in self.datos["gastos"]
        }
        for m in self.datos["metas"]:
            cuota = self.estado["cuotas"].get(m["id"])
            if m["fecha"] and cuota and cuota["cuota"]:
                hechos = self._meta(m["id"])["aportes"]
                lista[m["id"]] = {
                    "id": m["id"], "nombre": m["nombre"], "tipo": "meta", "coste": cuota["cuota"],
                    "k": hechos + 1, "n": hechos + cuota["n"],
                }
        quedan = (self._directo_total() + self.estado["auto_usado"]) * tarifa(self.datos, self.periodo)
        orden = [i for i in self.estado["orden"] if i in lista]
        resultado = []
        for ident in [*orden, *(i for i in lista if i not in orden)]:
            p = lista[ident]
            p["pagado"] = min(float(p["coste"]), quedan)
            p["hecho"] = p["coste"] - p["pagado"] < CASI
            quedan = max(0.0, quedan - p["pagado"])
            resultado.append(p)
        return resultado

    def _sortear(self) -> None:
        """
        Baraja lo que aún no tiene sitio y lo mete en cualquier punto detrás de
        lo que se está pagando: lo ya pagado no se mueve.
        """
        partidas = self.partidas()
        orden = [p["id"] for p in partidas if p["id"] in self.estado["orden"]]
        nuevas = [p["id"] for p in partidas if p["id"] not in self.estado["orden"]]
        fijas = sum(1 for p in partidas if p["id"] in orden and p["pagado"] > 0)
        self.azar.shuffle(nuevas)
        for ident in nuevas:
            orden.insert(self.azar.randint(fijas, len(orden)), ident)
        if nuevas and "todo" in self.estado["avisado"]:
            self.estado["avisado"].remove("todo")
        self.estado["orden"] = orden

    # ------------------------------------------------------- paso del tiempo
    def _usar_autocompletadas(self, hoy: date) -> list[dict]:
        """
        Vacaciones: lo que no dé tiempo a pagar en directo en lo que queda de
        periodo se paga con las horas autocompletadas. Devuelve los gastos que
        han quedado pagados así.
        """
        partidas = self.partidas()
        antes = {p["id"] for p in partidas if p["hecho"]}
        pendiente = sum(p["coste"] - p["pagado"] for p in partidas) / tarifa(self.datos, self.periodo)
        por_delante = 0
        if hoy < self.periodo[1]:
            de_hoy = 60 * self.datos["horario"][hoy.weekday()]
            por_delante = segundos_horario(self.datos, hoy, self.periodo[1]) - min(self.directo(hoy), de_hoy)
        disponible = self._auto_total(hoy) - self.estado["auto_usado"]
        self.estado["auto_usado"] += max(0.0, min(pendiente - por_delante, disponible))
        return [p for p in self.partidas()
                if p["hecho"] and p["tipo"] == "gasto" and p["id"] not in antes]

    def _cerrar_periodo(self) -> list[dict]:
        """Último repaso: se paga lo que quede y lo de cada cuota pasa a su meta."""
        fin = self.periodo[1]
        pagados = self._usar_autocompletadas(fin)
        partidas = self.partidas()
        ganado = (self._directo_total() + self._auto_total(fin)) * tarifa(self.datos, self.periodo)
        aportes = {p["id"]: p["pagado"] for p in partidas if p["tipo"] == "meta"}
        aportes.update(self._aporte_libre(ganado - sum(p["coste"] for p in partidas)))
        for ident, centimos in aportes.items():
            if centimos >= 0.5:
                self._meta(ident)["ahorrado"] += math.floor(centimos + 0.5)
                self._meta(ident)["aportes"] += 1
        return pagados

    def _abrir_periodo(self, periodo: Periodo) -> None:
        self._poner_periodo(periodo)
        self.estado.update(orden=[], avisado=[])

    def _poner_periodo(self, periodo: Periodo) -> None:
        desde, hasta = (d.isoformat() for d in periodo)
        self.estado.update(periodo=[desde, hasta], auto_usado=0.0, auto_dia=None, cuotas={})
        self.estado["directo"] = {d: t for d, t in self.estado["directo"].items() if d >= desde}

    def _ajustar(self) -> None:
        self._fijar_cuotas()
        self._sortear()

    def avanzar(self, hoy: date) -> list[dict]:
        """
        Pone las cuentas al día y devuelve los avisos que tocan, cada uno
        {"tipo", "partidas", "segundos"}. Los tipos: fuera, pagado, cuota,
        conseguida, todo y empieza.
        """
        if not self.activo:
            return []
        dia_inicio, estreno = self.datos["dia_inicio"], self.estado["periodo"] is None
        fuera: dict[str, dict] = {}
        if estreno:
            self._abrir_periodo(periodo_de(hoy, dia_inicio))
        while hoy >= self.periodo[1]:
            self._ajustar()
            fuera.update({p["id"]: p for p in self._cerrar_periodo()})
            self._abrir_periodo(periodo_de(self.periodo[1], dia_inicio))
        if self.periodo != periodo_de(hoy, dia_inicio):     # ha cambiado el día de inicio
            self._poner_periodo(periodo_de(hoy, dia_inicio))
        self._ajustar()
        if self.estado["auto_dia"] != hoy.isoformat():
            fuera.update({p["id"]: p for p in self._usar_autocompletadas(hoy)})
            self.estado["auto_dia"] = hoy.isoformat()
        avisos = self._avisos(fuera)
        # Al estrenarlo, lo ya pagado no es noticia.
        return [a for a in avisos if a["tipo"] == "empieza"] if estreno else avisos

    def _avisos(self, fuera: dict[str, dict]) -> list[dict]:
        avisado, avisos = self.estado["avisado"], []

        def nuevo(clave: str) -> bool:
            if clave in avisado:
                return False
            avisado.append(clave)
            return True

        def avisar(tipo: str, partidas: list[dict], segundos: float = 0.0) -> None:
            avisos.append({"tipo": tipo, "partidas": partidas, "segundos": segundos})

        partidas = self.partidas()
        hechas = {p["id"]: p for p in partidas if p["hecho"] and nuevo(f"fin:{p['id']}")}
        if fuera:
            avisar("fuera", list(fuera.values()))
        pagados = [p for i, p in hechas.items() if i not in fuera and p["tipo"] == "gasto"]
        if pagados:
            avisar("pagado", pagados)
        for meta in self.resumen_metas():
            guardada = self._meta(meta["id"])
            if meta["conseguida"] and not guardada["conseguida"]:
                avisar("conseguida", [meta])
            elif not meta["conseguida"] and meta["id"] in hechas:
                avisar("cuota", [hechas[meta["id"]]])
            guardada["conseguida"] = meta["conseguida"] or (
                # Un descanso deshecho puede restar unos minutos: no se celebra dos veces.
                guardada["conseguida"] and meta["ahorrado"] >= 0.9 * meta["importe"]
            )

        pendiente = next((p for p in partidas if not p["hecho"]), None)
        if pendiente is None:
            if partidas and nuevo("todo"):
                avisar("todo", [])
        elif nuevo(f"ini:{pendiente['id']}"):
            por_segundo = tarifa(self.datos, self.periodo)
            if pendiente["coste"] / por_segundo >= AVISO_MINIMO_S:
                avisar("empieza", [pendiente], (pendiente["coste"] - pendiente["pagado"]) / por_segundo)
        return avisos

    # -------------------------------------------------------------- consultas
    def resumen_metas(self) -> list[dict]:
        """Cada meta con lo ahorrado, si cabe en lo que sobra y para cuándo sale."""
        partidas = {p["id"]: p for p in self.partidas()}
        costes = sum(p["coste"] for p in partidas.values())
        directo = self._directo_total() * tarifa(self.datos, self.periodo)
        libre = self._aporte_libre(directo - costes)
        previsto = self._aporte_libre(ingreso_previsto(self.datos, self.periodo) - costes)
        resultado = []
        for m in self.datos["metas"]:
            pendiente = self._pendiente(m)
            if m["fecha"]:
                cuota = self.estado["cuotas"].get(m["id"], {"cuota": 0, "n": 1})
                ritmo = float(cuota["cuota"])
                cabe = ritmo >= math.ceil(pendiente / cuota["n"])
                en_curso = partidas[m["id"]]["pagado"] if m["id"] in partidas else 0.0
            else:
                ritmo, cabe, en_curso = previsto.get(m["id"], 0.0), True, libre.get(m["id"], 0.0)
            ahorrado = min(float(m["importe"]), m["importe"] - pendiente + en_curso)
            conseguida = m["importe"] - ahorrado < CASI
            estimada = None
            if not conseguida and ritmo >= 1:
                n = math.ceil(pendiente / ritmo - CASI)
                if n <= PERIODOS_MAX:
                    estimada = mes_tras(self.periodo, n, self.datos["dia_inicio"])
            resultado.append({
                **m, "ahorrado": ahorrado, "conseguida": conseguida, "cuota": ritmo,
                "cabe": cabe, "estimada": estimada,
            })
        return resultado

    def deficit(self) -> bool:
        """¿Suman los gastos más de lo que se espera ganar?"""
        return self._sobra() < -0.5

    def ahora_pagando(self) -> dict | None:
        return next((p for p in self.partidas() if not p["hecho"]), None)

    def resumen(self, hoy: date) -> dict:
        """Lo que enseña la pantalla. No dice en qué orden se paga: es un sorteo."""
        por_segundo = tarifa(self.datos, self.periodo)
        directo, auto = self._directo_total(), self._auto_total(hoy)
        partidas = self.partidas()
        return {
            "periodo": self.estado["periodo"],
            "por_hora": por_segundo * 3600,
            "previsto": ingreso_previsto(self.datos, self.periodo),
            "directo_s": directo,
            "auto_s": auto,
            "ganado": (directo + auto) * por_segundo,
            "pagado": sum(p["pagado"] for p in partidas),
            "total": sum(p["coste"] for p in partidas),
            "partidas": {
                p["id"]: {"coste": p["coste"], "pagado": p["pagado"], "hecho": p["hecho"],
                          "segundos": p["coste"] / por_segundo}
                for p in partidas
            },
            "metas": {m["id"]: m for m in self.resumen_metas()},
            "ahora": self.ahora_pagando(),
            "deficit": self.deficit(),
        }


def simular(datos, estado, hoy: date) -> dict | None:
    """El resumen con otros datos, sin tocar los de verdad. None si faltan sueldo u horario."""
    cuentas = Cuentas({**normalizar_gastos(datos), "activo": True}, copy.deepcopy(estado), random.Random(0))
    if not cuentas.activo:
        return None
    cuentas.avanzar(hoy)
    return cuentas.resumen(hoy)


# --------------------------------------------------------------------- textos
def texto_pagando(partida: dict) -> str:
    return tx("gastos.ahora", nombre=partida["nombre"],
              porcentaje=int(100 * partida["pagado"] / partida["coste"]))


def texto_aviso(aviso: dict, azar=random) -> str:
    """Lo que dice la burbuja de un aviso de `avanzar`: una plantilla de su tipo, al azar."""
    tipo, partidas = aviso["tipo"], aviso["partidas"]
    if tipo == "pagado" and len(partidas) > 1:
        tipo = "pagados"
    elif tipo == "empieza" and partidas[0]["tipo"] == "meta":
        tipo = "empieza_meta"
    nombres = [p["nombre"] for p in partidas]
    nombre = ", ".join(nombres[:-1]) if len(nombres) > 1 else "".join(nombres)
    if len(nombres) > 1:
        nombre = tx("comun.y", lista=nombre, ultimo=nombres[-1])
    primera = partidas[0] if partidas else {}
    n = azar.randint(1, sum(k.startswith(f"burbuja_{tipo}.") for k in ES))
    return tx(f"burbuja_{tipo}.{n}", nombre=nombre, tiempo=formatear_corto(aviso["segundos"]),
              k=primera.get("k"), n=primera.get("n"))


# ------------------------------------------------------------------- ficheros
def cargar(horario: list[int]) -> Cuentas:
    """Con el horario de General: el del fichero solo es una copia."""
    cuentas = Cuentas(leer_o_apartar(rutas.gastos()), leer_o_apartar(rutas.gastos_estado()))
    cuentas.datos["horario"] = list(horario)
    return cuentas


def guardar_datos(cuentas: Cuentas) -> bool:
    """
    Con una copia del horario: si se vuelve a la 4.0 lo encuentra, y si no se pudo
    guardar la migración de las preferencias, al repetirla sale lo mismo.
    """
    return escribir_json(rutas.gastos(), {"version": 1, **cuentas.datos})


def guardar_estado(cuentas: Cuentas) -> bool:
    return escribir_json(rutas.gastos_estado(), {"version": 1, **cuentas.estado})
