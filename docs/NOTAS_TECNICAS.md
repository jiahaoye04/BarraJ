# Notas técnicas de desarrollo

El porqué de las decisiones de diseño, los fallos encontrados por el camino y
lo que queda pendiente. Es el cuaderno de desarrollo, no documentación de
usuario: los cambios visibles están en [`CHANGELOG.md`](../CHANGELOG.md) y en
las [notas de versión](notas-de-version/).

Las entradas van de la más nueva a la más antigua.

---

## 4.2.0 · 2026-12-24 — «A mano»

### Silencio

- `silencio.py`, sin Tk, con su propio fichero, `silencio.json`: el día en que se puso y lo
  que ha quedado por ver. No va en `estado.json` porque también se silencia en espera, cuando
  no hay jornada que guardar, y porque *Terminar* borra ese fichero.
- El `silenciado` de la 4.1 se convierte al arrancar, con la fecha de su jornada.
- «Mañana» es a las 5:00 (`HORA_MINIMA_AUTO`), que es cuando BarraJ considera que empieza un
  día. Si la jornada en la que se puso sigue en marcha, dura lo que ella.
- **Una sola puerta**, `puerta.Puerta.ensenar`: todo lo flotante se crea dentro.
  `VentanaFlotante` lanza un error si se crea por fuera, y una prueba busca en el código que
  nadie lo haga. Lo siguiente que se añada tiene que decidir si es `a_proposito`.
- Quien quiere enseñar algo dice también qué hacer si no se le deja (`al_callar`). Así los
  recordatorios y los fallos al guardar van a los pendientes, y lo demás se olvida.
- Al acabar el silencio sale **una** burbuja, y espera a que haya alguien delante. Los
  pendientes siguen en el panel hasta *Visto*. Si hay alguno, BarraJ no se cierra sola al
  final de la jornada.
- **Un recordatorio callado no se da por avisado hasta que está en `silencio.json`.** Si otro
  programa tiene cogido el fichero, `recordatorios_estado.json` espera y el guardado se
  reintenta cada segundo. Lo encontró la revisión: se guardaba el uno sin el otro y, al
  reiniciar, el recordatorio no estaba en ningún sitio.
- Sin celebración, el final hace lo mismo que con ella. Tampoco espera a que acabe la
  pantalla completa: no hay nada que enseñar.
- El destello de los hitos sigue: es de la barra.

### Panel

- Un `Toplevel` con un `Canvas`, que se reutiliza. `contenido.py`, sin Tk, dice qué toca
  enseñar y `panel.py` lo dibuja entero cada vez que algo cambia. Con las piezas de Pillow
  guardadas sale más barato que ir retocando, y no hay estados a medias.
- Tiempos en Linux con xvfb, con la mediana y el peor caso: abrir, 5 y 7 ms; *Silenciar*,
  5 y 8 ms; *Colores al azar*, 19 y 36 ms; el − y el + seguidos, 38 y 47 ms. La primera vez
  tarda unos 30 ms, y por eso se prepara 1,5 s después de arrancar.
- **Quién cierra el panel**: con el clic fuera no basta `<FocusOut>`, que Tk pierde si la
  ventana no llegó a tener el foco. Se mira cada 40 ms si hay un botón apretado fuera o si ha
  pasado a primer plano otra ventana.
- El clic derecho que cierra el panel llega dos veces: al bajar se cierra por «clic fuera», y
  al soltar pystray pide abrirlo. `RECIEN_CERRADO_S` evita que se vuelva a abrir.
- Mientras está abierto, `winapi.menu_contextual_abierto()` dice que sí: la barra ya sabía no
  ponerse encima de un menú.
- **Terminar tiene que verse siempre.** En una pantalla baja (1366×768 al 150 %, por ejemplo)
  el panel no cabe entero. Se quita por orden: pendientes, la frase de debajo de *Silenciar*
  y, al preguntar, todo menos la pregunta. Si ni así cabe, se corta por arriba.
- Con Configurar abierto se esconde lo que también se cambia allí. Si no, al cancelar se
  desharía lo hecho en el panel.
- Todos los pares de texto y fondo del panel llegan a 4,5:1 en los temas incluidos y en 300
  temas propios al azar (`tests/test_panel.py`).

### Bandeja

- pystray 0.19.5 abre su menú desde `_on_notify`, que apunta en `_message_handlers` al crear
  el icono: sustituir el método no sirve, hay que cambiar la entrada de la tabla. Es interno,
  así que la versión va acotada y, si no se encuentra, se queda el menú de Windows.
- pystray 0.19.5 quiere dar a cada icono el número `id(self)`, pero lo pasa como `hID` y el
  campo se llama `uID`: ctypes no protesta y queda en 0. Sin saberlo,
  `Shell_NotifyIconGetRect` no lo encuentra y el panel sale junto al cursor.
- pystray crea dos ventanas de la misma clase, la del icono y la del menú. Solo atiende en la
  primera.
- `root.after` desde otro hilo **se queda parado si Tk lo está**. El hilo de pystray no lo
  llama: deja el recado en una cola y lo hace un mensajero. Así el icono sigue vivo aunque la
  barra se cuelgue.
- **Siempre se puede cerrar.** Si el panel falla, incluso al crearse, o Tk no contesta en 1,5 s, sale
  el menú de Windows, uno u otro y nunca los dos. Su *Terminar* cierra a la fuerza a los 5 s si
  nadie lo atiende.
- La marca de silencio se dibuja encima del icono, sin tocar los píxeles del logo.

### Pruebas

- `python -m unittest`: 296 pruebas. Nuevas: `test_silencio`, `test_icono` y `test_panel`.
- `tests/humo.py`, en Windows y con el ratón y el teclado de verdad: pulsa cada acción del
  panel, silencia con un recordatorio a la vista, empieza desde la espera, y cierra BarraJ con
  el panel roto y con Tk colgado. `panel.datos()` va a `diagnostico.log` para saber dónde
  está cada botón.
- En Linux, con `xvfb`: el panel en los 9 temas, al 100, 125 y 150 %, y en jornada, descanso,
  espera, horas extra y silencio; el teclado entero; y las tres celebraciones, con y sin
  silencio.
- Las esquinas redondeadas no salen en el equipo de Actions, que no tiene gráfica.
- En Actions el icono está en el desplegable y Windows da la posición de la flecha: el panel
  sale encima de ella.
- Sin probar: el clic en el icono real, también desde el desplegable de iconos ocultos; el
  foco al pulsar fuera en un escritorio de diario; varios monitores con escalas distintas, y
  el escritorio remoto.

---

## 4.1.0 · 2026-12-22 — «A su hora»

### Horario

- `horario.py` es el único sitio que sabe cuánto se trabaja un día: `minutos_de(cfg, dia)`
  y `duracion_propuesta(cfg, dia)`. `cfg["duracion_min"]` ya no existe: la duración es un
  valor de la jornada, en `estado.json` (versión 3).
- `config.PERMANENTES` son las claves que se recuerdan aunque *Recordar* esté apagado
  (horario, otras fechas, *Empezar sola*, margen y favoritos): no tienen sentido «solo
  para hoy». Al leer `estado.json` nunca se toman de ahí.
- `gastos.json` guarda una copia del horario, para la 4.0 y por si no se pudo escribir la
  migración. Manda el de `preferencias.json`.
- La 4.0 guardaba la curva **ya calculada**, sin decir si era la automática. Si coincide
  con la recomendada para su duración, se toma por automática, tanto en las preferencias
  como en la jornada en curso.
- Los festivos no cuentan para *Mis gastos*: se cobran igual.

### Colores al azar

