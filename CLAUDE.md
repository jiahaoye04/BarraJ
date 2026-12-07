# Instrucciones para Claude Code · BarraJ

BarraJ es una barra de progreso de la jornada laboral para Windows 11: una
franja fina sobre la barra de tareas que se llena durante el día, con modos
trabajo/descanso, avisos, saltos y celebraciones. Se desarrolla como un
producto real, con versiones, notas de parche y documentación cuidada.

El plan de trabajo está en **[`docs/HOJA_DE_RUTA.md`](docs/HOJA_DE_RUTA.md)**.
Léelo entero antes de empezar cualquier versión.

---

## Forma de trabajar

1. **Antes de escribir código**, comprueba que tienes todos los detalles. Si
   falta algo o algo es ambiguo, pregunta. Cuando lo tengas todo, resume lo
   que vas a hacer y **pide el visto bueno**. No programes sin él.
2. Las ideas del autor son eso, ideas, no reglas cerradas, y los números que
   da son orientativos: se calibran al probar. Si ves un fallo o una mejora en
   algo ya decidido, dilo sin reparos.
3. Se prefieren las soluciones **automáticas**, que no piden nada al usuario,
   frente a atajos de teclado o pasos manuales.
4. Una versión por rama y por PR. **No fusiones**: el autor revisa, fusiona y
   publica la release.
5. Trabaja por partes pequeñas y comprobables. Si una versión es grande,
   propón primero cómo trocearla.
6. Responde en castellano de España.

## Principios técnicos

- **Pocas dependencias.** Hoy solo `pystray` y `pillow`. Desde la 4.0 se
  añade `pywebview` (ver la hoja de ruta). Cualquier otra dependencia hay que
  justificarla y pedirla antes.
- **API de Windows con `ctypes`**, sin `pywin32`.
- **Nunca perder datos del usuario.** Todo cambio de formato de la
  configuración o del estado lleva migración automática desde el formato
  anterior. Los ficheros se escriben de forma atómica: primero a un temporal
  y luego se reemplaza.
- **DPI por monitor activado** (desde la 2.1): todas las coordenadas son
  píxeles físicos. Cualquier medida en píxeles que deba verse igual en todas
  las pantallas se multiplica por `dpi / 96`.
- Lo que deba ir rápido (leer el cursor, por ejemplo) no va en `after()` de
  Tk: en Windows su temporizador da saltos de unos 15,6 ms. Se usa un hilo
  que solo marca eventos; **Tk nunca se toca desde otro hilo**.
- Python redondea `round()` al par (`round(2.5) = 2`). Para píxeles, usa
  `math.floor(x + 0.5)`.
- Tk no acepta `grid(sticky="center")`: usa `sticky=""`.
- La barra se ancla al **área de trabajo** (`SPI_GETWORKAREA`), no al borde
  físico de la pantalla: la barra de tareas de Windows 11 siempre queda por
  encima.

## Probar

- Estás en Windows: **ejecuta la app de verdad** y comprueba lo que cambies.
  Con `pythonw` los errores no se ven. Para ver la traza, lánzala con
  `python.exe`.
- La lógica que no dependa de Windows ni de Tk (tiempos, configuración,
  colores, gastos…) lleva pruebas con `unittest` de la biblioteca estándar en
  `tests/`. Se ejecutan con `python -m unittest`.
- En el PR, indica qué se ha probado de verdad y qué no.

## Versiones y Git

- Versionado semántico: **mayor** si cambia cómo funciona algo que ya
  existía (incluye rutas o ficheros), **menor** si añade funciones y
  **parche** si corrige.
- La versión vive en una constante `VERSION` y se ve en Configurar y en el
  tooltip.
- Rama `release/X.Y.Z`, un commit claro (o pocos) y un PR titulado
  `BarraJ X.Y.Z · «Nombre»`.
- **Autor de los commits: `jiahaoye04 <jiahaoye0427@gmail.com>`.** Comprueba
  `git config user.email` antes del primer commit.
- Mensajes de commit en castellano.

## Documentación de cada versión

Cada versión actualiza, con el estilo de las anteriores:

| Fichero | Contenido |
|---|---|
| `CHANGELOG.md` | Entrada [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) (Añadido / Cambiado / Corregido / Eliminado) y enlace al pie `[X.Y.Z]: …/releases/tag/vX.Y.Z` |
| `docs/notas-de-version/X.Y.Z.md` | Notas al estilo de un producto oficial: tabla de cabecera (fecha, tipo, desde qué versión), «Lo más destacado» con emojis, una sección por novedad, «A tener en cuenta» y «Cómo actualizar» |
| `docs/notas-de-version/README.md` | Fila nueva en el índice |
| `docs/NOTAS_TECNICAS.md` | Cuaderno de desarrollo: el porqué de cada decisión, los fallos encontrados y la lista «Pendiente / ideas» |
| `README.md` | Insignia de versión, recuadro de novedades, secciones afectadas y tabla de versiones |

- Desde la 3.0, el README y las notas de versión van también en inglés
  (`README.en.md`, `X.Y.Z.en.md`). El CHANGELOG y las notas técnicas, solo en
  castellano.
- Al terminar, deja en la conversación el texto de la release (las notas con
  enlaces absolutos a `blob/vX.Y.Z/…`), listo para pegar en GitHub.
- **Nada personal en el repo**, que es público: ni rutas del equipo del autor,
  ni modelos de monitor o ratón, ni importes reales. En los ejemplos se usan
  datos inventados.

## Nombre

La aplicación se llama **BarraJ** en todas partes. Desde la 3.0.0 no quedan
«Barra de jornada», `barra_jornada`, `jornada.bat` ni `BarraJornada` (ver la
hoja de ruta). La palabra «jornada» solo se usa como vocabulario: «Jornada
completada».
