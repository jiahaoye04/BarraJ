# Plan de trabajo · BarraJ 4.1.0 «A su hora»

> Documento de trabajo para **Claude Code**, acordado con el autor el 22 de
> diciembre de 2026. Léelo entero, con `CLAUDE.md`, antes de tocar código. Manda
> sobre `CLAUDE.md` y sobre `docs/HOJA_DE_RUTA.md` en lo que los contradiga.
>
> Al terminar, lo que siga siendo útil pasa a `docs/NOTAS_TECNICAS.md` y este
> fichero se borra.

---

## 0. En una línea

BarraJ sabe **cuánto trabajas cada día de la semana** y cuándo fichas de verdad, te
**recuerda las reuniones**, elige **colores al azar que combinan** en vez de arcoíris
y estrena **logo propio**.

## 1. Forma de trabajo

1. **Autonomía total**: sin preguntas ni permisos. Lo ambiguo se decide, se apunta
   como supuesto y se sigue. Un solo mensaje, al terminar.
2. Rama `release/4.1.0` (ya existe, con este plan y el logo). Un commit por bloque,
   con sus pruebas pasando.
3. **Los datos reales de `%APPDATA%\BarraJ\` no se tocan nunca.** Para probar, un
   `APPDATA` temporal en el entorno del proceso de prueba (`rutas.base_datos()` ya lo
   respeta).
4. **El autor tiene su BarraJ abierta: no la cierres** ni uses `BarraJ-cerrar.bat`. El
   mutex de instancia única es global: la de prueba necesita otro nombre. Añade una
   variable de entorno de desarrollo que lo cambie. Que la de prueba tampoco escriba
   en el registro (`Run`).
5. Pruebas con ventana, según `CLAUDE.md`. Variable de entorno para elegir monitor, si
   hace falta, como la `EXTRACTJ_MONITOR` de ExtractJ.
6. Las horas y los días se prueban con un reloj inyectado, no esperando.

## 2. Orden

1. **A** (logo) · 2. **B** (horario por días) · 3. **C** (margen de fichaje) ·
4. **D** (colores) · 5. **E** (recordatorios) · 6. **F** (escritorio remoto) ·
7. documentación y publicación.

---

## A. Logo e icono propios

El dibujo ya está hecho y elegido por el autor: **un atardecer sobre el agua**. En
`barraj/recursos/`:

- `logo_32.png` y `logo_16.png`: los originales, píxel a píxel. El de 16 está dibujado
  aparte, no es una reducción.
- `barraj.ico`: 16, 32, 64 y 256 px. Los grandes, por **vecino más cercano**. Si hay
  que rehacerlo: `python empaquetado/icono.py`.

**No los redibujes, suavices ni retoques.**

- Icono de la ventana de ajustes y del `.exe`, también al ejecutar desde el código.
- **Botón propio en la barra de tareas**: Windows agrupa por AppUserModelID, no por
  icono. `SetCurrentProcessExplicitAppUserModelID("jiahaoye04.BarraJ")` con `ctypes`,
  **antes de crear ninguna ventana y en los dos procesos** (la barra y `--ventana`).
- pywebview documenta `icon=` solo para otras plataformas. En Windows, ponlo en la
  ventana nativa (`forma.Icon`, en su hilo) y comprueba el botón de la barra,
  `Alt+Tab` y la barra de título.
- **La bandeja no cambia**: su círculo con los colores del modo da información (trabajo
  o descanso) que el logo no daría. En espera, sin jornada, sí va el logo.
- `compilar.py`: fuera `crear_icono()`; usa el `.ico` del paquete, e incluye
  `barraj/recursos/` en el ejecutable.
- El logo, también en la cabecera del README, ampliado sin suavizar.

---

## B. La duración, según el día

### Qué problema resuelve

El viernes se trabajan menos horas y hoy hay que cambiar la duración a mano. *Mis
gastos* ya tiene un horario semanal, pero la barra no lo usa. Además, *Empezar sola*
arranca también un sábado.

### Qué hace

- En **General**, en lugar de *Duración*, el **horario semanal**: siete casillas, de
  lunes a domingo; vacía = no se trabaja. Un botón copia el lunes al resto de días
  laborables.
- **Un solo horario para todo**: *Mis gastos* usa el mismo y lo enseña con un enlace a
  General, sin campo propio.
- La duración de la jornada es la de su día. `duracion_min` desaparece de la
  configuración y pasa a ser un valor de la jornada, en `estado.json`.
- **Solo hoy**: la duración de hoy se cambia sin tocar el horario, en Configurar y en
  la bandeja («Hoy trabajo…», con unas cuantas duraciones y «Otra…»). Es para los días
  de jornada intensiva.
- **Horas de otra fecha**: lista corta de excepciones «24/12 → 5:00», para dejarlas
  puestas antes. Una excepción vacía es un festivo. Las pasadas se borran solas a los
  60 días. *Mis gastos* no las mira: un festivo se cobra igual, y sigue
  autocompletándose con el horario, como hasta ahora.
- **Empezar sola** no arranca en un día sin horas: espera en la bandeja y no abre el
  diálogo. Desde la bandeja se empieza a mano; propone la duración del último día con
  horas.
- La curva «automática» depende de la duración: se vuelve a calcular con la de hoy.
- Una jornada que cruza la medianoche es del día en que empezó.

### Migración

- Si el horario de *Mis gastos* **se ha cambiado** respecto al de fábrica, manda ese.
- Si no, `duracion_min` de lunes a viernes, y nada en fin de semana.
- El sueldo por hora sale del horario: si *Mis gastos* está activado y su horario era
  el de fábrica, la tarifa puede cambiar. ⚠️ en el CHANGELOG y un aviso, una vez.
- **La jornada en curso no se mueve**: al actualizar a media jornada conserva su
  duración y su progreso.
- `preferencias.json` a la versión 4, con prueba de una configuración real de la 4.0
  (datos inventados).

---

## C. Margen de fichaje

- Con *Empezar sola* encendida, un campo: «Minutos desde que fichas hasta que estás
  en el PC» (0-60; de serie, 0).
- Al empezar sola, la hora es la de siempre (`hora_de_empezar`) menos ese margen. No
  puede caer en el día anterior.
- Se aplica **solo al empezar la jornada**, nunca al reanudar el equipo a media jornada.
- El aviso lo dice: «Jornada empezada a las 8:27, con 3 min de margen».
- Con *Empezar sola* apagada, el diálogo propone la hora con el margen ya restado; se ve
  y se puede cambiar.

---

## D. Colores al azar sin arcoíris

### Qué problema resuelve

Medido: 3 de cada 4 degradados al azar recorren al menos un tercio de la rueda de
color. No es solo cosa de los esquemas: `Degradado` interpola en OKLCH **girando el
tono**, así que entre dos colores opuestos pasa por todos los de en medio.

### Qué cambia

Solo los colores **al azar del trabajo**. No cambian los que elige el usuario, los
temas ni el descanso, que sigue siendo primavera.

Tres esquemas nuevos sustituyen a `analogos`, `triadico` y `dividido`:

| Esquema | Colores | Qué se ve |
|---|---|---|
| `tono` | 2, a 8-20° | Un color, de más oscuro a más claro |
| `vecinos` | 2, a 35-60° | De un color a su vecino: azul → violeta |
| `acento` | 2 casi iguales + 1 a 110-180° | Un color dominante y un toque de otro en un extremo |

Prototipo **probado con 600 jornadas por fondo** (`#1c1c1c`, `#cfcfcf`, `#e5e5e5`):
cero fallos, de 5 a 8 intentos de media, unos 5 ms, y los seis sextantes de tono
repartidos (del 7 al 22 %).