- `Degradado` interpola en OKLCH girando el tono: entre dos colores opuestos pasa por
  todos los de en medio. `Mezcla` va en OKLab directa, con el peso de cada color y el
  ancho de cada cruce, que viajan en `reparto`. **Para pintar un estilo, siempre
  `color.degradado_de(estilo)`**, que elige una u otra.
- Unos colores guardados sin `reparto` son de la 4.0 y se siguen pintando con
  `Degradado`: al actualizar, la barra no cambia de color.
- El plan sorteaba el tono por sextantes. Con la zona marrón (30-118°) descartada, el de
  60 a 120 solo tenía una salida, y un mismo oliva salía en el 12-17 % de las jornadas.
  Ahora hay seis tramos (`TRAMOS_TONO`) que se la saltan. Amarillos y naranjas salen como
  segundo color o como acento.
- El descarte por croma relativo al máximo de sRGB no llegaba a descartar nada, porque ya
  se pide un croma mínimo de .12: se ha quitado.

### Recordatorios

- `recordatorios.py`, sin Tk. `Agenda.avanzar(ahora)` devuelve lo vencido desde la última
  vez que se miró: es lo mismo para un segundo que para un fin de semana suspendido.
- Una **cita** es un recordatorio en un día. Lo avisado se apunta por cita, así que un
  reloj que va hacia atrás no repite nada.
- Dos ficheros: lo que escribe el usuario y lo ya avisado. Así, editar uno a mano no pisa
  el otro.
- Las ventanas (`avisador.py`) tienen su propio bucle, que no depende de la jornada ni del
  diálogo. Con `WS_EX_NOACTIVATE` y sin perseguir a nada: son las burbujas las que se
  apartan.
- Recién puesta o movida, la ventana ignora los clics medio segundo: iban para otra cosa.

### Escritorio remoto

- Se mira el ejecutable de la ventana en primer plano (`winapi.CLIENTES_REMOTOS`), nunca
  su título. El modo presentación y la sesión bloqueada siguen contando.

### Icono

- Windows agrupa los botones por AppUserModelID, no por icono. Se pone en los dos
  procesos, antes de crear ninguna ventana.
- `icon=` de pywebview no vale en Windows: el icono se pone en la ventana nativa.

### Ficheros ocupados

Lo encontró la revisión, y podía borrar todos los ajustes sin tocar nada:

- «No existe», «está dañado» y «otro programa no lo suelta» se trataban igual: valores de
  fábrica. Con el horario de fábrica saltaba el aviso de cambio de horario, y al darlo se
  guardaban encima de los buenos.
- Ahora `leer_json` reintenta y apunta los que no se han dejado leer. `escribir_json` no
  pisa uno de esos sin copiarlo antes, y si no puede copiarlo no escribe.
- La barra mira cada segundo si ya los han soltado, y entonces los lee, migra y aplica.
  Hasta ese momento *Mis gastos* no hace cuentas.
- La migración copia antes las preferencias a `preferencias.4.0.json`.

### Otros fallos encontrados por el camino

- Una fila mal escrita a mano en `recordatorios.json` no cambiaba nada de lo que se
  entendía, y la recarga salía antes de hacer la copia. En el siguiente guardado se perdía.
- Lo que cambiaba en `recordatorios.json` con Configurar abierto se perdía al guardar.
  `fundir` lo junta: la ventana solo manda en lo que se ha tocado en ella.
- `date()` con un año enorme da `OverflowError`, que no es `ValueError`: *Guardar* no hacía
  nada ni decía por qué.

### Pruebas

- Workflow **Pruebas**: en cada PR, `unittest` en Windows y `tests/humo.py`, que abre
  BarraJ de verdad con datos temporales, mira la barra, la ventana, el icono y un
  recordatorio, y guarda capturas. **Ejecutable**, lanzado a mano, pasa lo mismo con el
  `.exe`.
- `BARRAJ_PRUEBA` y `BARRAJ_AHORA` (`desarrollo.py`) abren una instancia aparte, sin tocar
  el registro y a la hora que se quiera.
- `python -m unittest`: 230 pruebas. `tests/referencia/4.0.0/` son ficheros escritos por
  la 4.0, con datos inventados.
- En Linux: 400 carpetas escritas por la 4.0 y migradas, sin perder nada, y la barra con
  `xvfb` y un reloj propio.
- Sin probar: una sesión remota real, varios monitores, escalado distinto del 100 %, una
  suspensión real y cómo se ven los colores en una pantalla.

---

## 4.0.0 · 2026-12-07 — «Interfaz nueva»

### Dos procesos

- Tk y WebView2 quieren los dos el hilo principal: la ventana es **otro proceso**,
  el mismo ejecutable con `--ventana`. Se mira antes que la instancia única.
- El canal (`canal.py`) es `multiprocessing.connection` sobre una tubería con
  nombre, con una clave de 32 bytes que viaja en el entorno del hijo. Los mensajes
  son JSON con `send_bytes`, nunca `send`: no se deserializa `pickle`.
- Si el canal se corta, la barra lo cuenta como *Cancelar*, y la ventana se cierra.
  Ninguna de las dos puede quedarse esperando a la otra.
- `pedir_configuracion` sigue siendo síncrona para quien la llama
  (`wait_variable`), así que el resto de la barra no ha cambiado.
- Si la ventana no puede abrirse, sale un mensaje y, si no había jornada, empieza
  con las preferencias guardadas: mejor sin ajustes que sin barra.

### La página

- Todo va en **un solo HTML** con `html=`. Sin eso, pywebview levanta un servidor
  local, y los importes pasarían por un puerto del equipo. La
  `Content-Security-Policy` no deja pedir nada fuera.
- Los datos van en un `<script type="application/json">` con `<` escapado, y los
  textos se ponen como nodos, nunca como HTML.
- La página solo guarda lo elegido. Validar, calcular y los colores son de Python
  (`formulario.py`), que se prueba sin abrir ventanas.
- Los tokens del tema son variables CSS, así que cambiar de tema es cambiar
  variables.
- La ventana se crea oculta y se enseña cuando la página está pintada: sin destello
  en blanco. `requestAnimationFrame` no corre en una ventana oculta, hay que usar
  `setTimeout`.
- `<input type="month">` sale en el idioma de Windows. El mes es un desplegable
  propio.
- Sin WebView2, pywebview abre Internet Explorer sin avisar, aunque se le pida
  `edgechromium`. Se comprueba `webview.renderer` al arrancar.

### Mis gastos

- `gastos.py`, sin interfaz. El dinero, en **céntimos enteros**; el tiempo, en
  segundos. Los importes se leen con `Decimal`: con `float`, «8,995» redondeaba
  mal.
- Lo pagado **no se guarda**: sale siempre de las horas, la tarifa y el orden del
  sorteo. Corregir la hora de inicio o deshacer un descanso recalcula todo sin
  casos especiales.
- La jornada en curso se guarda entera en `actual` y sustituye a la anterior. Al
  cerrar el día se une con lo que ya hubiera: dos jornadas el mismo día suman y no
  se solapan.
- Al añadir un gasto a mitad de mes, se sortea **detrás** de lo que se está
  pagando: lo ya pagado no se mueve.
- Las cuotas de las metas, juntas, nunca pasan de lo que sobra. Una meta no puede
  dejar un gasto sin pagar.
- Las horas extra cuentan como horas en directo.
- Los meses con Mis gastos apagado no cuentan. Lo ahorrado para las metas se queda.
- Si los gastos superan el ingreso no hay burbuja de aviso, pero las de cada pago
  siguen saliendo.
- Abrirla en espera y guardar **no** empieza la jornada.

### Fallos encontrados por el camino

- Un intento de conexión sin la clave acababa con el hilo que espera a la ventana.
  Ahora se ignora y se sigue esperando.
