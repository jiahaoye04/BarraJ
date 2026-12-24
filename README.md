🇪🇸 Español · [🇬🇧 English](README.en.md)

<img src="docs/img/logo.png" width="128" alt="Logo de BarraJ: un atardecer sobre el agua">

# BarraJ

![Versión](https://img.shields.io/badge/versi%C3%B3n-4.2.0-2f81f7)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2011-555555)
![Dependencias](https://img.shields.io/badge/dependencias-pystray%20%C2%B7%20pillow%20%C2%B7%20pywebview-2e8b57)

**Una barra finísima encima de la barra de tareas que se llena a lo largo de
tu jornada laboral.**

BarraJ te dice de un vistazo cuánto llevas y cuánto te queda, sin ventanas, sin
alarmas y sin quitarte el foco. No se puede pulsar ni estorba: los clics la
atraviesan.

- Ves avanzar el día sin mirar el reloj.
- El descanso no cuenta como trabajo: tu hora de salida se recalcula sola.
- Te avisa con una burbuja junto al cursor cuando llevas la mitad o te
  quedan 10 minutos.
- Te recuerda la reunión de la una, y no se va hasta que lo ves.
- Si quieres, te dice qué gasto estás pagando con cada hora.
- Y al terminar, lo celebra.

> ### 🆕 Novedades de la 4.2 · «A mano»
>
> Un **panel** en la bandeja con lo que más usas, un **silencio** que calla todo menos la
> barra y **recordatorios en una línea**.
>
> [Leer las notas de la versión →](docs/notas-de-version/4.2.0.md) ·
> [Novedades de la 4.1 →](docs/notas-de-version/4.1.0.md)

---

## Índice

- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Primeros pasos](#primeros-pasos)
- [El icono de la bandeja](#el-icono-de-la-bandeja)
- [Trabajo y descanso](#trabajo-y-descanso)
- [Inicio con Windows](#inicio-con-windows)
- [Configuración](#configuración)
- [Avisos de hito](#avisos-de-hito)
- [Recordatorios](#recordatorios)
- [Brillo y avance por saltos](#brillo-y-avance-por-saltos)
- [Temas](#temas)
- [Mis gastos](#mis-gastos)
- [Al terminar la jornada](#al-terminar-la-jornada)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Si algo falla](#si-algo-falla)
- [Tus datos](#tus-datos)
- [Versiones](#versiones)

---

## Requisitos

**Windows 11.** Nada más, si usas `BarraJ.exe`.

Para ejecutarla desde el código hace falta también **Python 3.11 o superior**,
del instalador oficial de [python.org](https://www.python.org/downloads/), y
tres librerías:

```
pip install "pystray>=0.19.5,<0.20" pillow pywebview
```

---

## Instalación

1. Descarga `BarraJ-X.Y.Z-windows.zip` de la
   [última versión](https://github.com/jiahaoye04/BarraJ/releases/latest).
2. Descomprímelo donde vaya a quedarse. `BarraJ.exe` necesita la carpeta
   `_internal` que tiene al lado.
3. Haz doble clic en `BarraJ.exe`.

> **«Windows protegió su PC».** Puede salir la primera vez, porque el
> ejecutable no está firmado. Pulsa **Más información → Ejecutar de todas
> formas**.

### Desde el código

1. Descarga el repositorio: botón **Code → Download ZIP**, o
   `git clone https://github.com/jiahaoye04/BarraJ.git`.
2. Deja juntos `BarraJ.bat`, `BarraJ.pyw` y la carpeta `barraj`.
3. Haz doble clic en `BarraJ.bat`.

**Si al abrirlo no pasa nada**, mira [Si algo falla](#si-algo-falla).

### Actualizar desde la 2.x

Instala la 3.0 como si fuera nueva y ábrela. **No pulses *Terminar* en la
versión anterior**, porque borra el progreso del día: la 3.0 la cierra sola,
copia tus datos y sigue donde estaba. Después puedes borrar los ficheros de la
versión antigua.

### Actualizar desde la 3.0 o posterior

1. Cierra BarraJ. Si ya has acabado el día, con **Terminar** en la bandeja. Si
   tienes una jornada en marcha, finaliza BarraJ desde el **Administrador de
   tareas**: así no se borra el progreso.
2. Sustituye la carpeta por la nueva.
3. Ábrela como siempre.

La versión instalada aparece abajo a la izquierda en **Configurar**.

---

## Primeros pasos

1. Haz doble clic en `BarraJ.exe` (o en `BarraJ.bat`). Se abre la ventana de configuración.
2. Rellena:
   - **Hora de inicio**: a qué hora has empezado. Vale `9`, `9:30`, `9.30` o
     `9,30`.
   - **Horas de cada día**: cuánto trabajas, de lunes a domingo, sin contar los
     descansos. `8` o `8:30`. Los días que no trabajas, vacíos.
3. Pulsa **Empezar jornada**. La barra aparece abajo y empieza a llenarse.

Y ya está. No hay que hacer nada más durante el día.

> **Que no te lo pregunte todo cada mañana.** Activa **Recordar para los próximos
> días** y mañana vendrá todo rellenado. De fábrica son 8:30 horas de lunes a viernes. Y si activas
> [el inicio con Windows](#inicio-con-windows), puede empezar sola.

---

## El icono de la bandeja

Junto al reloj de Windows aparece un **círculo de color**: es el mando a
distancia del programa. Mientras espera al día siguiente, es el logo.

- **Clic izquierdo** → cambia entre **trabajo** y **descanso**.
- **Clic derecho** → abre el panel:

<img src="docs/img/panel.png" alt="El panel de la bandeja">

| En el panel | Qué hace |
|---|---|
| **Colores al azar** | Cambia los colores de la barra, solo por hoy. Púlsalo las veces que quieras; la ☆ los guarda en favoritos. |
| **Silenciar** | Calla todo menos la barra, [hasta mañana](#silenciar). |
| **Configurar** | Abre la ventana de configuración. |
| **Hoy trabajo** | − y + cambian la duración de hoy, de media en media hora. En **otra…** pones la que quieras. |
| **Recordar** | Un [recordatorio](#recordatorios) en una línea: `13:00 Reunión` o `20m Llamar`, y Enter. |
| **Mis gastos** y **Recordatorios** | Abren esa página de la configuración. |
| **Terminar** | Pregunta, cierra el programa y borra el progreso del día. |
| **Empezar ahora** | Solo sin jornada en marcha. La empieza en ese momento. |
| **Deshacer descanso automático** | Solo si lo hay. Devuelve a trabajo el último descanso marcado por inactividad. |

Se cierra con Esc, al pulsar fuera o con otro clic derecho. Con el teclado: Tab para moverte
y Enter para pulsar.

### Silenciar

Calla **todo lo que sale en pantalla menos la barra**: avisos, recordatorios y celebración.
El icono de la bandeja lleva una marca mientras dura.

- Se quita solo a las 5:00 o, si trabajas de noche, al acabar esa jornada. Reiniciar no lo
  quita.
- Los recordatorios que vencen, y los fallos al guardar, esperan en el panel hasta que pulsas
  **Visto**. Al acabar el silencio, una burbuja te dice cuáles.

> Si no ves el círculo, pulsa la flechita `^` de la barra de tareas: Windows
> esconde ahí los iconos nuevos. Arrástralo fuera para tenerlo siempre a la
> vista.

---

## Trabajo y descanso

- **Trabajo** (azul de serie): el tiempo cuenta para tu jornada.
- **Descanso** (verde de serie): el tiempo **no** cuenta. La barra se reajusta
  y tu hora de salida se retrasa.

Ejemplo: pones 8 horas y te tomas 1 hora para comer. Saldrás 9 horas después
de entrar.

Cada tramo se queda pintado en el color de su momento, así ves cómo ha ido el
día.

**¿Cuánto te queda?** Pon el ratón abajo del todo, sobre la barra. Aparece un
aviso con lo trabajado, el descanso acumulado, lo que falta y **a qué hora
sales**.

### Descanso automático

Opcional, en **Configurar → General**. Si pasas N minutos sin tocar ratón ni
teclado, la barra pasa a descanso **desde tu último movimiento**. Al volver,
una burbuja te dice cuánto ha contado.

No se marca en una **llamada** (con el micrófono o la cámara en uso) ni con algo
a **pantalla completa**, salvo el Escritorio remoto. Si aun así se equivoca, **Deshacer descanso automático**
en la bandeja.

---

## Inicio con Windows

En **Configurar → General → Arranque**:

- **Iniciar con Windows**: BarraJ se abre al iniciar sesión y te pide la hora
  de inicio.
- **Empezar sola**: no pregunta. La jornada empieza
  con la hora a la que inicias sesión o vuelves al equipo, y un aviso te la
  dice. Si no es correcta, cámbiala en **Configurar**. Los días sin horas en tu
  horario no empieza: espera en la bandeja.
- **Margen de fichaje**: los minutos desde que fichas hasta que estás en el PC. Se
  restan de la hora de inicio.

**¿Suspendes el equipo en vez de apagarlo?** También funciona. Al acabar la
jornada, la barra se quita y BarraJ espera en la bandeja. Cuando vuelves otro
día, empieza uno nuevo. Mientras espera, un clic en el icono abre
**Configurar**.

Si trabajas pasada la medianoche no se corta nada: solo hay día nuevo tras 3
horas sin tocar el equipo, y nunca empieza solo antes de las 5:00.

---

## Configuración

![La página Apariencia](docs/img/apariencia.png)

Ocho páginas. Casi todo lo visual se ve **en directo** en la barra mientras
tocas; **Cancelar** lo deja todo como estaba.

Sin **Recordar para los próximos días**, los cambios valen solo para hoy. El horario, las otras fechas, *Empezar sola*, el
margen, los favoritos, los recordatorios y Mis gastos se guardan siempre.

### General

![La página General](docs/img/general.png)

- **Hora de inicio** y **horas de trabajo de hoy**. Si cambias las horas, valen solo
  para hoy.
- **Horario**: las horas de cada día de la semana. Un día vacío es que no trabajas.
- **Horas de otra fecha**: para los días distintos, como «24/12 → 5:00». Sin horas, es
  un festivo. Se borran solas a los dos meses.
- **Avance de la barra**:
  - *Real*: ritmo constante.
  - *Equilibrado*: lento al principio y rápido al final, que es como se
    siente el día. Cuatro intensidades: Lineal, Suave, Media y Fuerte. De
    serie es *Automática*: la que mejor encaja con las horas de cada día.
- **Al completar la jornada**: celebrar y cerrar, o celebrar y **contar horas
  extra**.
- **Inactividad**: descanso automático.
- **Arranque**: [inicio con Windows](#inicio-con-windows), empezar sola y margen de
  fichaje.

### Barra

- **Visibilidad**:

| Modo | Qué hace |
|---|---|
| **Siempre visible** | Está ahí todo el día. |
| **Oculta** | Sube al dejar el ratón en el borde de abajo y se esconde 5 segundos después de quitarlo. |
| **Oculta, y se asoma de vez en cuando** | Además, se asoma sola cada N minutos durante unos segundos. |
| **Oculta, y aparece con cada salto** | Aparece 2 s antes de cada salto y se esconde al terminar. Solo con el avance por saltos; mejor con saltos de 10 min o más. |

- **Altura** de 2 a 8 píxeles, adaptada a la escala de cada pantalla, y **marcas** por cada hora trabajada.
- **Color en trabajo** y **en descanso**, cada uno con su estilo:

| Estilo | Qué hace |
|---|---|
| **Plano** | Un solo color. |
| **Degradado** | De 2 a 5 colores a lo largo de toda la barra. |
| **Cambiante** | Un color que recorre los tuyos según avanza la jornada. |
| **En movimiento** | Un degradado que se desplaza suavemente. |

- **Paletas**: Océano, Atardecer, Aurora, Neón, Bosque, Fuego, Lavanda y
  Grafito.
- **Colores de cada jornada**: los tuyos, **nuevos al azar** o al azar a partir
  de **tus favoritos**. Los del trabajo salen de tres estilos: un tono, dos vecinos o uno
  dominante con un toque de otro. El dado 🎲 los cambia solo por hoy. *Guardar en
  favoritos* guarda el estilo, no los colores: cada vez sale un degradado distinto de la
  misma familia.
- **Vista previa** animada, encima de los botones.

### Monitores

| Opción | Qué hace |
|---|---|
| **En un monitor fijo** | El que elijas. De serie, el principal. |
| **Siguiendo al ratón** | Pasa al monitor del cursor cuando lleva en él un segundo. |
| **En varios monitores, en cadena** | La jornada se reparte a partes iguales entre los que elijas en el mapa, en el orden en que los pulses. |

Si desconectas un monitor elegido, la barra se queda en los demás o vuelve al
principal, y regresa sola cuando lo conectes.

### Avisos, Recordatorios, Celebración, Apariencia y Mis gastos

Tienen su propia sección más abajo.

---

## Avisos de hito

Una burbuja te avisa cuando llegas a un punto que tú eliges. De serie aparece
**junto al cursor**, donde estás mirando:

- **Te sigue con suavidad.** Si mueves un poco el ratón, solo se mueve la
  colita, que siempre te señala; si te alejas, la burbuja te persigue.
- **No se puede pulsar**: tus clics pasan siempre a la ventana de debajo.
- **Para quitarla, sacude el ratón**: un zigzag corto y rápido a izquierda
  y derecha (→ ← →) basta, y desaparece al instante.
- **Dura lo que tarda en leerse**: 4 s + 0,3 s por palabra, entre 5 y 10 s.
  También se puede fijar un tiempo.

Si la prefieres sobre la punta de la barra, cámbialo en **Configurar →
Avisos → Dónde salen**. Debajo se elige su **color**: del tema, del modo actual o
personalizado.

En la misma página, cada hito tiene tipo, valor y mensaje:

| Tipo | Valor | Salta cuando… |
|---|---|---|
| **% de la jornada** | `25` | llevas el 25 % del trabajo efectivo |
| **Trabajado** | `6:00` | llevas 6 horas trabajadas |
| **Restante** | `0:30` | quedan 30 minutos |

- **Varias frases** separadas por `|`: cada día sale una al azar.
- **Variables**: `{restante}`, `{trabajado}`, `{salida}` y `{porcentaje}`.
  Ejemplo: `10 minutos. Sales a las {salida}.`
- Los porcentajes cuentan el **trabajo real**, no lo que se ve con el avance
  equilibrado.
- Cada hito salta **una vez al día**, aunque reinicies.
- **No molestar**: con un juego, un vídeo a pantalla completa, una
  presentación o la sesión bloqueada, los avisos esperan. El **Escritorio remoto** a
  pantalla completa es trabajo normal, y no los retiene. Se puede cambiar.
- **Aviso de descanso largo**, opcional, con la variable `{descanso}`.

---

## Recordatorios

![La página Recordatorios, con datos inventados](docs/img/recordatorios.png)

Avisos a una hora, en **Configurar → Recordatorios**. Para uno rápido, escríbelo en el
[panel de la bandeja](#el-icono-de-la-bandeja): `13:00 Reunión` o `20m Llamar`. Cada uno tiene
nombre, hora, minutos de antelación (varios, si quieres; `0` es a su hora) y cuándo se
repite: una vez, cada día o algunos días.

- Salen en una **ventana encima de la barra**, que no se va sola ni te quita el foco.
  **Vale** la cierra y **En 5 min** la repite.
- Salen con algo a pantalla completa, en un descanso y los días que no trabajas. BarraJ tiene
  que estar abierta. Si la has [silenciado](#silenciar), te esperan en el panel.
- Si el equipo estaba suspendido, al volver sale el último que tocaba. Si empezó hace
  más de una hora, una burbuja te dice cuál te has perdido.
- Una **marca en la barra** enseña dónde cae cada uno si trabajas sin parar desde ahora.
  Al pasar el ratón se ve cuál es.
- Los de una vez se borran solos al día siguiente.

---

## Brillo y avance por saltos

En **Configurar → Apariencia → Brillo de la punta**.

El **brillo** es un destello tipo cometa en la punta de la barra:

| Modo | Cuándo destella |
|---|---|
| **En cada píxel** | En cada píxel que avanza. |
| **Por píxeles** | Cada vez que la barra recorre esa distancia. |
| **Por minutos** | Cada ese tiempo. De serie, cada 5 minutos. |

Con dos valores distintos, cada destello elige uno al azar dentro del rango;
con dos iguales, el intervalo es fijo.

**Avance por saltos**: la barra se queda quieta, acumula el avance y lo suelta
de golpe. Cada salto va en tres tiempos:

1. **Preaviso**: la cabeza blanca se enciende y respira con la barra todavía
   quieta. Dura 2 s de serie y se ajusta de 0 a 5 s.
2. **Salto**: la punta corre hasta su sitio. Cuanto más ha acumulado, más
   rápido corre: 5 minutos se sueltan en 0,6 s y 30 minutos en 1,5 s.
3. **Apagado**: ya en su sitio, la luz se apaga poco a poco.

En la **recta final**, los últimos 10 minutos (configurable), se acaban los
saltos y la barra avanza de forma continua hasta la salida. El tooltip y los
avisos usan siempre el tiempo real.

---

## Temas

- **Tema de la aplicación**: Sistema, Claro, Oscuro, Medianoche, Sakura,
  Bosque, Terminal, Café o Alto contraste. Afecta a la ventana de
  configuración, al tooltip y a los avisos. Cambia al momento y, en *Sistema*,
  sigue a Windows en unos segundos.
- **Crear mi tema**: desde un color, desde el color de acento de Windows o con
  **Sorpréndeme**. Los textos se ajustan solos para que se lean bien.
- **Colores del tema en la barra**: la barra hace juego con el tema.
- **Fondo de la barra**, por separado:

| Opción | Qué hace |
|---|---|
| **Igual que la app** | Sigue al tema de arriba. |
| **Como la barra de tareas** | Sigue a la de Windows, que puede ir distinta de las aplicaciones. |
| **Claro** | Fondo claro. |
| **Oscuro** | Fondo oscuro y colores **atenuados** para que no deslumbren (0–40 %, regulable). |
| **Sin tema, colores tal cual** | Ni fondo claro ni atenuación. |

---

## Mis gastos

![La página Mis gastos, con datos inventados](docs/img/mis-gastos.png)

Opcional. Escribe tu **sueldo** (neto al mes o por hora) y tus **gastos**, y cada
hora con la barra encendida irá pagando uno. El horario es el de **General**.

- Cada gasto se ve **en tiempo de trabajo**.
- El orden se **sortea cada mes**.
- Una burbuja avisa al empezar y al terminar de pagar cada uno, y el tooltip de la
  barra dice cuál toca: *«Ahora pagando: Gimnasio (63 %)»*.
- **Los días que no abras BarraJ** se completan con tu horario, sin mirar las horas de
  otra fecha: un festivo se cobra igual. Cuentan como
  ganados, pero no pagan. Si por unas vacaciones ya no da tiempo a pagarlo todo,
  esas horas cubren lo que falte.

**Metas**: compras que se pagan una vez.

| | Qué hace |
|---|---|
| **Con fecha** | Aparta una cuota cada mes, que entra en el sorteo. |
| **Sin fecha** | Se lleva una parte de lo que sobre (25 % de serie) y estima cuándo llegarás. |

Un ⚠️ avisa si los gastos superan lo que ganas o si una meta no cabe. El mes puede
empezar el día que quieras, por ejemplo, el que cobras.

Son cuentas orientativas: BarraJ no se conecta a tu banco ni a internet.

---

## Al terminar la jornada

Al completar tus horas llega la **celebración**, que eliges en **Configurar →
Celebración**:

| Estilo | Qué verás |
|---|---|
| **Lluvia de emojis** | Una lluvia de emojis. |
| **Lluvia con tus emojis** | La misma lluvia, con los tuyos. |
| **Lluvia con una imagen** | Tu imagen cayendo en varios tamaños. |
| **Tarjeta con un texto** | Una tarjeta con tu frase y el resumen del día. |
| **Minimalista** | Una burbuja discreta, donde salgan tus avisos. |
| **Ninguna** | Nada. |

Puedes seguir trabajando mientras: no bloquea nada. Después, según lo que
hayas elegido, la barra **se cierra sola** o **sigue contando horas extra**
en su propio color. Con el [inicio con Windows](#inicio-con-windows) activado,
o si queda algún recordatorio para hoy, al cerrarse espera en la bandeja.

---

## Preguntas frecuentes

**Si cierro el programa por error, ¿pierdo el día?**
No. Vuelve a abrirlo: recupera el progreso automáticamente, sin preguntar.

**Si lo abro dos veces, ¿salen dos barras?**
No. La segunda se cierra sola y, si BarraJ estaba esperando al día siguiente,
abre **Configurar**.

**Me marcó descanso mientras veía un vídeo.**
Solo pasa si no está a pantalla completa. *Deshacer descanso automático* en la bandeja. Si te pasa a menudo, sube los
minutos o desactiva la opción.

**¿La barra tapa los menús del clic derecho?**
No. Mientras haya un menú abierto, se queda debajo, y al cerrarlo vuelve
arriba en menos de medio segundo.

**Es sábado y BarraJ no empieza.**
Ese día no tiene horas en tu horario. Si trabajas, haz clic derecho en su icono de la bandeja
y pulsa **Empezar ahora**.

**No me ha salido un recordatorio.**
Mira si el icono de la bandeja lleva la marca de silencio. Si es así, te espera en el panel.

**He reiniciado el equipo y el recordatorio que tenía abierto no ha vuelto.**
Lo ya avisado no se repite. Si tiene más antelaciones, saldrán las que falten.

**La barra desaparece con algunos programas.**
Con los que van a pantalla completa de verdad (vídeos, juegos con F11). Vuelve
sola al salir de ese modo.

**La barra se ve más gruesa desde la 3.2.**
En pantallas con escalado (125 %, 150 %…) la altura se adapta ahora al monitor,
para que se vea igual en todos. Bájala en **Configurar → Barra**.

**La burbuja no apunta bien a la barra o al cursor.**
Crea un fichero vacío llamado `diagnostico.on` en `%APPDATA%\BarraJ\`,
espera a que salga un aviso y envía el `diagnostico.log` que aparece al lado.
Para desactivarlo, borra `diagnostico.on`.

**¿Gasta mucho?**
No. En reposo se actualiza una vez por segundo; solo se anima durante un
destello, un salto o con el degradado en movimiento. Mientras hay una burbuja
en pantalla, la burbuja se redibuja a 60 fps para seguir al ratón.

**El progreso se borra al día siguiente, ¿es normal?**
Sí. Cada mañana empieza un día nuevo y te pide la hora de inicio, salvo que
hayas activado **Empezar sola**.

---

## Si algo falla

**Al hacer doble clic en `BarraJ.bat` no pasa nada.**
Lo más habitual es que falte alguna librería (ver
[Requisitos](#requisitos)) o que Windows no encuentre Python. En el segundo
caso, edita `BarraJ.bat` con el Bloc de notas y pon en la línea
`set "PYTHONW=..."` la ruta completa a tu `pythonw.exe`.

**No se abre la ventana de configuración.**
Necesita **Microsoft Edge WebView2**. Viene con Windows 11; si lo has quitado,
instálalo desde la web de Microsoft. Mientras tanto, la barra funciona con la
última configuración recordada.

**La barra se ha quedado colgada o no encuentras el icono.**
Haz doble clic en **`BarraJ-cerrar.bat`**. Te pide confirmación, cierra el
programa a la fuerza y borra el progreso del día. Tu configuración se
conserva.

**Quieres ver el error concreto.**
Con el código, abre una consola en la carpeta de BarraJ y ejecuta
`python -m barraj`. Si algo falla, el mensaje sale ahí.

---

## Tus datos

Todo se queda en tu equipo, en `%APPDATA%\BarraJ\`:

| Fichero | Qué guarda | Cuándo se borra |
|---|---|---|
| `preferencias.json` | Tu configuración recordada | Nunca, salvo que lo borres tú |
| `estado.json` | El progreso de hoy | Con *Terminar*, o al cerrarse sola al final del día; al día siguiente ya no se usa |
| `recordatorios.json` | Tus recordatorios | Los de una vez, al día siguiente |
| `recordatorios_estado.json` | Lo que ya se ha avisado o pospuesto | Nunca, salvo que lo borres tú |
| `silencio.json` | Hasta cuándo dura el silencio y lo que queda por ver | Nunca, salvo que lo borres tú |
| `gastos.json` | Tu sueldo, gastos y metas | Nunca, salvo que lo borres tú |
| `gastos_estado.json` | Las horas del mes, el sorteo y lo ahorrado para las metas | Nunca, salvo que lo borres tú |

Se escriben de forma segura: un apagado brusco no los deja a medias. Si editas
`preferencias.json` o `recordatorios.json` a mano, los cambios se aplican al momento.

- `….danado.json` es la copia de un fichero que no se entendía, antes de volver a
  escribirlo.
- `preferencias.4.0.json` es tu configuración de antes de la 4.1. Para volver a la 4.0,
  ponla en el lugar de `preferencias.json`.

Si vienes de la 2.x, la carpeta antigua, `%APPDATA%\barra_jornada\`, se queda
como respaldo. Puedes borrarla cuando quieras.

---

## Versiones

| Versión | Fecha | Lo principal |
|---------|-------|--------------|
| **4.2.0** | 2026-12-24 | Panel en la bandeja, silencio completo, recordatorio rápido · [notas](docs/notas-de-version/4.2.0.md) |
| 4.1.0 | 2026-12-22 | Horario por días, recordatorios, margen de fichaje, colores que combinan, logo · [notas](docs/notas-de-version/4.1.0.md) |
| 4.0.0 | 2026-12-07 | Ventana de configuración nueva, Mis gastos y metas · [notas](docs/notas-de-version/4.0.0.md) |
| 3.2.0 | 2026-12-07 | Monitor fijo, siguiendo al ratón o en cadena; las llamadas no son descanso · [notas](docs/notas-de-version/3.2.0.md) |
| 3.1.0 | 2026-12-07 | Colores al azar, favoritos, degradados de 5 colores, 8 temas y generador · [notas](docs/notas-de-version/3.1.0.md) |
| 3.0.0 | 2026-12-07 | `BarraJ.exe`, inicio con Windows, empezar sola, nombre único · [notas](docs/notas-de-version/3.0.0.md) |
| 2.1.1 | 2026-12-04 | La sacudida cierra al instante con un zigzag corto · [notas](docs/notas-de-version/2.1.1.md) |
| 2.1.0 | 2026-11-19 | Avisos junto al cursor, cierre con sacudida, saltos con preaviso, recta final · [notas](docs/notas-de-version/2.1.0.md) |
| 2.0.0 | 2026-11-18 | Avisos de hito, avance por saltos, estilos de color, temas, celebraciones · [notas](docs/notas-de-version/2.0.0.md) |
| 1.2.1 | 2026-11-05 | Arreglo del lanzador y requisitos en el README |
| 1.2.0 | 2026-10-29 | Avance equilibrado y brillo en la punta |
| 1.1.0 | 2026-07-20 | Tramos de color, el descanso no consume jornada, modo oculto |
| 1.0.0 | 2026-07-15 | Primera versión |

- [Registro de cambios completo](CHANGELOG.md)
- [Notas de versión](docs/notas-de-version/)
- [Notas técnicas de desarrollo](docs/NOTAS_TECNICAS.md)