```python
# osc = luminancia(fondo) < .18
lo, hi = (.60, .86) if osc else (.42, .66)
c, s = azar.uniform(.16, .23), azar.choice((-1, 1))      # h = tono de la receta
tono:    [(lo+.02, c, h), (hi-.02, c*.75, h + s*U(8, 20))]      pesos 1, 1      cruces .8
vecinos: [(lo+.03, c, h), (hi-.04, c*.9,  h + s*U(35, 60))]     pesos 1, 1      cruces .6
acento:  [(lo+.05, c, h), (hi-.10, c*.9, h + s*12), (hi-.02, c, h + s*U(110, 180))]
                                                                pesos 1, 1, .9  cruces .6, .11
# La mitad de las veces se invierte: colores, pesos y cruces a la vez.
```

**Mezcla**, en OKLab directa (sin girar el tono):

```python
o = lab[0]
for i, peso in enumerate(pesos[:-1]):
    corte += peso / sum(pesos)
    u = limitar((t - corte) / cruces[i] + .5, 0, 1)
    o = mezcla(o, lab[i + 1], u * u * (3 - 2 * u))
```

**Descartes**:

- Apagados: croma real menor que `min(.115, .8 * tope)` o que `.085`. `tope` es el
  croma máximo que cabe en sRGB con esa luz y ese tono (caché por grados y
  centésimas). **Sin el tope, el cian no sale casi nunca** en fondo claro: no existe
  uno tan saturado.