- `* { box-sizing }` no alcanza a `::before` ni a `::after`.

### Pruebas

- `python -m unittest`: 136 pruebas. Nuevas: `test_gastos`, `test_formulario` y
  `test_canal`. La de textos mira también `pagina.js`.
- Aplicación real: las siete páginas, vista previa, cancelar, guardar, errores,
  abrirla dos veces, cerrarla a la fuerza, que no pueda abrirse, sin WebView2
  (simulado), y un día de Mis gastos con datos inventados.
- `BarraJ.exe` compilado: primer arranque, en espera y cierre de la ventana al
  caer la barra.
- Sin probar: un equipo de verdad sin WebView2, un cambio de mes con la aplicación
  en uso (solo en las pruebas automáticas) y un día completo.

---

## 3.2.0 · 2026-12-07 — «Monitores»

### Una barra, varias franjas

- La lógica (segmentos, punta, saltos, marcas) trabaja sobre **la barra
  entera**, `self.ancho` píxeles. Para repartir a partes iguales con anchos
  distintos, todos los monitores cuentan como el más ancho:
  `n × max(anchos)`.
- `Franja` es la ventana de un monitor. Pinta la barra entera a la escala de su
  pantalla y recorta su trozo. Pintar de más sale barato, porque es una fila de
  1 px, y así la estela pasa de un monitor a otro sin casos especiales.
- Con un solo monitor la escala es 1 y el resultado es el de siempre.
- Al cambiar el ancho total, `_reescalar` mueve la punta y el salto en curso a
  la misma fracción de la jornada.
- `altura_visible` pasa a medirse a 96 ppp. Cada franja la convierte a sus
  píxeles con `floor(x + 0.5)`.

### Monitores

- `EnumDisplayMonitors` + `GetDpiForMonitor`, una vez por segundo: tarda menos
  de 0,1 ms, y evita depender de `WM_DISPLAYCHANGE`, que Tk no expone.
- La lista puede salir vacía al suspender: se conserva la anterior.
- Se identifican por nombre de dispositivo y resolución. No se busca otro
  parecido: si falta, se usa el principal, y la configuración no se toca, para
  que vuelva al reconectarlo.
- Una cadena vacía significa «todos, de izquierda a derecha», e incluye los que
  se conecten después.

### Micrófono y cámara

- `ConsentStore`: `LastUsedTimeStop = 0` mientras una aplicación lo usa. Si la
  aplicación muere de golpe, el 0 se queda: se ignoran los usos que empezaron
  antes de encender el equipo.
- Al acabar la llamada, la inactividad se cuenta **desde ese momento**. Si no,
  una llamada de 40 min sin tocar el ratón se convertiría en descanso al colgar.
- Con la sesión bloqueada sí se marca descanso: `pantalla_completa` excluye el
  estado 1.

### Fallos encontrados por el camino

- `deiconify()` antes de `geometry()` en una ventana que nunca se ha mostrado la
  deja en la esquina superior izquierda. La geometría va primero.

### Pruebas

- `python -m unittest`: 78 pruebas. Nuevas en `tests/test_monitores.py`.
- Aplicación real con tres monitores, al 175 % y al 100 %, uno encima de otro y
  otro al lado: posición y tamaño de cada franja según Windows, fundido, cadena,
  burbuja sobre la punta, tooltip y vista previa. El cursor, la desconexión y la
  llamada se simularon.
- Sin probar: desenchufar un monitor de verdad y una llamada real.

---

## 3.1.0 · 2026-12-07 — «Color»

### OKLCH y degradados

- Conversión propia en `color.py`, sin dependencias. Si un color no existe en
  sRGB se baja el croma por bisección: conserva tono y luminosidad.
- **Curva cúbica monótona** (Fritsch-Carlson) sobre L, C y H, con el tono
  desenrollado por el camino más corto. Una Catmull-Rom se pasaba de largo y
  sacaba tonos que nadie había pedido; una interpolación lineal hacía esquinas.
- Un gris no tiene tono: toma el del vecino más cercano. Sin eso, azul → blanco
  pasaba por morado.
- Se calculan 512 colores y se estiran al ancho de la barra. Calcular 3.840
  píxeles en Python se notaba al cambiar un color.

### Azar

- Se genera, se comprueba y, si no sirve, se repite: colores distintos entre sí
  (ΔE ≥ 0,06), legibles sobre la barra (contraste ≥ 1,8) y descanso separado
  del trabajo (ΔE ≥ 0,08). La separación se mide **a lo largo de los dos
  degradados**, no solo en sus paradas.
- La luminosidad depende del fondo de la barra: alta sobre fondo oscuro, media
  sobre claro.
- Los colores de hoy van en `estado.json` (`azar`), aparte de los configurados.
  Así «Recordar» no los guarda y al volver a «Los de arriba» siguen ahí.
- Con el estilo *Plano*, el azar usa *Degradado*.

### Temas

- Un tema es una base, un acento y un tinte; de ahí salen los 17 tokens. Los
  JSON pueden fijar a mano los que quieran (Terminal, Alto contraste).
- `generador.PAREJAS` dice qué texto va sobre qué fondo. Las pruebas recorren
  esa tabla con los temas incluidos y con 1.000 generados.
- «Mi tema» es uno solo: crear otro lo sustituye.

### Emojis en las burbujas

- Tk los pinta en blanco y negro, así que un texto con emojis se dibuja entero
  con Pillow. Los demás siguen en Tk, con su suavizado de siempre.
- Pillow sin Raqm no une las secuencias ZWJ (👨‍💻).

### Pruebas

- `python -m unittest`: 65 pruebas. La comparación con la 2.1.1 ya no incluye
  los degradados, que cambian a propósito; el estilo plano sigue igual.
- Aplicación real: conversión de colores de la 3.0, dado, favoritos, origen
  cambiado en caliente, vista previa, cancelar y burbuja con emoji.

---

## 3.0.0 · 2026-12-07 — «Cimientos»

Por fuera, casi lo mismo que la 2.1.1. Por dentro, la base para la 3.1, la 3.2
y la interfaz nueva de la 4.0 (ver la [hoja de ruta](HOJA_DE_RUTA.md)).

### Reparto en módulos

- Un fichero de ~3.800 líneas pasa a ser el paquete `barraj/`. Los módulos de
  lógica (`tiempo`, `config`, `estado`, `color`, `animacion`, `zigzag`,
  `pintor`…) no importan `tkinter`, `ctypes`, `winreg` ni `pystray`, y una
  prueba lo vigila.
- **Red de seguridad antes de mover nada**: se ejecutó la 2.1.1 con una batería
  de casos y se guardaron los resultados en `tests/referencia/2.1.1.json`
  (tramos, marcas, textos, configuración normalizada e imágenes de la barra).
  Las pruebas comparan el paquete con esa referencia.
- `BarraJ.pyw` existe porque el registro, `BarraJ.bat` y PyInstaller necesitan
  un fichero que abrir. `python -m barraj` hace lo mismo.

### Migración desde la 2.x

- **Copiar en vez de mover.** Se copia a `BarraJ.migrando`, se compara byte a
  byte y se renombra. La carpeta nueva aparece completa o no aparece, y la
  antigua queda como respaldo. Si falla, esa sesión usa la antigua y se
  reintenta en el siguiente arranque.
- **Una 2.x abierta** seguiría escribiendo en la carpeta antigua. La 3.0 la
  detecta por su mutex y la cierra antes de copiar. No se pierde nada: la 2.x
  guarda el estado con cada cambio.
- Por eso las instrucciones ya no dicen «pulsa Terminar primero»: *Terminar*
  borra el progreso del día.

### Recarga en caliente

