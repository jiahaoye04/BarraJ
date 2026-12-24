# Plan de trabajo · BarraJ 4.2.0 «A mano»

> Documento de trabajo para **Claude Code**, acordado con el autor el 24 de diciembre de
> 2026. La funcionalidad está bien; lo que falla es llegar a ella.
>
> Al terminar, las decisiones y lo aprendido pasan a `docs/NOTAS_TECNICAS.md` y este
> fichero se borra.

---

## 0. En una línea

El menú de la bandeja se convierte en un **panel propio**, con el **tema de la app** y lo que
más se usa a un clic; y **Silenciar** calla de verdad todo menos la barra.

## Decisiones

| Problema | Decisión | Por qué |
|---|---|---|
| Doce opciones seguidas, todas iguales | Un panel: tres acciones grandes y el resto, en pequeño | Son las que usa el autor |
| El menú sale siempre claro | El panel usa los temas de BarraJ | Lo dibujaba Windows, sin mirar el tema |
| Para casi todo hay que abrir Configurar | Se hace en el panel y el efecto es inmediato | Configurar abre otro proceso y pide guardar |
| Clic izquierdo | **Igual que ahora**: cambia de modo | Aceptado por el autor |
| Clic derecho | Abre el panel | Aceptado por el autor |
| «Silenciar» solo calla parte | Calla todo lo que aparece en pantalla, salvo la barra | Pedido por el autor |

## A. El panel

- **tkinter + Pillow**, en el proceso de la barra: tiene que salir al momento. Nada de
  WebView2. Sin dependencias nuevas.
- **Contenido, de arriba abajo:**
  1. Estado: llevas X de Y, modo y hora de salida prevista, con su mini barra.
  2. **Tres acciones grandes: Colores al azar · Silenciar · Configurar.**
  3. En pequeño: *Hoy trabajo* con − / + y «otra…», recordatorio rápido, *Mis gastos*,
     *Recordatorios* y *Terminar*.
  4. Solo cuando toca: *Deshacer descanso automático* y *Guardar estos colores*. Nada de
     opciones en gris.
- *Probar celebración* sale de aquí: ya está en Configurar → Celebración.
- **Colores al azar** no cierra el panel: se tira las veces que haga falta viendo la barra. Al
  lado, la estrella para guardarlos. **Configurar** abre los ajustes y cierra el panel.
- **Hoy trabajo**: pasos de 30 min, solo para hoy, con las reglas y límites de
  `cambiar_duracion`.
- **Recordatorio rápido**: una línea, «13:00 Reunión» o «20m Llamar», y Enter. Antelación y
  demás, las de fábrica. Si no se entiende, lo dice ahí mismo y no borra lo escrito. Usa la
  agenda y las validaciones que ya hay.
- **Terminar** no se puede pulsar sin querer: apartado y con confirmación en el propio panel.
- **En espera** (sin jornada): lo que no tiene sentido no sale y se ofrece empezar.
- **Aspecto**: tokens de `tema_app`, incluidos los 8 temas, «Mi tema» y «Sistema» en directo.
  Esquinas redondeadas de Windows 11 (`DwmSetWindowAttribute`), sin borde de ventana. Iconos
  y textos legibles en todos los temas.
- **Comportamiento**: junto al icono y dentro del área de trabajo de su monitor, con la barra
  de tareas en cualquier lado. Escala por monitor. Se cierra al pulsar fuera, con Esc o con
  otro clic derecho. Se maneja con teclado y con foco visible. La barra no se le pone encima
  (`_bucle_topmost` ya lo evita con los menús).
- **pystray**: hoy el menú nativo lo abre él. Mira cómo interceptar `WM_RBUTTONUP`
  (`_on_notify` es interno y va fijado en su tabla al crear el icono): aíslalo en
  `bandeja.py`, con la versión de pystray acotada. Si el panel fallara, sale el menú nativo:
  nunca se queda sin forma de cerrar la app. Todo hacia Tk, por `root.after`.
- El clic izquierdo no gana ningún retraso (nada de esperar un doble clic).
- **Fluidez**: abrir y responder a cada pulsación, sin espera apreciable (objetivo, menos de
  100 ms). Mide y apúntalo.

## B. Silenciar

- **Calla todo lo que aparece en pantalla y no es la barra**: burbujas (saltos, preavisos,
  descanso automático, gastos, favoritos…), ventanas de **recordatorios** y **celebración**
  (emojis, imagen, texto y minimalista). Lo que ya esté a la vista se cierra.
- **La barra sigue igual**: colores, brillo, avance, marcas y aparecer sola. El tooltip al
  pasar el ratón por ella, también: solo sale si se busca. *(Supuesto)*
- Hoy no pasan por `silenciado` las llamadas con `respetar=False`, las ventanas de
  `avisador.py` ni `lanzar_celebracion`. Que haya **una sola puerta** por la que pase todo lo
  que se enseña, para que lo próximo que se añada también calle.
- **Excepción**: lo que se abre a propósito (panel, Configurar, sus botones de probar) y los
  errores que impiden arrancar.
- **Sin perder nada**: los recordatorios que venzan en silencio y los fallos de guardado
  quedan en el panel, «Mientras estabas en silencio: 13:00 Reunión», y al quitarlo se ven ahí.
  No salen todos de golpe.
- **Se nota que está puesto**: el botón activo en el panel y una marca en el icono de la
  bandeja, legible a 16 px. Al silenciar no sale una burbuja que diga que has silenciado.
- **Hasta mañana**, como ahora, y también en espera. Se guarda con su fecha en vez de con un
  sí o no; el `silenciado` de antes se convierte. Reiniciar BarraJ no lo quita.
- Sin celebración, el final de la jornada hace lo mismo que con ella: `al_completar`, resumen
  de gastos y espera del día siguiente.
- El texto dice lo que hace: que también calla los recordatorios.

## Pasos y dependencias

1. **B**, la lógica y sus pruebas (estado, migración, puerta única).
2. **A**, el panel. Puede empezar a la vez si no se pisan `barra.py` ni `textos.py`; la
   integración va después de B.
3. Revisión, documentación y entrega.

## Pruebas

- Sin Windows: silencio con cada tipo de aviso, recordatorio que vence en silencio, celebración
  callada con cada `al_completar`, cambio de día, reinicio y migración; lectura del
  recordatorio rápido, con sus errores; colocación del panel en las cuatro esquinas.
- El panel con xvfb en todos los temas, a 100 %, 125 % y 150 %, con jornada, en descanso, en
  espera, en horas extra y en silencio. Mira las capturas.
- En Windows (Actions): la prueba de humo abre el panel, pulsa cada acción y comprueba que el
  menú nativo sigue de reserva.

## Entrega

- Documentación completa según `CLAUDE.md`, con captura del panel. La tabla de la bandeja del
  README cambia entera.
- *Alta rápida de recordatorios* sale de «Pendiente».
- Versión 4.2.0, PR a `main`, fusión y release.

## Solo se puede comprobar en el equipo del autor

El clic en el icono real (también dentro del desplegable de iconos ocultos), foco y cierre al
pulsar fuera, varios monitores con escalas distintas y el escritorio remoto.