- Marrones: tono de 30 a 118 con luz menor que .72 (oscuro) o .58 (claro).
- Contraste con la parte vacía menor que 1,8 en alguna de 41 muestras.
- Primer y último color a menos de .13.
- Descanso a menos de `DISTANCIA_MODOS`. Mídelo con la mezcla nueva: `separacion()`
  usa hoy `Degradado`.

**Reparto de tonos**: se sortea primero el sextante (60°) y se insiste en él hasta 40
intentos antes de pasar a otro. Si se sortea tono y esquema en cada intento, ganan
siempre los tonos fáciles.

### Encaje

- La mezcla nueva es una clase al lado de `Degradado`, con la misma interfaz (`en(t)`),
  para que `pintor.py` y la vista previa (`formulario.py`) no distingan. El reparto
  (pesos y cruces) viaja con los colores en `azar`.
- **Todo sitio que pinte los colores de hoy** tiene que usar la misma: barra, vista
  previa, bandeja y celebraciones.
- Estilo «En movimiento»: tiene que cerrar el ciclo sin corte. Vuelve al primer color
  con el cruce ancho (`tono` y `vecinos`) o con el estrecho (`acento`).
- **Los colores de hoy no cambian al actualizar**: un `azar` guardado sin reparto se
  sigue pintando con `Degradado` hasta tirar el dado o empezar otra jornada.
- **Favoritos**: se convierten sin perder ninguno, con su tono. `analogos` → `vecinos`;
  `triadico` y `dividido` → `acento`. El croma se lleva a .16-.23. Al usar uno, varía
  ±18° de tono, como ahora, y respeta el esquema.
- Prueba: ningún degradado nuevo de `tono` o `vecinos` recorre más de 90° de rueda, y
  500 jornadas por fondo sin caer en el degradado de reserva.
- Mira una hoja con 30 barras en claro y 30 en oscuro antes de darlo por bueno.

---

## E. Recordatorios

### Qué son

Avisos a una hora, puestos a mano: «Reunión a las 13:00». Página nueva en Configurar.

- **Campos**: nombre; hora; antelaciones (varias; de serie, 10 y 1 min; 0 es «a su
  hora»); repetición: una vez (con fecha), cada día, o días de la semana.
- Casilla para apagar uno sin borrarlo. Los de una vez se borran solos al día siguiente.
- Fichero propio, `recordatorios.json`, con escritura atómica y recarga en caliente como
  las preferencias.

### El aviso

- **Ventana propia, que no se va sola.** Las burbujas de ahora se cierran solas y los
  clics las atraviesan: no sirven. Mismo aspecto, con dos botones: **Vale** y **En 5
  min**.