- Se mira la fecha y el tamaño de `preferencias.json` una vez por segundo.
- Solo se aplican **las claves que han cambiado** respecto a lo último leído.
  Aplicar el fichero entero borraría lo ajustado «solo para hoy».
- Un fichero a medio escribir o dañado se ignora hasta que se pueda leer.

### Inicio con Windows

- Valor `BarraJ` en `HKCU\…\CurrentVersion\Run`, con `--con-windows` para
  distinguirlo de una apertura a mano.
- El Administrador de tareas no borra ese valor al desactivarlo: lo anota en
  `Explorer\StartupApproved\Run` (primer byte impar). Sin mirarlo, la casilla
  saldría marcada sin estarlo.
- Si el destino registrado ya no existe, se corrige al abrir BarraJ a mano.
- La hora sale de `WTSQuerySessionInformationW` (inicio de sesión), no del
  arranque del sistema: con el inicio rápido, apagar y encender no la cambia.

### Día nuevo sin cerrar la aplicación

Quien suspende el equipo no reinicia sesión, así que el inicio con Windows no
se ejecuta por la mañana. Y había un fallo de antes: con la jornada a medias,
la barra seguía al día siguiente con la noche contada como trabajo.

- **Estado de espera**: solo el icono, sin barra ni jornada. Se entra al acabar
  con «cerrar» (si está activo el inicio con Windows), al arrancar con Windows
  y al caducar una jornada.
- **Una jornada caduca** si ha cambiado la fecha **y** han pasado 3 h sin
  actividad. Solo con la fecha, se cortaría a medianoche a quien trabaja de
  noche. Se comprueba antes que nada en el bucle, para que la noche no llegue
  a contarse ni a celebrarse.
- **Un día empieza** con la sesión desbloqueada, actividad en los últimos 3 s y
  a partir de las 5:00. Windows Update puede reiniciar e iniciar sesión de
  madrugada, sin nadie delante.
- La hora de inicio de sesión solo vale si es de los últimos 15 minutos. Si no,
  se usa la actual.
- La marca `cerrada` en `estado.json` evita que, al reiniciar el mismo día,
  empiece otra jornada.
- Sin barra a la vista, abrir BarraJ otra vez no hacía nada. Ahora la segunda
  instancia avisa a la primera con un evento con nombre, y esta abre
  Configurar.

### Ejecutable

- PyInstaller 6.22.3 con Python 3.14, en modo carpeta. El modo de un solo
  fichero arranca más lento y da más falsos positivos en los antivirus.
- Es una dependencia **solo para compilar** (`empaquetado/requirements.txt`).
- La acción se puede lanzar a mano para probar el `.zip` antes de publicar. Al
  publicar, comprueba que la etiqueta coincide con `VERSION`.

### Fallos encontrados por el camino

- `cerrar_jornada.bat` filtraba por línea de comandos y encontraba también su
  propio PowerShell. Ahora filtra además por nombre de proceso.
- El ancho de las explicaciones de Configurar estaba en píxeles fijos, sin
  multiplicar por el escalado.
- Los `.bat` necesitan finales de línea CRLF: lo fija `.gitattributes`.

### Pruebas

- `python -m unittest`: 44 pruebas. Las del registro usan claves de usar y
  tirar, nunca el inicio real.
- En la aplicación real: paso de una 2.1.1 abierta a la 3.0 con datos de
  prueba, recarga en caliente, saltos, modos ocultos, descanso automático y
  horas extra.
- Día nuevo: aplicación real con reloj, inactividad y bloqueo **simulados**.
- `BarraJ.exe`: abierto con un entorno sin Python en el `PATH`, en una ruta con
  espacios y eñe.
- **Sin probar**: un Windows sin Python instalado, una suspensión de verdad de
  un día para otro, un inicio de sesión real con la casilla activada y la
  acción de GitHub.

---

## 2.1.1 · 2026-12-04 — «Al instante»

Tras dos semanas de uso: la sacudida o cerraba tarde o no cerraba. Y en la
práctica, cuando acaba de salir un aviso nadie hace un zigzag corto y rápido
sin querer; si lo haces, es que lo quieres quitar. Así que el gesto pasa a
ser mucho más permisivo y la respuesta, inmediata.

### Por qué fallaba

- El cursor se leía dentro del bucle de la burbuja, con `after(16)`. En
  Windows, el temporizador de Tk va a saltos de ~15,6 ms y a veces se
  retrasa, así que en la práctica eran 30-60 lecturas por segundo. En un
  zigzag de 80 ms por tramo, eso son 2-5 muestras: los extremos se perdían,
  el recorrido medido salía más corto que el real y el tramo no llegaba a
  los 40 px.
- Hacían falta 3 cambios de sentido (4 tramos) y un tramo flojo vaciaba la
  serie. Con zigzags cortos, casi siempre había uno flojo.
- Al detectarlo, la burbuja hacía un fundido de 100 ms.

### Cómo queda

- **`LectorZigzag`**: hilo que lee `GetCursorPos` cada 4 ms (~250 Hz) mientras
  la burbuja está abierta. Desde 3.11, `time.sleep` en Windows usa un
  temporizador de alta resolución, así que no hace falta `timeBeginPeriod`.
  Al detectar la sacudida solo marca un `Event`; la burbuja lo consulta en
  su fotograma (Tk no admite llamadas desde otro hilo). El hilo se para en
  `cerrar()` y en `_terminar()`.
- **Criterio nuevo de tramo**: un tramo es válido si, en los últimos 250 ms
  antes de darse la vuelta, hay un trozo de ≥ 15 px recorrido a ≥ 200 px/s,
  con movimiento vertical ≤ horizontal. Solo cuenta esa parte rápida, así que
  da igual que antes el ratón estuviera quieto o yendo despacio. Antes se
  medía el tramo entero, y empezar desde parado lo invalidaba.
- **2 cambios de sentido** (→ ← →) en 0,6 s. El segundo se cuenta en cuanto
  el tercer tramo retrocede 4 px, así que la detección llega a los ~170 ms de
  empezar el gesto, sin esperar a que termine.
- **Escalado**: los píxeles son lógicos y se multiplican por
  `GetDpiForWindow(burbuja) / 96`. Con DPI por monitor, sin esto el gesto
  sería más difícil en pantallas con escalado.
- **Cierre**: con la sacudida, la burbuja se destruye directamente, sin
  fundido.

### Pruebas

Trazos sintéticos muestreados a 250 Hz:

| Caso | Resultado |
|---|---|
| Zigzag 25 px, 80 ms por tramo | Cierra (172 ms) |
| Zigzag mínimo 16 px, 60 ms por tramo | Cierra (136 ms) |
| Zigzag grande 80 px, 120 ms por tramo | Cierra |
| Tras estar quieto, o tras un arrastre lento | Cierra |
| Al 125 % | Cierra |
| Temblor de ±1,5 px encima del gesto | Cierra |
| Muestreo a 60 Hz (hilo lento) | Cierra |
| Solo ida y vuelta (→ ←) | No cierra |
| Zigzag lento (400 ms o 250 ms por tramo) | No cierra |
| Micro-temblor de 6 px | No cierra |
| Vaivén vertical o diagonal | No cierra |
| Movimiento normal de trabajo | No cierra |

El hilo lector se probó con un cursor simulado: detecta el gesto y se para
limpio. Queda por validar en Windows real con uso diario. Si hace falta
afinar, todo está en las constantes `ZIGZAG_*` al principio del fichero.

---

## 2.1.0 · 2026-11-19 — «Que no se te escape»

Después de un día de uso real, los avisos y los saltos de la 2.0 funcionaban,
pero no se notaban. Casi toda la versión va de eso.

### Burbuja junto al cursor

