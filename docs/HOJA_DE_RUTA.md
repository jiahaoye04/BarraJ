# Hoja de ruta · BarraJ 3.0 → 4.0

Las decisiones de diseño, ya cerradas, para las próximas versiones. Cada
versión se hace en su propia rama y su propio PR, en este orden, y no se
empieza la siguiente hasta que el autor haya probado la anterior.

| Versión | Nombre provisional | Contenido |
|---|---|---|
| 2.1.1 | «Al instante» | Zigzag corto y cierre inmediato (PR #3, ya hecho) |
| **3.0.0** | «Cimientos» | Nombre BarraJ, módulos, temas como datos, recarga en caliente, textos centralizados, `.exe`, inicio con Windows, README en inglés |
| **3.1.0** | «Color» | Degradados de varios colores, aleatorio con dado y favoritos, 8 temas y generador, color de la viñeta, emojis a color |
| **3.2.0** | «Monitores» | Tres modos de monitor; micrófono o cámara en uso evitan el descanso automático |
| **4.0.0** | «Interfaz nueva» | Configuración en HTML/CSS con pywebview, y **Mis gastos** |

Los nombres de versión son provisionales: propón uno al empezar cada una.

---

## Decisión de fondo: tecnología visual

- **La barra y las burbujas siguen en tkinter + Pillow.** Funcionan bien,
  están probadas y animan con fluidez.
- **La configuración y las pantallas nuevas (Mis gastos) pasarán a HTML/CSS
  con [pywebview](https://pywebview.flowrl.com/)**, que en Windows 11 usa
  WebView2, ya instalado en el sistema. Será la 4.0.
- Compatibilidad revisada en PyPI para Python 3.14: pywebview 6.2.1 →
  pythonnet 3.2.1 (wheel cp314) → clr-loader 0.3.1 → cffi 2.1.1 (wheel cp314
  win_amd64). **Hay que probarlo en Windows** antes de la 4.0. pythonnet pide
  Python ≥ 3.11.
- tkinter y pywebview quieren los dos el hilo principal, así que **la
  configuración se abrirá en un proceso aparte**. La barra lee la
  configuración en caliente y la vista previa va por un canal entre procesos.

La 3.0 deja todo preparado para ese cambio, para no tener que migrar dos
veces.

---

## 3.0.0 · «Cimientos»

Es una versión mayor porque cambian los nombres de ficheros y rutas. Por
fuera, la app hace lo mismo que la 2.1.1.

### Nombre unificado: BarraJ

| Qué | Ahora | Pasa a ser |
|---|---|---|
| Nombre visible (ventanas, bandeja, avisos, docs) | «Barra de jornada» | **BarraJ** |
| Código | `barra_jornada.py`, clase `BarraJornada` | paquete `barraj/`, clase `BarraJ` |
| Lanzadores | `jornada.bat`, `cerrar_jornada.bat` | `BarraJ.bat`, `BarraJ-cerrar.bat` |
| Ejecutable | — | `BarraJ.exe` |
| Datos | `%APPDATA%\barra_jornada\` | `%APPDATA%\BarraJ\` |
| Mutex de instancia única | `Local\BarraJornada_instancia_unica` | `Local\BarraJ_instancia_unica` |

- **Migración automática**: en el primer arranque, si existe la carpeta
  antigua y no la nueva, se copian `preferencias.json`, `estado.json` y el
  resto de ficheros. La carpeta antigua se queda intacta, como respaldo.
- `BarraJ-cerrar.bat` cierra también una instancia antigua que siga abierta.

### Separación en módulos

Hoy todo está en un fichero de ~3.800 líneas. La estructura propuesta, que se
puede ajustar:

```
barraj/
  __main__.py        arranque (python -m barraj)
  version.py         VERSION
  rutas.py           carpeta de datos y migración desde barra_jornada
  config.py          valores por defecto, normalización, migraciones, lectura y escritura
  estado.py          estado de la jornada (tramos, descansos, saltos)
  tiempo.py          cálculos de progreso, curvas, saltos y recta final (sin Tk)
  color.py           mezclas, contraste, OKLCH (sin Tk)
  temas.py           carga de temas desde datos
  textos.py          todos los textos de la interfaz
  winapi.py          todo lo de ctypes
  barra.py           ventana de la barra y su bucle
  burbujas.py        burbujas, zigzag y gestor de avisos
  celebraciones.py
  bandeja.py         icono y menú (pystray)
  dialogo.py         configuración en tkinter (hasta la 4.0)
temas/               temas en JSON
tests/               pruebas con unittest
BarraJ.bat  BarraJ-cerrar.bat
```

Regla: lo que no dependa de Tk ni de Windows (`tiempo`, `config`, `color`…)
no importa ni `tkinter` ni `ctypes`, para poder probarlo en cualquier sistema.

### Preparación para la interfaz nueva

- **Temas como datos**: `TEMAS_UI`, `FONDO_BARRA` y `PALETAS` pasan a ficheros
  JSON de tokens (`fondo`, `superficie`, `texto`, `texto_tenue`, `borde`,
  `acento`, `burbuja_fondo`, `burbuja_texto`, `burbuja_borde`, `barra_fondo`,
  `tooltip_fondo`, `tooltip_texto`…). Los usan tkinter ahora y CSS después.
- **Recarga en caliente**: la barra detecta cuando `preferencias.json` cambia
  (por fecha de modificación) y aplica los cambios sin reiniciarse.
- **Textos centralizados** en `textos.py`, con claves, para poder traducir la
  app más adelante. La app sigue en castellano en la 3.x.

### Ejecutable e inicio con Windows

- **PyInstaller en modo carpeta** (`--onedir`), no en un único fichero: el
  modo de un solo fichero arranca más lento y da falsos positivos en los
  antivirus. Resultado: `BarraJ\BarraJ.exe` con sus librerías al lado.
  Comprueba que la versión de PyInstaller sea compatible con la de Python que
  se use.
- **GitHub Action** (`.github/workflows/release.yml`) en `windows-latest`:
  al publicar una release, compila y adjunta `BarraJ-X.Y.Z-windows.zip`.
- Sigue funcionando desde el código con `BarraJ.bat`.
- **Casilla «Iniciar con Windows»** en Configurar: añade o quita
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\BarraJ`. No pide
  permisos de administrador. Apunta al `.exe` si se ejecuta compilado, o a
  `pythonw` + el paquete si se ejecuta desde el código.
- Al arrancar con Windows sale el diálogo de hora de inicio, como siempre.
  Opción: *«Empezar sola con la hora de encendido»*; la hora se corrige
  después desde la bandeja.
- **Equipo suspendido**: al acabar la jornada, BarraJ espera en la bandeja y
  empieza un día nuevo cuando se vuelve a usar el equipo.

### Documentación en dos idiomas

- `README.md` (castellano) y `README.en.md` (inglés), con un selector arriba
  del todo: `🇪🇸 Español · 🇬🇧 English`.
- Notas de versión en los dos idiomas desde la 3.0.0.
- El CHANGELOG y las notas técnicas, solo en castellano.

### Limpieza de pendientes

- En `docs/NOTAS_TECNICAS.md`, la lista «Pendiente / ideas» pasa a enlazar
  esta hoja de ruta. Lo que ya está aquí sale de la lista, y lo descartado se
  anota como descartado.

### Criterios de aceptación

- Una instalación de la 2.1.1 en uso pasa a la 3.0.0 **sin perder
  configuración ni el progreso del día**.
- `grep -ri "barra_jornada\|barra de jornada\|BarraJornada"` solo encuentra
  la migración (con `BarraJ-cerrar.bat` y su prueba) y la documentación que
  habla de la 2.x.
- `python -m unittest` en verde.
- El `.exe` arranca en un Windows sin Python instalado.

---

## 3.1.0 · «Color»

### Temas

- **Generador con esqueleto**: un tema se define con 2 o 3 colores semilla
  (base clara u oscura, acento y, opcionalmente, trabajo y descanso). El
  código genera todos los tokens en **OKLCH** y ajusta cada pareja de texto y
  fondo hasta un contraste **WCAG AA** (4,5:1 en texto normal). Así, cualquier
  color elegido da un tema legible.
- **Temas incluidos**: Claro, Oscuro, Medianoche, Sakura, Bosque, Terminal
  (negro y verde fósforo), Café y Alto contraste.
- **Generar un tema nuevo** de tres formas: desde un color que elija el
  usuario, desde el color de acento de Windows (registro
  `HKCU\Software\Microsoft\Windows\DWM\AccentColor`) y con «Sorpréndeme»
  (aleatorio y armónico).
- Cada tema trae una **paleta sugerida para la barra**. El usuario decide si
  la aplica o se queda con la suya.

### Viñeta (burbuja)

- **Color**: *Del tema* (de serie), *Del modo actual* (azul en trabajo, verde
  en descanso) o *Personalizado*. En el personalizado se elige el fondo, y el
  texto y el borde se calculan para que se lea.
- **Emojis a color** dentro de las burbujas. Tk los pinta en blanco y negro,
  así que se rasterizan con Pillow, como ya se hace en la celebración.

### Degradados de varios colores

- Cada estilo guarda una **lista de 2 a 5 colores** en vez de `c1`/`c2`. Hay
  que migrar los estilos y las paletas guardados.
- **Interpolación en OKLCH** por el camino de tono más corto, con curvas
  suaves (sin «esquinas» en cada parada). Así no salen tramos grises o sucios
  entre colores lejanos, como pasa al mezclar en RGB.
- Se aplica a los cuatro estilos:
  - *Degradado*: A → B → C a lo ancho.
  - *En movimiento*: cíclico A → B → … → A, sin corte.
  - *Cambiante*: el color sólido recorre la lista según el progreso.
  - *Plano*: sigue con un color.
- Al cambiar de color se **repinta toda la barra**. No hay color histórico por
  tramo.

### Degradado aleatorio

- **Sin parámetros para el usuario.** Se eligen al azar el número de colores
  (2 a 4) y el esquema de armonía:
  - **análogos**: tonos vecinos;
  - **triádico**: tres tonos repartidos por el círculo;
  - **complementario dividido**: un tono y los dos vecinos de su opuesto.
- Brillo parecido entre colores. Se descartan los colores casi iguales entre
  sí y los que se leerían mal sobre el fondo de la barra.
- **Uno nuevo cada jornada.**
- **Dado 🎲** en Configurar y en el menú de la bandeja: genera de nuevo
  trabajo y descanso y repinta toda la barra.
- **Descanso, siempre de la familia «primavera»** (verdes y turquesas). Si el
  de trabajo cae en esa zona, el de descanso se aclara y gira dentro de la
  familia hasta quedar a una distancia perceptual mínima (ΔE en OKLab)
  comprobada por código.
- **Favoritos**: «Guardar esta» guarda la **receta**, no los colores: esquema,
  zona de tono, número de colores, brillo y croma. Al reproducirla sale un
  degradado nuevo del mismo estilo.
- **Origen del degradado de cada jornada**: *aleatorio total* (de serie) o
  *uno de mis favoritos al azar*.

### Criterios de aceptación

- Pruebas de contraste: todas las parejas texto/fondo de todos los temas
  incluidos y de 1.000 temas generados al azar cumplen AA.
- Pruebas de aleatorio: 1.000 degradados generados, ninguno con colores casi
  iguales; el de descanso siempre queda lejos del de trabajo.
- Las configuraciones de la 3.0 se migran sin perder los colores elegidos.

---

## 3.2.0 · «Monitores»

### Tres modos

1. **Un monitor fijo**: se elige en Configurar.
2. **Siguiendo al ratón**: la barra pasa al monitor donde está el cursor si
   se queda ahí **unos 1 s**, para que no parpadee al cruzar de pantalla. El
   cambio se hace con un fundido.
3. **Varios monitores en cadena**: se eligen cuáles y en qué orden, y la
   jornada se reparte **a partes iguales**, aunque tengan anchos distintos.
   Con 2 monitores, el primero cubre del 0 al 50 % y el segundo del 50 al
   100 %. El brillo, los saltos y la burbuja en modo barra siguen a la punta
   en el monitor donde esté.

- La altura de la barra se escala según el DPI de cada monitor.
- Los monitores se identifican por el nombre de dispositivo y la resolución.
  Si se desconecta uno elegido, la barra vuelve al principal sin errores.

### Descanso automático más fiable

- No se marca descanso por inactividad si **el micrófono o la cámara están en
  uso**: en
  `HKCU\Software\Microsoft\Windows\CurrentVersion\CapabilityAccessManager\ConsentStore\{microphone,webcam}`,
  alguna aplicación (también en `NonPackaged`) tiene `LastUsedTimeStop = 0`.
  Así se detectan Teams, Zoom o Meet en el navegador, sea cual sea la app.
- Tampoco con una aplicación a pantalla completa, como hasta ahora.
- No se detecta el audio ni hay lista de aplicaciones: queda descartado.

### Descartado

- Menú contextual moderno de Windows 11 bajo la barra: no se ha visto en uso
  real. Se deja la detección del menú clásico (`#32768`) como está.

---

## 4.0.0 · «Interfaz nueva» y Mis gastos

> Hecha. Lo que se decidió al programarla está en las
> [notas técnicas](NOTAS_TECNICAS.md).

### Interfaz de configuración en HTML/CSS

- pywebview en un proceso aparte, con los tokens de tema de la 3.0 como
  variables CSS y animaciones suaves.
- Aspecto de aplicación moderna de Windows 11.
- Pasa a ser la configuración principal. El diálogo de tkinter se retira.

### Mis gastos

Pantalla nueva. **Los datos se guardan solo en `%APPDATA%\BarraJ\`**, nunca en
el repo.

**Datos que pone el usuario**

- **Sueldo**: €/hora directamente, o neto del periodo más un **horario
  semanal** (por ejemplo, de lunes a jueves 8:30 y el viernes 6:00). En ese
  caso, €/hora = neto ÷ horas del periodo según el horario.
- **Inicio del periodo**: el día del mes que se elija (de serie, el 1).
- **Gastos**: nombre, precio y periodicidad (semanal, mensual, trimestral o
  anual). Se pasan a su parte proporcional del periodo.
- **Metas**: compras de pago único. Ver más abajo.

**Dos bolsas de horas**

- **Horas en directo**: trabajo con la barra encendida, sin contar
  descansos. **Solo estas pagan gastos** y lanzan avisos.
- **Horas autocompletadas**: al abrir BarraJ, los días anteriores se rellenan
  **hasta las horas del horario**, también los que se quedaron a medias. Por
  ejemplo, si un viernes se trabajaron 4 h con la barra y se cerró, se suman
  las 2 h que faltan hasta las 6. Cuentan como ganado, pero **no pagan nada**.
  Los festivos funcionan igual: no están en el horario y se autocompletan.
- **Excepción de vacaciones**: si lo que queda por pagar supera las horas en
  directo que quedan en el periodo según el horario, la diferencia se paga con
  la bolsa de autocompletadas. Al volver sale un único aviso: *«Mientras
  estabas fuera se pagaron Spotify y el gimnasio 🏖️»*.

**Cómo funciona**

- Al empezar el periodo, los gastos **se barajan**, y lo ganado en directo
  los va pagando en ese orden. Así no se sabe cuál toca después.
- Cada gasto se expresa en **tiempo de trabajo**: «el gimnasio te cuesta
  3 h 20 min».
- Avisos en burbuja, con varias plantillas por tipo elegidas al azar:
  - al empezar un gasto: *«Las próximas 1 h 12 min son para Netflix 📺»*;
  - al terminarlo: *«Netflix, pagado. Este mes ya es tuyo ✔️»*;
  - al cubrirlos todos: *«Gastos del mes cubiertos. Desde aquí, todo lo que
    ganas es para ti 💰»*.
- Si un gasto equivale a menos de unos 5 min de trabajo, solo sale el aviso
  final.
- En el tooltip: *«Ahora pagando: Netflix (63 %)»*.
- **Si los gastos superan el ingreso**: aviso discreto ⚠️ en la pantalla de
  Mis gastos y una marca en el tooltip, sin burbujas.

**Metas**

- **Con fecha** («cascos, 120 €, para marzo»): cuota = importe pendiente ÷
  periodos que faltan. La cuota entra en el sorteo como un gasto más, con
  avisos de progreso (*«Ahora trabajas para los cascos (1/3)»*) y uno final
  (*«¡Ya te has ganado los cascos! 🎧»*).
- **Sin fecha**: se lleva una parte fija de lo que sobra tras los gastos (de
  serie, un 25 %) y se estima cuándo se llegará.
- Si la cuota no cabe en lo que sobra: aviso ⚠️ con la fecha más cercana
  posible.
- Varias metas: reparto a partes iguales o por orden de prioridad.

---

## Ideas para después de la 4.0

La 4.1 está en [`NOTAS_TECNICAS.md`](NOTAS_TECNICAS.md). Los esquemas de color al azar de
la 3.1 (análogos, triádico y dividido) los sustituyen allí otros tres.

- Leer un calendario `.ics` y sacar de él los recordatorios.
- Alta rápida de un recordatorio desde la bandeja.
- La app en inglés, con selector de idioma (los textos ya están centralizados
  desde la 3.0).