- No roba el foco (`WS_EX_NOACTIVATE`): si estás escribiendo, no se come ninguna tecla.
- Sale **encima de la barra**, no junto al cursor, aunque los avisos estén
  configurados así: una ventana que se queda no puede perseguir al ratón.
- **Sale siempre**: con *No molestar*, con algo a pantalla completa, en descanso, con
  los avisos silenciados y sin jornada en curso (también en sábado).
- No compite con las burbujas: van por separado y no se tapan.
- Si coinciden varios, se apilan. Si sale otra antelación del mismo, sustituye a la
  anterior: nunca hay dos avisos de la misma reunión.
- El texto se actualiza solo: «Reunión en 10 min» → «ahora» → «empezó hace 5 min».
- **En 5 min** repite el aviso, aunque la hora ya haya pasado.
- Sin sonido en esta versión.

### El equipo suspendido o BarraJ cerrada

- Al volver, un solo aviso por recordatorio, el último que tocaba: «Reunión: empezó hace
  5 min».
- Si hace más de 60 min que empezó, no sale ventana: una burbuja normal, «Mientras no
  estabas: Reunión (13:00)».
- Lo ya avisado, visto o pospuesto se guarda: reiniciar BarraJ no lo repite.
- La hora es la del reloj de pared: un cambio de hora no mueve la reunión.

### Marca en la barra

- Una marca en el punto de la jornada en el que cae, con nombre y hora en el tooltip.
- La posición se calcula **como si trabajaras sin parar desde ahora**
  (`tiempo.posicion` / `instante_con_trabajo`), así que se mueve con los descansos.
  Antes de la jornada o después de la salida, sin marca.
- Se distingue de las marcas de los descansos y se puede apagar.

---

## F. Escritorio remoto como trabajo normal

- **Situación**: con un escritorio remoto (`mstsc.exe`) a pantalla completa, BarraJ
  cree que estás viendo un vídeo: no detecta los descansos y *No molestar* retiene
  avisos y celebración toda la jornada.
- **Qué hace**: si lo que está a pantalla completa es el cliente de Escritorio remoto,
  no cuenta como pantalla completa.
- Se reconoce por el **proceso** de la ventana en primer plano, sin leer su título:
  `mstsc.exe` y `msrdc.exe`. Lista corta en un solo sitio.
- La inactividad funciona igual: el ratón y el teclado siguen siendo los de este equipo.
- Interruptor en Ajustes, encendido de serie.
- La barra tiene que seguir viéndose encima con la sesión a pantalla completa en su
  monitor. Si no se puede, apúntalo en «A tener en cuenta».
- Supuesto: BarraJ corre en el PC del usuario, no dentro de la sesión remota.
- Sin un servidor al que conectarse no se puede probar del todo: prueba la detección
  con la ventana de `mstsc.exe` y **di en el mensaje final que falta la prueba real**.

---

## Fuera de esta versión

Calendario `.ics`, alta rápida de recordatorios desde la bandeja, sonido, resumen
semanal y «¿Has fichado?». Los dos primeros, a la hoja de ruta como ideas.

## 3. Documentación y publicación

Lo que pide `CLAUDE.md`, y además:

- Capturas nuevas de General, Barra y Recordatorios, con datos inventados.
- ⚠️ en el CHANGELOG para lo que cambia de comportamiento: *Empezar sola* no arranca
  sin horas ese día, *Duración* pasa a horario, y los estilos al azar.
- Título de la versión: «A su hora». Si encuentras uno mejor, cámbialo.

Publicar: pruebas en verde → este plan se borra en el último commit → push → PR →
fusión en `main` → `gh release create v4.1.0` con las notas → comprobar que la Action
adjunta el `.zip` y que los enlaces del CHANGELOG responden.

Después, **un solo mensaje** al autor, corto y en castellano:

1. Qué trae, en pocas líneas, y el enlace a la release.
2. Los **supuestos** que has decidido tú.
3. Qué se ha probado de verdad en Windows y qué no.
4. Cómo probarlo en 3-5 pasos.