- La burbuja ya no puede pulsarse (`WS_EX_TRANSPARENT` de nuevo). Si estuviera
  junto al cursor y capturara clics, se comería los del trabajo. Por eso el
  cierre pasa a ser un gesto.
- **Ventana con holgura**: el lienzo mide `cuerpo + 2 × (110, cola + 10)` px.
  El cuerpo se dibuja siempre centrado y la colita puede inclinarse dentro de
  ese margen. La ventana se mueve con `geometry("+x+y")` solo si cambió.
- **Cuerpo con zona muerta + inercia**: si el objetivo se aleja más de 40 px
  del centro, el cuerpo recorre el 18 % de la distancia que le falta en cada
  fotograma (60 fps). En vertical, el 60 %. Un zigzag rápido apenas lo mueve,
  porque el objetivo vuelve antes de que el cuerpo arranque.
- **Colita en tiempo real**: la punta va al objetivo exacto (recortada al
  lienzo); la base se desliza por el borde del cuerpo, entre las esquinas.
  Orden de dibujo: cuerpo, cola, «tapa» de 2 px del color de fondo que borra
  el borde en la unión, y texto.
- **Encima o debajo**: en modo cursor, la punta queda 6 px por encima del
  puntero. Si no cabe, va 24 px por debajo, para no tapar la flecha. Los
  límites son el área de trabajo del monitor del cursor (`MonitorFromPoint` +
  `GetMonitorInfoW`).
- **Pop**: escala 0,8 → 1,05 (al 60 %) → 1,0 en 160 ms, con senos. Se
  reescala el polígono y el tamaño de la fuente.
- **Duración**: `4 + 0,3 · palabras`, entre 5 y 10 s; `aviso_segundos > 0`
  la fija.

### Gesto de zigzag

- `DetectorZigzag` recibe la posición **real** del cursor en cada fotograma, no
  la de la burbuja, así que la inercia no le afecta.
- Un cambio de sentido cuenta cuando el cursor retrocede ≥ 8 px desde el
  extremo del tramo (histéresis: el temblor no parte un tramo en dos).
- El tramo cerrado es válido si recorrió ≥ 40 px y su movimiento vertical
  acumulado no pasa del 60 % del horizontal. Un tramo no válido vacía la
  serie.
- Tres cambios válidos en menos de 1 s cierran la burbuja. Todos los umbrales
  son constantes `ZIGZAG_*` al principio del fichero, porque dependen de la
  sensibilidad del ratón.
- Probado con trazos sintéticos: zigzag rápido (sí), trazo largo de ida y
  vuelta (no), temblor de 20 px (no), zigzag lento (no) y diagonal (no).

### Saltos: preaviso, recta final y aparecer con cada salto

- El salto se programa con `inicio = ahora + preaviso`. `_avanzar_salto` no
  mueve nada hasta entonces. La meseta del pulso se alarga a
  `preaviso + salto − ataque + 0,15` y, durante el preaviso, la intensidad se
  multiplica por `respiracion()`, un coseno entre 0,65 y 1 con periodo de
  0,9 s. Mientras hay salto en curso, la estela es 1,6 veces más larga.
- Un destello que llega durante un salto en curso se ignora.
- **Recta final**: `_saltos_activos()` exige no estar en los últimos
  `recta_final_min`. Al entrar, si hay avance retenido, se lanza un último
  destello (`final=True`). Con `_recta_final_iniciada` se sabe que, cuando
  termine, hay que pasar a seguir al tiempo real. `_soltar_acumulado` mira
  `_saltos_configurados()` (sin la recta final) para que ese último salto
  pueda hacerse.
- **Aparecer con cada salto**: todos los destellos pasan por
  `_iniciar_destello()`. Con la barra oculta, llama a `asomar()` por
  `2 s + preaviso + salto + caída`, marca `_destello_pendiente` y dispara el
  destello 2 s después. Al acabar el forzado, el revelado esconde la barra sin
  la espera de 5 s (`_venia_forzada`). El aviso de «saltos largos» está en el
  diálogo y en las notas.

### Burbuja desplazada y DPI

- **Síntoma**: en un monitor 2K al 125 %, la burbuja de la barra apuntaba a
  la izquierda de la punta, incluso con la barra quieta. No llegó a medirse si
  el desfase era fijo o crecía a lo largo de la barra.
- **Sospecha principal**: el escalado. Un proceso sin declarar DPI recibe
  coordenadas virtualizadas y Windows estira sus ventanas como mapas de bits;
  cualquier mezcla entre coordenadas físicas y lógicas descuadra posiciones.
- **Arreglo, por tres lados**:
  1. `activar_dpi_por_monitor()` antes de crear ventanas: primero
     `SetProcessDpiAwarenessContext(-4)` (por monitor v2); si no,
     `SetProcessDpiAwareness(2)`; y, como último recurso, `SetProcessDPIAware`.
     Todo pasa a ser píxeles físicos. Tk escala las fuentes en puntos por su
     cuenta; las medidas en píxeles (alto de barra, márgenes) no se escalan.
  2. `punta_en_pantalla()` mide la barra con `GetWindowRect`, no con la
     geometría que se le pidió, y escala la posición de la punta por
     `ancho_real / ancho`.
  3. En el modo barra, la burbuja vuelve a consultar la punta en cada
     fotograma, así que sigue a la barra en directo, también durante un salto.
- **Fallo encontrado por el camino**: la punta se calculaba con `round()`, que
  en Python redondea al par (`round(376,5) = 376`, `round(383,5) = 384`). El
  mismo píxel podía caer a un lado u otro según la posición. Ahora se usa
  `floor()` sobre el centro del último píxel pintado.
- **Registro de diagnóstico**: si existe `diagnostico.on` en la carpeta de
  datos, cada burbuja añade una línea JSON a `diagnostico.log` con:
  - modo DPI y DPI de la barra;
  - barra pedida, rectángulo real y geometría según Tk;
  - `px_borde` y `px_real`;
  - punta calculada, cursor y punta de la colita;
  - rectángulo de la burbuja.

  Si el desfase sigue, ahí se verá en qué paso aparece.

### Pruebas

Arnés de Linux ampliado con `GetCursorPos`, `MonitorFromPoint`,
`GetMonitorInfoW`, `GetWindowRect` y `GetDpiForWindow` simulados. Pruebas
nuevas:
- detector de zigzag con trazos sintéticos;
- burbuja junto al cursor: zona muerta, persecución, vertical, colocación
  debajo y cierre con una sacudida real en el bucle de Tk;
- burbuja en la barra siguiendo a un rectángulo real desplazado 7 px;
- preaviso: barra quieta y respirando, luego salto, luego apagado;
- recta final;
- aparecer con cada salto;
- registro de diagnóstico.

Las pruebas de la 2.0 siguen pasando, salvo la del clic en la burbuja, que se
ha retirado porque esa función ya no existe.

---

## 2.0.0 · 2026-11-18 — «Con brillo propio»

Reescritura de casi todo lo visual y del diálogo. Sigue siendo un único
fichero (`barra_jornada.py`, ~3.000 líneas) con las mismas dependencias:
`pystray` y `pillow`. El tema del sistema se lee con `winreg` (biblioteca
estándar).

### Motor de pintado: de rectángulos a una imagen

- La v1.2 recorría la barra columna a columna y creaba un rectángulo por
  grupo de color en cada refresco. Con brillo animado y degradados eso
  significaba cientos de items de `Canvas` creados y borrados por fotograma en
  una ventana click-through: el cuello de botella que estaba apuntado.
- Ahora la barra es **una sola imagen**. `PintorBarra.pintar()` compone una
  fila RGB de 1 px de alto con Pillow, la escala en vertical con `NEAREST` y
  la sustituye en un único `create_image`. Nada se crea ni se borra por
  fotograma.
