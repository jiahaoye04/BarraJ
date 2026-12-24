# Registro de cambios

Todos los cambios relevantes de BarraJ, de la versión más nueva a la más
antigua.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
las versiones siguen [Versionado Semántico](https://semver.org/lang/es/):

- **Mayor** (`2.0.0`): cambios que alteran cómo funciona algo que ya existía.
- **Menor** (`1.2.0`): funciones nuevas; lo anterior sigue igual.
- **Parche** (`1.2.1`): correcciones.

Las notas completas de cada versión, con el detalle de cada novedad, están en
[`docs/notas-de-version/`](docs/notas-de-version/).
Las decisiones técnicas, en [`docs/NOTAS_TECNICAS.md`](docs/NOTAS_TECNICAS.md).

---

## [4.2.0] — 2026-12-24 · «A mano»

[Notas de la versión completas →](docs/notas-de-version/4.2.0.md)

### Añadido

- **Panel en la bandeja**, con el tema de la app: cuánto llevas, a qué hora sales y tres
  botones grandes, *Colores al azar*, *Silenciar* y *Configurar*.
- **Hoy trabajo** con − y +, de media en media hora.
- **Recordatorio rápido**: «13:00 Reunión» o «20m Llamar», y Enter.
- **Empezar ahora**, en el panel, cuando no hay jornada en marcha.
- **Mientras estabas en silencio**: los recordatorios y los fallos al guardar que no se han
  visto esperan en el panel hasta que pulsas *Visto*.
- Una marca en el icono de la bandeja mientras BarraJ está en silencio.

### Cambiado

- ⚠️ **Silenciar** calla todo menos la barra: también los **recordatorios**, la
  **celebración** y los avisos de lo que acabas de hacer. Lo que haya a la vista se cierra.
- ⚠️ El clic derecho en el icono abre el panel. El menú de Windows queda de reserva, por si
  el panel fallara.
- **Terminar** pregunta antes, en el propio panel.
- *Silenciar* también vale sin jornada en marcha, y dura hasta las 5:00 o hasta que acabe la
  jornada de esa noche.
- Los colores al azar enseñan la barra unos segundos si está escondida.

### Corregido

- Si la barra se queda colgada, *Terminar* la cierra igualmente a los 5 segundos.

### Eliminado

- *Probar celebración* de la bandeja: está en **Configurar → Celebración**.

---

## [4.1.0] — 2026-12-22 · «A su hora»

[Notas de la versión completas →](docs/notas-de-version/4.1.0.md)

### Añadido

- **Horario semanal** en General, con las horas de cada día, y **horas de otra
  fecha** para dejar puestos antes los festivos y los días cortos.
- **Hoy trabajo…**, en la bandeja: otra duración solo para hoy.
- **Margen de fichaje**: los minutos desde que fichas hasta que estás en el PC, que se
  restan de la hora de inicio.
- **Recordatorios**: avisos a una hora que no se van solos ni roban el foco, con varias
  antelaciones, repeticiones, *En 5 min* y una marca en la barra.
- **Escritorio remoto**: a pantalla completa cuenta como trabajo normal. Se puede
  apagar en Avisos.
- **Logo propio** en la ventana, el ejecutable y la bandeja en espera, y botón propio
  en la barra de tareas.
- Intensidad **Automática** en el avance equilibrado: depende de las horas de cada día.
- Copia de las preferencias anteriores en `preferencias.4.0.json` antes de
  convertirlas.

### Cambiado

- ⚠️ *Trabajo efectivo* pasa a ser el horario semanal. La duración de antes se pone de
  lunes a viernes, salvo que en Mis gastos hubiera otro horario: entonces manda ese.
- ⚠️ *Empezar sola* no arranca, ni se abre Configurar, en un día sin horas.
- ⚠️ Mis gastos usa el horario de General. Si tenía el de fábrica, lo que se gana por
  hora puede cambiar; BarraJ avisa una vez.
- ⚠️ Los **colores al azar** del trabajo salen de tres estilos nuevos (un tono, vecinos
  y acento), sin recorrer la rueda de color. Los favoritos se convierten solos y los
  colores de hoy no cambian.
- Al acabar la jornada sin *Iniciar con Windows*, BarraJ espera en la bandeja si queda
  algún recordatorio para hoy.

### Corregido

- Un fichero de datos ocupado por otro programa al arrancar ya no se toma por vacío: se
  espera a que lo suelte y no se pisa.
- Al pasar el ratón por la opción elegida de un grupo de botones, el texto se quedaba
  oscuro sobre oscuro.

---

## [4.0.0] — 2026-12-07 · «Interfaz nueva»

[Notas de la versión completas →](docs/notas-de-version/4.0.0.md)

### Añadido

- **Mis gastos**: lo que se gana con la barra encendida va pagando los gastos, en
  un orden que se sortea cada mes. Con burbujas, una línea en el tooltip y una
  entrada en la bandeja. Viene apagado.
- **Metas**, con fecha (una cuota cada mes) o sin ella (una parte de lo que
  sobra).
- Los días sin BarraJ se completan con el horario. En vacaciones, esas horas
  pagan lo que ya no da tiempo a pagar.

### Cambiado

- **Configurar** es una ventana nueva, en HTML y CSS, con siete páginas, los temas
  a la vista y un mapa de monitores.
- Al abrir BarraJ por segunda vez con Configurar abierto y la barra en espera, la
  ventana pasa al frente.
- Desde el código hacen falta **Python 3.11 o superior** y `pywebview`.

### Eliminado

- La ventana de configuración anterior, en tkinter.

---

## [3.2.0] — 2026-12-07 · «Monitores»

[Notas de la versión completas →](docs/notas-de-version/3.2.0.md)

### Añadido

- Pestaña **Monitores**, con tres modos: un monitor fijo, siguiendo al ratón o
  varios en cadena, con la jornada repartida a partes iguales.
- El descanso automático no se marca con el **micrófono o la cámara en uso** ni
  con una aplicación a **pantalla completa**. La inactividad cuenta desde que
  acaba.

### Cambiado

- La altura de la barra y la estela del brillo se escalan según cada monitor. En
  pantallas con escalado la barra se ve más gruesa.
- La celebración sale en el monitor donde está la punta de la barra.

### Corregido

- La barra se recoloca al cambiar la resolución, los monitores o la barra de
  tareas. Antes había que reiniciarla.

---

## [3.1.0] — 2026-12-07 · «Color»

[Notas de la versión completas →](docs/notas-de-version/3.1.0.md)

### Añadido

- **Colores al azar**: un degradado nuevo cada jornada, con armonía análoga,
  triádica o complementaria dividida. El descanso va siempre en verdes y
  turquesas, separado del color de trabajo.
- **Dado 🎲** en Configurar y en la bandeja: otros colores para hoy.
- **Favoritos**: guardan la receta del degradado, no los colores.
- **Degradados de 2 a 5 colores** en los estilos Degradado, Cambiante y En
  movimiento.
- **Seis temas nuevos**: Medianoche, Sakura, Bosque, Terminal, Café y Alto
  contraste.
- **Generador de temas**: desde un color, desde el acento de Windows o al azar.
- Cada tema sugiere **colores para la barra**.
- **Color de la burbuja**: del tema, del modo actual o personalizado.
- **Emojis a color** en las burbujas.

### Cambiado

- Los degradados se mezclan en OKLCH, con curvas suaves. Los extremos no
  cambian, pero el recorrido es más vivo.
- `preferencias.json` guarda una lista `colores` en cada estilo, en vez de `c1`
  y `c2`. Los colores de antes se convierten solos.

### Corregido

- El texto secundario de los temas Claro y Oscuro, y el del botón principal en
  el Oscuro, no llegaban al contraste AA.

---

## [3.0.0] — 2026-12-07 · «Cimientos»

[Notas de la versión completas →](docs/notas-de-version/3.0.0.md)

### Añadido

- **`BarraJ.exe`**: funciona sin instalar Python. Una acción de GitHub lo
  compila y lo adjunta a cada release como `BarraJ-X.Y.Z-windows.zip`.
- **Iniciar con Windows**, en Configurar → General. Sin permisos de
  administrador.
- **Empezar sola con la hora de encendido** (opcional): la jornada empieza sin
  preguntar y un aviso dice a qué hora.
- **Espera en la bandeja**: con el inicio con Windows activado, al acabar la
  jornada BarraJ se queda esperando al día siguiente. Abrirla otra vez mientras
  espera muestra Configurar.
- **Recarga en caliente**: los cambios hechos a mano en `preferencias.json` se
  aplican sin reiniciar, sin perder lo ajustado solo para hoy.
- Aviso cuando no se puede guardar en el disco.
- README y notas de versión en inglés.
- Pruebas automáticas (`python -m unittest`), que comparan los cálculos y el
  pintado con los de la 2.1.1.

### Cambiado

- La aplicación se llama **BarraJ** en todas partes. `jornada.bat` pasa a ser
  `BarraJ.bat`; `cerrar_jornada.bat`, `BarraJ-cerrar.bat`; y
  `barra_jornada.py`, `BarraJ.pyw` con el paquete `barraj/`.
- Los datos pasan de `%APPDATA%\barra_jornada\` a `%APPDATA%\BarraJ\`. Se
  **copian solos** en el primer arranque y la carpeta antigua queda como
  respaldo. Si hay una 2.x abierta, la 3.0 la cierra y sigue con la jornada.
- El código se reparte en módulos. Temas y paletas están en ficheros JSON, y
  los textos de la interfaz, en un solo sitio.

### Corregido

- Al suspender el equipo con la jornada a medias, **la noche contaba como
  trabajo**. Ahora, al volver otro día, empieza una jornada nueva.
- Un `preferencias.json` dañado se perdía al guardar encima. Ahora se conserva
  una copia en `preferencias.danado.json`.
- El gesto para quitar un aviso que se explicaba en Configurar era el de la
  2.1.0.
- En pantallas con escalado, las explicaciones de Configurar se partían en más
  líneas de la cuenta.

---

## [2.1.1] — 2026-12-04 · «Al instante»

[Notas de la versión completas →](docs/notas-de-version/2.1.1.md)

### Cambiado

- **Sacudida más corta**: basta con un zigzag → ← → corto (unos 15 px) y
  rápido. Antes hacían falta cuatro tramos largos (→ ← → ←, 40 px cada uno).

### Corregido

- La sacudida **a veces no cerraba el aviso** o lo cerraba con retraso. El
  cursor se leía al ritmo de la animación (~60 fps, a veces menos), y en un
  zigzag rápido se perdían los extremos. Ahora se lee a ~250 Hz en segundo
  plano.
- Al detectar la sacudida, el aviso **desaparece al instante**, sin fundido.
- Los umbrales de la sacudida se adaptan al escalado del monitor.

---

## [2.1.0] — 2026-11-19 · «Que no se te escape»

[Notas de la versión completas →](docs/notas-de-version/2.1.0.md)

### Añadido

- **Avisos junto al cursor** (de serie). El cuerpo de la burbuja persigue al
  puntero con inercia y una zona muerta, y la colita le apunta en tiempo real.
  Va encima del puntero o, si no cabe, debajo, siempre dentro del monitor
  donde esté el ratón. Opción para seguir mostrándolos en la punta de la barra.
- **Cierre con una sacudida** del ratón (→ ← → ←).
- **Entrada con «pop»**: la burbuja crece con un pequeño rebote al aparecer.
- **Duración automática** de los avisos: 4 s + 0,3 s por palabra, entre 5 y
  10 s. Opción de duración fija.
- **Preaviso en el avance por saltos**: la cabeza blanca se enciende y respira
  con la barra quieta antes de saltar. 2 s de serie, configurable de 0 a 5 s.
- **Recta final**: los últimos 10 minutos (configurable; 0 = nunca) la barra
  avanza de forma continua, tras un último salto que suelta lo acumulado.
- **Visibilidad *Oculta + aparecer con cada salto***: la barra aparece 2 s
  antes de cada salto y se esconde al terminar de apagarse.
- **Registro de diagnóstico** opcional (`diagnostico.on` →
  `diagnostico.log`) con las posiciones de barra, punta y burbuja.

### Cambiado

- ⚠️ Los avisos **ya no se cierran con un clic**: ningún clic se queda en
  ellos; todos pasan a la ventana de debajo.
- ⚠️ El programa se declara **compatible con DPI por monitor**. Con escalado,
  todo se ve más nítido y la barra de 4 px son 4 píxeles reales, así que con
  el 125 % se ve algo más fina.
- El destello de un salto mantiene una estela más larga durante el preaviso y
  el salto.

### Corregido

- La burbuja de la punta de la barra quedaba desplazada a la izquierda. Ahora
  se mide con el rectángulo real de la ventana de la barra y sigue a la punta
  en directo, también durante un salto.
- La punta podía calcularse un píxel a un lado u otro según su posición, por
  el redondeo al par de Python.

---

## [2.0.0] — 2026-11-18 · «Con brillo propio»

[Notas de la versión completas →](docs/notas-de-version/2.0.0.md)

### Añadido

- **Avisos de hito**: una burbuja sobre la punta de la barra al llegar a un %
  de la jornada, a un tiempo trabajado o a un tiempo restante.
  - Mensajes propios, con varias frases al azar (`|`) y variables
    (`{restante}`, `{trabajado}`, `{salida}`, `{porcentaje}`).
  - Seis hitos de serie, editables.
  - Se cierran con un clic, sin quitar el foco.
  - Cada hito salta una vez al día; los ya pasados no se repiten al reabrir.
  - Modo **no molestar** con aplicaciones a pantalla completa, presentaciones o
    la sesión bloqueada.
  - Aviso de descanso largo, opcional.
- **Avance por saltos**: la barra acumula el avance y lo suelta de golpe con
  cada destello, más rápido cuanto más ha acumulado.
- **Estilos de color** por modo: plano, degradado, cambiante y en movimiento,
  con ocho paletas.
- **Brillo por umbral**: cada X–Y píxeles o cada N–M minutos, con rango
  aleatorio opcional. Estela tipo cometa, halo y fundidos.
- **Tema claro y oscuro** para la app, con cambio en vivo y barra de título
  oscura.
- **Tema de la barra** independiente: igual que la app, sistema (sigue a la
  barra de tareas), claro, oscuro con atenuación regulable, o sin tema.
- **Visibilidad *Oculta + asomar***: se asoma sola cada N minutos.
- **Descanso automático** por inactividad, desactivado de serie, con
  *Deshacer* en la bandeja.
- **Celebraciones**: emojis, emojis propios, imagen PNG, texto, minimalista o
  ninguna, con duración configurable y botón *Probar*.
- **Horas extra**: opción de seguir contando al completar la jornada.
- Altura de la barra configurable (2–8 px) y marcas por hora trabajada.
- Menú de la bandeja: *Probar celebración*, *Silenciar avisos hoy* y
  *Deshacer descanso automático*.
- Número de versión visible en el diálogo de configuración.

### Cambiado

- ⚠️ El **brillo** ya no se enciende en cada píxel: por defecto destella cada
  5 minutos. El comportamiento anterior sigue disponible como *Continuo*.
- ⚠️ `preferencias.json` y `estado.json` pasan a **formato 2**. Se convierten
  solos al arrancar, pero una versión 1.x ya no los lee bien.
- El diálogo de configuración se organiza en **cinco pestañas** y aplica los
  cambios visuales en directo; *Cancelar* los deshace.
- La barra se pinta como una única imagen con refresco variable, en lugar de
  rectángulos por columna.
- Solo puede haber una barra abierta a la vez.
- El estado y las preferencias se guardan de forma atómica.

### Corregido

- La barra tapaba el menú contextual del icono de la bandeja.
- Los emojis compuestos (🛋️, 👨‍💻, banderas, tonos de piel) podían partirse en
  la celebración y aparecer como huecos vacíos.

---

## [1.2.1] — 2026-11-05

### Corregido

- `jornada.bat` no arrancaba: tenía un marcador de ruta sin rellenar. Ahora
  prueba la ruta configurada y, si no existe, usa `pythonw` del PATH.

### Añadido

- Sección de requisitos en el README (`pystray` y `pillow`) y ayuda para ver
  el error cuando no arranca.
- `.gitignore`.

---

## [1.2.0] — 2026-10-29

### Añadido

- **Avance equilibrado**: primeras horas lentas y últimas rápidas, con cuatro
  intensidades (Lineal, Suave, Media, Fuerte) y una recomendada según la
  duración de la jornada.
- **Brillo en la punta** al avanzar, opcional.

### Cambiado

- La barra se pinta columna a columna para que las fronteras entre trabajo y
  descanso caigan bien también con el avance curvado.

### Corregido

- El diálogo de configuración no abría con `pythonw` por un error en las
  marcas del deslizador.

---

## [1.1.0] — 2026-07-20

### Añadido

- **Tramos**: cada franja conserva el color del modo en que estabas.
- Colores de trabajo y descanso configurables, también en caliente desde la
  bandeja.
- Preferencias recordadas entre días (casilla *Recordar*), separadas del
  progreso del día.
- Visibilidad **siempre** u **oculta** con revelado al pasar el ratón.
- Tooltip con trabajado, descanso y hora de salida estimada.
- Celebración con emojis al completar la jornada.
- `cerrar_jornada.bat` para cerrar a la fuerza y empezar un día limpio.

### Cambiado

- ⚠️ **El descanso ya no consume jornada**: cada minuto de descanso retrasa la
  hora de salida.
- La barra se ancla al área de trabajo, encima de la barra de tareas.

### Corregido

- La barra se sobrepintaba con algunas aplicaciones maximizadas.

---

## [1.0.0] — 2026-07-15

Primera versión.

### Añadido

- Barra de 4 px a lo ancho de la pantalla que se llena durante la jornada.
- Hora de inicio y duración al arrancar.
- Icono en la bandeja con cambio trabajo/descanso.
- Tooltip con el tiempo restante.
- Progreso del día guardado entre reinicios.

[4.2.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v4.2.0
[4.1.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v4.1.0
[4.0.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v4.0.0
[3.2.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v3.2.0
[3.1.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v3.1.0
[3.0.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v3.0.0
[2.1.1]: https://github.com/jiahaoye04/BarraJ/releases/tag/v2.1.1
[2.1.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v2.1.0
[2.0.0]: https://github.com/jiahaoye04/BarraJ/releases/tag/v2.0.0
[1.2.1]: https://github.com/jiahaoye04/BarraJ/commit/509f516
[1.2.0]: https://github.com/jiahaoye04/BarraJ/commit/492de63
[1.1.0]: https://github.com/jiahaoye04/BarraJ/blob/main/docs/NOTAS_TECNICAS.md
[1.0.0]: https://github.com/jiahaoye04/BarraJ/blob/main/docs/NOTAS_TECNICAS.md
