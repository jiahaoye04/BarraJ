"""Detector de la sacudida del ratón que cierra los avisos. Sin Tk ni Windows."""

# Cerrar una burbuja sacudiendo el ratón (zigzag horizontal corto y rápido)
# Los píxeles son lógicos (a 100 %): se multiplican por el escalado del monitor.
ZIGZAG_CAMBIOS = 2                  # cambios de sentido necesarios (→ ← →)…
ZIGZAG_VENTANA_S = 0.6              # …dentro de este tiempo
ZIGZAG_MIN_PX = 15                  # recorrido mínimo de cada tramo…
ZIGZAG_TRAMO_S = 0.25               # …dentro de este tiempo antes de darse la vuelta…
ZIGZAG_VELOCIDAD = 200              # …y a esta velocidad mínima (px lógicos por segundo)
ZIGZAG_HISTERESIS_PX = 4            # retroceso mínimo para contar un cambio de sentido
ZIGZAG_MAX_VERTICAL = 1.0           # movimiento vertical tolerado respecto al horizontal
ZIGZAG_MUESTREO_S = 0.004           # lectura del cursor en un hilo aparte (~250 Hz)


class DetectorZigzag:
    """
    Detecta una sacudida horizontal corta y rápida del ratón (→ ← →).

    Cada tramo (un sentido) es válido si, en los últimos ZIGZAG_TRAMO_S antes
    de darse la vuelta, hay un trozo de al menos ZIGZAG_MIN_PX recorrido a
    ZIGZAG_VELOCIDAD o más, con poca componente vertical. Solo cuenta esa
    parte rápida: da igual que antes el ratón estuviera quieto o moviéndose
    despacio. Con ZIGZAG_CAMBIOS cambios
    de sentido válidos dentro de ZIGZAG_VENTANA_S, la sacudida es válida, y se
    detecta en cuanto empieza el último tramo, sin esperar a que termine.
    """

    def __init__(self, escala: float = 1.0) -> None:
        self.min_px = ZIGZAG_MIN_PX * escala
        self.velocidad = ZIGZAG_VELOCIDAD * escala
        self.histeresis = ZIGZAG_HISTERESIS_PX * escala
        self.sentido = 0
        self.muestras: list[tuple[float, int, float]] = []   # (t, x, vertical acumulado)
        self.i_extremo = 0
        self.vertical = 0.0
        self.ultimo: tuple[int, int] | None = None
        self.cambios: list[float] = []

    def _tramo_valido(self) -> bool:
        t_ext, x_ext, v_ext = self.muestras[self.i_extremo]
        desde = t_ext - ZIGZAG_TRAMO_S
        for t, x, v in self.muestras[: self.i_extremo]:
            if t < desde:
                continue
            recorrido = abs(x_ext - x)
            if (
                recorrido >= self.min_px
                and recorrido / max(t_ext - t, 1e-3) >= self.velocidad
                and (v_ext - v) <= recorrido * ZIGZAG_MAX_VERTICAL
            ):
                return True
        return False

    def alimentar(self, x: int, y: int, t: float) -> bool:
        if self.ultimo is not None:
            self.vertical += abs(y - self.ultimo[1])
        self.ultimo = (x, y)
        self.muestras.append((t, x, self.vertical))

        if self.sentido == 0:
            # Sin sentido aún: la referencia es la muestra más antigua reciente.
            while len(self.muestras) > 1 and t - self.muestras[0][0] > ZIGZAG_TRAMO_S:
                self.muestras.pop(0)
            x0 = self.muestras[0][1]
            if abs(x - x0) >= self.histeresis:
                self.sentido = 1 if x > x0 else -1
                self.i_extremo = len(self.muestras) - 1
            return False

        x_ext = self.muestras[self.i_extremo][1]
        if (x - x_ext) * self.sentido >= 0:
            self.i_extremo = len(self.muestras) - 1     # sigue en el mismo sentido (o quieto)
        elif abs(x - x_ext) >= self.histeresis:
            if self._tramo_valido():
                self.cambios.append(t)
            else:
                self.cambios.clear()                    # un tramo lento o corto rompe la serie
            self.muestras = self.muestras[self.i_extremo:]
            self.i_extremo = len(self.muestras) - 1
            self.sentido = -self.sentido

        # Solo hacen falta las muestras de la ventana rápida antes del extremo.
        limite = self.muestras[self.i_extremo][0] - ZIGZAG_TRAMO_S - 0.05
        recorte = 0
        while recorte < self.i_extremo and self.muestras[recorte][0] < limite:
            recorte += 1
        if recorte:
            del self.muestras[:recorte]
            self.i_extremo -= recorte

        self.cambios = [c for c in self.cambios if t - c <= ZIGZAG_VENTANA_S]
        return len(self.cambios) >= ZIGZAG_CAMBIOS