- Las **fronteras de tramo se calculan analíticamente**: la curva es monótona,
  así que la frontera de un tramo que empieza en el instante *t* cae en
  `x = curvar(lineal(t)) · ancho`. Mismo resultado que el recorrido por
  columnas de la v1.2, sin el bucle de píxeles.
- **Tiras cacheadas** por `(tipo, c1, c2, ancho)`. El degradado en movimiento
  usa una tira cíclica de `2 × ancho` y un recorte desplazado por el tiempo,
  así que animarlo no regenera ningún degradado.
- Los degradados **se mezclan en luz lineal** (gamma 2.2) para evitar la banda
  apagada del centro que sale al interpolar en sRGB.
- **Refresco variable** con un único bucle que se reprograma a sí mismo:
  1 s en reposo, 50 ms con degradado en movimiento y 33 ms durante un destello
  o un salto. `_despertar_render()` cancela el `after` pendiente y fuerza un
  fotograma inmediato.
  - **Fallo encontrado:** llamar a `_bucle_render()` directamente en el
    arranque, además de despertarlo desde `_fijar_altura`, dejaba **dos
    cadenas** de `after` en paralelo. Ahora solo se arranca vía
    `_despertar_render()`.
- La barra **sigue sin `WS_EX_LAYERED`** (ver 1.1.0). El halo del brillo se
  dibuja dentro de la propia barra, sobre la parte aún vacía, no en una
  ventana más alta.

### Brillo y avance por saltos

- Envolvente del pulso: ataque senoidal de 0,25 s, meseta de 0,35 s y caída
  en coseno de 1,6 s (`envolvente_brillo`). Estela de 56 px con caída
  `(1 − d/ancho)^2,4` y halo de 6 px por delante.
- Un pulso que llega mientras otro se apaga arranca desde la intensidad
  actual (`pulso_base`), así no hay parpadeo.
- Disparadores: *continuo* (cada píxel), *píxeles* (umbral = punta +
  `randint(min, max)`) o *minutos* (`uniform(min, max)`). Mínimo y máximo
  iguales equivalen a un intervalo fijo.
- **Avance por saltos.** Se separan `px_real` (lo que marca el tiempo) y
  `px_visible` (lo que se pinta). Mientras no hay destello, `px_visible` se
  queda quieto y los segmentos se recortan en él (`recortar_segmentos`). Un
  destello arranca un deslizamiento con *ease-out* cúbico hasta `px_real`.
  - Duración: `0,6 s · √(acumulado / 300 s)`, entre 0,25 s y 3 s. Con la raíz
    cuadrada, un salto de 30 min dura 2,4 veces lo de uno de 5 min y recorre
    6 veces más distancia, es decir, corre 2,4 veces más rápido. El requisito
    era que 0,6 s estuviera bien para un ciclo de 5 min, pero que un ciclo de
    30 min no se soltara en el mismo tiempo, sino con más velocidad.
  - Mientras la punta corre, la meseta del pulso se alarga para que la cabeza
    blanca siga encendida hasta llegar.
  - Cualquier destello (de ciclo, de hito o de asomar) suelta lo acumulado y
    reinicia el ciclo. Al completar la jornada se fuerza un destello antes de
    celebrar, para que la barra llegue al final.
  - `px_visible` nunca puede quedar por delante de `px_real` (pasaría al
    cambiar la hora de inicio): se recorta en cada recálculo.

### Avisos de hito y burbujas

- Hitos `{tipo, valor, mensaje}` con tipos `porcentaje`, `trabajado` y
  `restante`. El porcentaje se mide sobre **trabajo real**, no sobre la
  fracción curvada: con la curva Media, la barra a la mitad corresponde a
  ~67 % del trabajo.
- Identidad del hito: `tipo|valor`. Editar solo el mensaje no hace que vuelva
  a saltar. Los disparados se guardan en el estado del día.
- `_sincronizar_hitos()` marca como vistos, en silencio, los que ya se
  cumplen al arrancar o al aceptar la configuración. Sin eso, abrir la barra a
  media jornada (o añadir un hito del 25 % a las cuatro de la tarde) soltaba
  una ráfaga de avisos.
- `restante` exige `objetivo > valor`: con una jornada de 20 min, un hito de
  «quedan 30 min» saltaría nada más empezar.
- Variables con `str.replace`, no `str.format`: así unas llaves sueltas en un
  mensaje no lanzan `KeyError`.
- **Burbuja**: `Toplevel` sin bordes con color clave y `-alpha` para el
  fundido. Se dibuja con polígonos de `Canvas` (rectángulo redondeado con
  `smooth=True` y cola triangular). No se usa Pillow porque el texto
  antialiasado sobre el color clave deja un halo oscuro; en el `Canvas`, el
  texto se suaviza contra el fondo de la propia burbuja.
- **Clic para cerrar**: la burbuja **no** lleva `WS_EX_TRANSPARENT`, pero sí
  `WS_EX_NOACTIVATE`, así que recibe el clic sin robar el foco. Las zonas del
  color clave siguen dejando pasar el clic por cómo Windows hace el *hit
  testing* de las ventanas con color clave.
- Cola en `GestorBurbujas`: una burbuja a la vez, sondeo cada 300 ms. Antes de
  mostrarla pide a la barra que se asome (`asomar()`), por si está oculta.
- **No molestar**: `SHQueryUserNotificationState`. Estados 1 (bloqueado o
  salvapantallas), 2 (pantalla completa), 3 (Direct3D a pantalla completa) y 4
  (presentación) aplazan avisos y celebración. El *Asistente de
  concentración* no se expone de forma fiable por esa API; no se promete.

### Descanso automático

- `GetLastInputInfo` contra `GetTickCount`, con máscara de 32 bits para
  sobrevivir al desbordamiento a los 49,7 días.
- Pasado el umbral, se inserta un tramo de descanso **retroactivo** en
  `ahora − inactivo`, nunca antes del último tramo existente.
- `descanso_auto = {desde, hasta}` permite deshacerlo quitando exactamente esos
  dos tramos. Si se deshace mientras el usuario sigue sin tocar nada,
  `_ignorar_inactividad` impide que se vuelva a marcar en el siguiente
  segundo.
- Cambiar de modo a mano durante un descanso automático lo cierra con esa
  hora como `hasta`.

### Temas

- `AppsUseLightTheme` para el tema de la app; `SystemUsesLightTheme` para la
  opción *Sistema* de la barra. Son ajustes distintos en Windows, y la barra
  se apoya sobre la barra de tareas, que sigue al segundo.
- Atenuación en oscuro: desatura hacia la luminancia (60 % de la intensidad)
  y luego multiplica el brillo. El azul puro sobre fondo oscuro deslumbra más
  por la saturación que por la luminosidad.
- **Diálogo con cambio en vivo**, mismo enfoque que ExtractJ pero sin `ttk`:
  cada widget se registra con un papel (`lbl`, `tenue`, `entry`, `opcion`,
  `boton`, `spin`, `desplegable`…) y `_aplicar_tema()` los recolorea desde la
  paleta activa. Los widgets destruidos (filas de hitos borradas) se purgan
  del registro en cada repintado.
- Barra de título: `DwmSetWindowAttribute` (atributo 20, o 19 en Windows 10
  antiguo) seguido de `SetWindowPos(... SWP_FRAMECHANGED)`. Sin el
  `FRAMECHANGED`, el cambio no se ve hasta que la ventana pierde el foco.
- El tema del sistema se sondea cada 3 s; Windows no avisa a Tk del cambio.

### Ventanas y z-order

- **El menú de la bandeja quedaba tapado.** Los menús contextuales también son
  topmost, y el bucle de 500 ms volvía a subir la barra por encima del menú
  recién abierto. Ahora `_forzar_topmost` y `_bucle_topmost` comprueban antes
  si hay una ventana visible de clase `#32768` (la de todos los menús
  contextuales clásicos, enumerada con `FindWindowExW`). Si la hay, no tocan
  el z-order. También se salta `attributes("-topmost", True)`, porque Tk
  también llama a `SetWindowPos` con `HWND_TOPMOST` y vuelve a subirla.
- El menú moderno del Explorador de Windows 11 es una ventana XAML de otra
  clase: queda pendiente.
- **Instancia única** con `CreateMutexW("Local\BarraJornada_instancia_unica")`.
  Se pone `set_last_error(0)` antes de llamarlo, porque si el mutex es nuevo
  Windows no limpia el último error.

### Celebraciones

- Base `_VentanaFlotante` (sin bordes, topmost, color clave, fundidos) y
  clases intercambiables: `CelebracionEmojis`, `CelebracionImagen`,
  `CelebracionTexto`. La minimalista reutiliza la burbuja.
- **Emojis compuestos**: la v1.x hacía `random.choice` sobre la cadena, es
  decir, sobre *code points*. `🛋️` son dos (U+1F6CB + U+FE0F), así que a veces
  salía el selector de variación suelto como partícula vacía.
  `separar_emojis()` agrupa por selectores, tonos de piel, ZWJ, teclas y
  pares de indicadores regionales.
- **Imagen PNG**: el canal alfa se binariza en 128 antes de pegarla sobre el
  color clave. El color clave no admite semitransparencia, y los bordes
  suavizados dejaban un halo oscuro.
- **Texto**: tarjeta con fondo propio detrás del texto por el mismo motivo
  (ClearType suaviza contra el fondo). La imagen se carga **antes** de crear
  la ventana: si falla, no queda una ventana vacía y se cae a emojis.

### Persistencia

- `estado.json` formato 2: `inicio`, `tramos`, una **copia de la
  configuración del día**, `completada`, hitos disparados, descansos avisados,
  silencio y descanso automático.
- `normalizar_config()` valida clave a clave contra la base y migra la v1.x
  (`color_trabajo` / `color_descanso` → `estilo_*` plano). Se usa tanto para
  las preferencias como para el estado.
- Escritura atómica: `fichero.tmp` + `os.replace`.
- `completada` se guarda: en modo horas extra, reabrir no vuelve a celebrar; en
  modo cerrar, una celebración aplazada por *no molestar* se muestra al
  reabrir.

### Pruebas

Probado en Linux con Xvfb, con un arnés que sustituye `ctypes.windll` y
`pystray` por imitaciones: migración de estado 1.x, hitos (incluido que no
salten los ya pasados), inactividad con deshacer, asomar, temas, las seis
celebraciones, horas extra, persistencia, avance por saltos (retención, punto
intermedio del deslizamiento y llegada exacta), clic en burbujas y tarjeta, y
repintado del diálogo claro → oscuro → claro. Lo que depende del
compositor de Windows (fundidos con color clave, barra de título, menús
contextuales reales) se valida a mano.

---

## 1.2.1 · 2026-11-05 — Arreglos de instalación

- `jornada.bat` tenía un marcador de ruta sin rellenar y sin alternativa, así
  que no arrancaba. Ahora sigue el mismo esquema que el lanzador de ExtractJ:
  prueba la ruta configurada y, si no existe, usa `pythonw` del PATH.
- `README.md`: añadida sección de requisitos (`pystray` y `pillow`). Con
  `pythonw` un import fallido no muestra nada, así que era fácil quedarse sin
  saber por qué no abría.
- `README.md`: la sección *Si algo falla* explica el caso de que no arranque y
  corrige las instrucciones para ver el error.
- Añadido `.gitignore` para `__pycache__/`.

---

---

## 1.2.0 · 2026-10-29 — Ritmo de avance y brillo de punta

### Progreso real vs. curvado

- Dos modos nuevos, persistidos: `progreso = "real"` (lineal, como hasta
  ahora) y `"curva"` (primeras horas lentas en barra, últimas rápidas, para
  compensar la percepción del paso del tiempo).
- La curva es `fraccion_trabajo ** exp`, aplicada **solo sobre la fracción de
  trabajo** (no sobre el reloj: el descanso ya deforma el denominador aparte).
  Intensidades: Lineal 1.0 / Suave 1.35 / Media 1.7 / Fuerte 2.3, elegidas con
  un `tk.Scale` de 4 topes.
- `curva = None` en preferencias significa "usar la recomendada por horas"
  (`curva_recomendada`: ≤6h Suave, 6-9h Media, >9h Fuerte). Se resuelve a una
  etiqueta concreta en el arranque vía `_resolver_curva()`.

### Repintado columna a columna

- **Cambio de fondo del dibujado.** Con curva, un rectángulo por tramo deja de
  valer: la deformación no es lineal *dentro* de un tramo, así que un tramo
  largo se curvaría por dentro y las fronteras caerían mal. `_redibujar()` pasa
  a recorrer columnas de píxel: cada x → fracción curvada → fracción lineal
  (inversa `fc ** (1/exp)`) → instante real → modo activo → color. Se agrupan
  columnas contiguas del mismo color en un solo rectángulo. Validado que las
  fronteras trabajo/descanso quedan en orden también curvadas.
- En modo lineal (`exp == 1.0`) la inversa es la identidad; mismo resultado que
  antes, solo que calculado por columnas. Coste despreciable a 1 refresco/s.

### Brillo de la punta

- Versión adoptada: degradado **dentro** de la barra, no halo saliente. Se
  descartó el halo porque exigía una ventana más alta con color clave, lo que
  reintroduce el `WS_EX_LAYERED`/`-transparentcolor` que ya dio repintado con
  Eclipse. El degradado no toca el z-order.
- Bucle propio (`_bucle_brillo`, 60 ms): compara el borde pintado con el del
  frame anterior; si avanzó, enciende a 1.0; si no, decae por
  `BRILLO_DECAIMIENTO` (~1 s hasta apagarse). Los últimos `BRILLO_ANCHO` px se
  mezclan hacia blanco con `mezclar_hacia_blanco`, más intenso en la punta.
- Opcional, persistido (`brillo`). Se omite si la barra está oculta.

### Config

- El diálogo crece con: radios Real/Equilibrado, deslizador de intensidad (gris
  cuando Real), y casilla de brillo. Deslizador construido con `fila`
  incremental para no renumerar filas a mano.
- **Bug corregido en caliente:** `grid(sticky="center")` no es válido en Tk
  (`sticky` solo acepta n/e/s/w); las marcas intermedias del deslizador
  reventaban el arranque con `pythonw` (terminal que parpadea y se cierra).
  Centrado = `sticky=""`.
- Observado: el equipo del trabajo corre **Python 3.14**.

---

## 1.1.0 · 2026-07-20 — Revisión completa

### Modelo de tiempo

- El estado pasa de un único `modo` a una **lista de tramos** `[(desde, modo)]`.
  La barra se pinta con un rectángulo por tramo, así cada franja conserva el
  color del modo en que se estaba. Ya no se recolorea el conjunto.
- **El descanso deja de consumir jornada.** Denominador dinámico:
  `total_efectivo = duracion + descanso_acumulado(ahora)`.
  Se recalcula en cada refresco (1 s), no cada N minutos: el reajuste es
  continuo. Efecto colateral esperado: durante un descanso el conjunto de la
  barra retrocede levemente porque crece el denominador.
- `_trabajo_efectivo_restante()` decide la finalización, no la fracción pintada.
  Durante un descanso numerador y denominador crecen a la par, así que la
  fracción tiende a 1 sin alcanzarlo; usar la fracción como condición de fin
  habría sido un bug.
- Tooltip ampliado: trabajado / objetivo, descanso acumulado y **hora de salida
  estimada**, que se desplaza sola conforme se descansa.

### Configuración

- Colores de trabajo y descanso configurables (`tkinter.colorchooser`), en el
  arranque y en caliente desde la bandeja. Se repintan tramos e icono al vuelo
  vía `_refrescar_aspecto()`.
- Separación **preferencias / estado**:
  - `preferencias.json` — duración, colores y visibilidad por defecto. Permanente.
  - `estado.json` — progreso del día. Se borra al terminar.

  Esto arregla un fallo de la versión anterior: los colores vivían solo en el
  estado diario y se reseteaban cada mañana. La casilla "Recordar" del diálogo
  es lo que escribe en preferencias; sin marcarla, el cambio es solo para hoy.
- Valor de fábrica de la jornada: 8:30, sobrescribible por el usuario.
- `parsear_hhmm()` acepta `9`, `9:30`, `9.30`, `9,15`. Un número suelto son
  horas en punto. Validado contra entradas vacías, no numéricas y `1:2:3`.

### Visibilidad

- Dos modos, persistidos: `siempre` y `auto`.
- En `auto`: oculta por defecto; revelado tras 0,5 s de permanencia del cursor
  en el borde; animación de subida modificando la geometría (altura 0→4 px con
  la `y` compensada); permanece 5 s tras salir el cursor y se retira.
- La detección usa `GetCursorPos` contra `ZONA_DETECCION`, no eventos de la
  ventana: la barra está oculta y no puede recibir eventos.
- Animación por geometría, **no** por alfa, para no reintroducir
  `WS_EX_LAYERED` (ver más abajo).

### Final de jornada

- Al completarse: overlay a pantalla completa con emojis animados, 10 s, y
  autocierre del programa.
- Transparencia por `-transparentcolor` con color clave `#010203`.
  Click-through, así que no bloquea el trabajo mientras dura.
- Los emojis se rasterizan con Pillow desde `seguiemj.ttf` con
  `embedded_color=True`. Tk los pintaría en monocromo. Cacheados por
  `(emoji, tamaño)`. Fallback a `create_text` si falla la carga de la fuente.
- El icono de bandeja **no** se detiene al iniciar la celebración: durante esos
  10 s el proceso sigue vivo y hay que poder cerrarlo.

### Problemas de ventana resueltos por el camino

- **La barra de tareas la tapaba.** No tiene arreglo: la taskbar de Windows 11
  vive en una z-order band superior; solo se salta con `uiAccess` (app firmada,
  nivel instalador). No compensa. Solución adoptada: anclar al borde inferior
  del **área de trabajo** (`SPI_GETWORKAREA`) en vez del borde físico. Queda
  `PEGADA_AL_BORDE_FISICO` como flag por si algún día pongo la taskbar en
  ocultación automática.
- **HWND incorrecto.** `GetParent` sobre una ventana `overrideredirect` no
  devuelve fiablemente la ventana real. Cambiado a `GetAncestor(..., GA_ROOT)`.
- **Eclipse maximizado se sobrepintaba.** Los estilos extendidos eran correctos
  (`0x80800A8` verificado), así que no era z-order sino repintado de ventana
  layered. Se quitó `WS_EX_LAYERED` de la barra, que además entraba en conflicto
  con el `-transparentcolor` del overlay de celebración. Bucle de topmost bajado
  a 500 ms y con `ShowWindow(SW_SHOWNOACTIVATE)` para autorrecuperarse.

### Utilidades

- `jornada.bat` — lanzador con `pythonw.exe` (ruta absoluta; el alias del
  Microsoft Store tapaba el Python real en el PATH).
- `cerrar_jornada.bat` — terminación forzada. Filtra por `CommandLine` con
  `Get-CimInstance Win32_Process`, no mata todos los `pythonw`. Además borra
  `estado.json` (no `preferencias.json`), replicando el *Terminar* de la
  bandeja: matar el proceso a secas dejaba el estado a medias y al reabrir
  recuperaba una jornada que ya no quería. Confirmación `choice` previa, que
  la acción es destructiva.
- `README.md` — instrucciones para usuario no técnico.

---

## 1.0.0 · 2026-07-15 — Versión inicial

Primera versión funcional. Alcance mínimo:

- Ventana `tkinter` sin bordes, ancho completo, 4 px, en el borde inferior.
- Click-through vía `WS_EX_TRANSPARENT`; `topmost` reafirmado en bucle.
- Configuración al arrancar: hora de inicio y duración de la jornada.
- Colores fijos en constantes, sin posibilidad de cambiarlos desde la interfaz.
- Barra de un solo color, rectángulo único redimensionado cada segundo.
- Icono en bandeja (`pystray`) con switch trabajo/descanso y salir.
- Tooltip con tiempo restante al pasar el cursor.
- Persistencia del progreso del día en `%APPDATA%\barra_jornada\estado.json`.

**Limitación de diseño:** el descanso solo cambiaba el color del conjunto de la
barra y **consumía jornada**. El denominador era fijo (`duracion`), así que
descansar no retrasaba la hora de salida. Modelo incorrecto para mi horario real.

---

## Pendiente / ideas

Las ideas de funciones nuevas están en la [hoja de ruta](HOJA_DE_RUTA.md). Aquí queda lo
que no tiene versión:

- **Un recordatorio abierto que no vuelve al reiniciar.** Lo avisado no se repite, aunque
  nadie haya pulsado *Vale*. Bastaría con guardar que la ventana seguía abierta. Por
  decidir.
- **«Mientras no estabas: …» se pierde si BarraJ se cierra antes de enseñarlo**, por ejemplo con
  algo a pantalla completa. Pasa desde la 4.1 y no tiene que ver con el silencio. Los
  pendientes de `silencio.json` valdrían para las dos cosas.
- «20m Llamar» avisa a los 10 y a los 19 minutos, con las antelaciones de fábrica. Quizá se
  espere un aviso a los 20. Por decidir.
- Probar con una sesión de Escritorio remoto real, también con la sesión en un monitor y
  el foco en otro.
- Un recordatorio diario con una antelación de un día: a su hora, el aviso del día
  siguiente sustituye al de hoy.
- Un reloj del equipo adelantado por error borra los recordatorios de una vez y las otras
  fechas que da por pasados.
- Si se pierde `recordatorios_estado.json`, los de una vez que vencieron con BarraJ
  cerrada se borran sin decirlo.
- En un día sin horas, Configurar desde la bandeja solo ofrece empezar la jornada. Para
  cambiar el horario sin empezarla hay que entrar por *Recordatorios* o *Mis gastos*.
- Lo que se cambie a mano en `preferencias.json` con Configurar abierto se pierde al
  guardar.

- Probar lo que la 3.0 dejó sin probar (ver arriba).
- Confirmar con `diagnostico.log` que la burbuja cuadra con escalados del
  125 % y del 150 %, y con monitores de escalado distinto a la vez.
- El texto de las burbujas y del tooltip usa la escala del monitor principal en
  todas las pantallas.
- Salir sin borrar el progreso del día. Hoy *Terminar* siempre lo borra, y para
  actualizar a media jornada hay que usar el Administrador de tareas.

**Descartado**

- Menú contextual moderno de Windows 11 y color histórico por tramo: ver la hoja
  de ruta.
- Acceso directo en `shell:startup`: lo sustituye la casilla «Iniciar con
  Windows».
- `.exe` de un solo fichero: ver «Ejecutable» en la 3.0.0.
