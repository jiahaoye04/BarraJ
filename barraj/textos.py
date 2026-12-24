"""
Todos los textos que ve el usuario, por clave. Sin Tk ni Windows.

`tx("general.inicio")` devuelve el texto; con datos, rellena sus {huecos}. Para
traducir la app bastará con otro diccionario con las mismas claves.

Los valores que se guardan en la configuración ("Media", "porcentaje"…) son
identificadores: no se traducen. Aquí está su etiqueta.
"""

ES = {
    # ---------------------------------------------------------------- comunes
    "app.titulo_configurar": "{nombre} · v{version}",
    "app.version": "v{version}",
    "comun.cancelar": "Cancelar",
    "comun.s": "s",
    "comun.min": "min",
    "comun.px": "px",
    "comun.porcentaje": "{valor} %",

    # --------------------------------------------------------------- arranque
    "arranque.faltan_librerias": (
        "Faltan librerías para arrancar ({error}).\n\n"
        "Instálalas desde una consola con:\npip install \"pystray>=0.19.5,<0.20\" pillow pywebview"
    ),
    "arranque.version_antigua": (
        "Hay una versión anterior abierta y no he podido cerrarla.\n\n"
        "Ejecuta BarraJ-cerrar.bat o reinicia el equipo, y vuelve a abrir BarraJ."
    ),

    # --------------------------------------------------------- ventana de ajustes
    "pestana.general": "General",
    "pestana.barra": "Barra",
    "pestana.monitores": "Monitores",
    "pestana.avisos": "Avisos",
    "pestana.recordatorios": "Recordatorios",
    "pestana.celebracion": "Celebración",
    "pestana.apariencia": "Apariencia",
    "pestana.gastos": "Mis gastos",

    # ---------------------------------------------------------------- General
    "general.hoy": "Jornada",
    "general.inicio": "Hora de inicio",
    "general.inicio_pista": "Se puede corregir en cualquier momento. Los descansos se conservan.",
    "general.inicio_margen": "Ya con {margen} min de margen de fichaje. Se puede corregir en cualquier momento.",
    "general.duracion": "Horas de trabajo de hoy",
    "general.duracion_pista": "Sin contar los descansos. Si las cambias, valen solo para hoy.",
    "general.horario": "Horario",
    "general.horario_dias": "Horas de cada día",
    "general.horario_pista": "Sin contar los descansos. Un día vacío es que no trabajas: BarraJ no empieza sola.",
    "general.copiar_lunes": "Copiar el lunes de martes a viernes",
    "general.excepciones": "Horas de otra fecha",
    "general.excepciones_pista": (
        "Para dejar puestos antes los días distintos, como 24/12 con 5:00. Sin horas, es un "
        "festivo. Se borran solas a los dos meses."
    ),
    "general.excepcion_fecha": "Fecha",
    "general.excepcion_horas": "Horas",
    "general.excepcion_festivo": "festivo",
    "general.excepcion_anadir": "Añadir fecha",
    "general.excepcion_quitar": "Quitar",
    "general.avance": "Avance de la barra",
    "general.ritmo": "Ritmo",
    "general.ritmo_pista": "Equilibrado va lento al principio y rápido al final, que es como se siente el día.",
    "general.avance_real": "Real",
    "general.avance_curva": "Equilibrado",
    "general.intensidad": "Intensidad",
    "curva.auto": "Automática",
    "general.intensidad_pista": "La automática depende de las horas de cada día.",
    "curva.Lineal": "Lineal",
    "curva.Suave": "Suave",
    "curva.Media": "Media",
    "curva.Fuerte": "Fuerte",
    "general.completar": "Al completar la jornada",
    "general.tras_celebrar": "Después de celebrarlo",
    "general.completar_cerrar": "Cerrar la barra",
    "general.completar_extra": "Contar horas extra",
    "general.color_extra": "Color de las horas extra",
    "general.inactividad": "Inactividad",
    "general.descanso_auto": "Descanso automático",
    "general.descanso_auto_tras": "Sin ratón ni teclado durante",
    "general.descanso_auto_pista": (
        "Cuenta desde tu último movimiento. No se marca en una llamada ni con algo a "
        "pantalla completa, y se puede deshacer desde la bandeja."
    ),
    "general.arranque": "Arranque",
    "general.con_windows": "Iniciar con Windows",
    "general.arranque_pista": "Al acabar la jornada, BarraJ espera en la bandeja al día siguiente.",
    "general.empezar_sola": "Empezar sola",
    "general.empezar_sola_pista": (
        "Los días con horas, con la hora de encendido y sin preguntar. También al reanudar el "
        "equipo otro día."
    ),

    "general.margen": "Margen de fichaje",
    "general.margen_pista": (
        "Minutos desde que fichas hasta que estás en el PC. Se restan de la hora de inicio "
        "al empezar la jornada."
    ),

    # -------------------------------------------------------------- Monitores
    "monitores.donde": "Dónde se ve la barra",
    "monitor_modo.fijo": "En un monitor fijo",
    "monitor_modo.raton": "Siguiendo al ratón",
    "monitor_modo.cadena": "En varios monitores, en cadena",
    "monitor_pista.fijo": "Siempre en el mismo.",
    "monitor_pista.raton": "Pasa al monitor del cursor cuando lleva en él un segundo.",
    "monitor_pista.cadena": "La jornada se reparte a partes iguales y la barra pasa de uno a otro.",
    "monitores.tus_monitores": "Tus monitores",
    "monitores.elige_fijo": "Pulsa el monitor en el que quieres la barra.",
    "monitores.elige_raton": "La barra estará en el monitor en el que tengas el cursor.",
    "monitores.elige_cadena": (
        "Pulsa un monitor para quitarlo de la cadena o volver a ponerlo, al final. "
        "Se llenan en ese orden."
    ),
    "monitores.parte": "{desde}–{hasta} %",
    "monitores.nombre": "Monitor {n} · {ancho} × {alto}",
    "monitores.nombre_principal": "Monitor {n} · {ancho} × {alto} (principal)",
    "monitores.nombre_ausente": "Monitor {n} · {ancho} × {alto} (desconectado)",
    "monitores.pista": (
        "Si se desconecta un monitor elegido, la barra se queda en los demás o "
        "vuelve al principal, y regresa sola cuando lo conectes."
    ),

    # ------------------------------------------------------------------ Barra
    "barra.visibilidad": "Visibilidad",
    "barra.vis_siempre": "Siempre visible",
    "barra.vis_auto": "Oculta",
    "barra.vis_auto_pista": "Aparece al llevar el ratón al borde de abajo.",
    "barra.vis_asomar": "Oculta, y se asoma de vez en cuando",
    "barra.vis_asomar_pista": "Además de aparecer con el ratón.",
    "barra.vis_asomar_cada": "Cada",
    "barra.vis_asomar_durante": "Durante",
    "barra.vis_salto": "Oculta, y aparece con cada salto",
    "barra.vis_salto_pista": "Necesita el avance por saltos, en Apariencia. Mejor con saltos de 10 min o más.",
    "barra.tamano": "Tamaño",
    "barra.altura": "Altura",
    "barra.altura_pista": "Se adapta a la escala de cada pantalla.",
    "barra.marcas": "Marca por cada hora trabajada",
    "barra.color_trabajo": "Color en trabajo",
    "barra.color_descanso": "Color en descanso",
    "barra.estilo": "Estilo",
    "barra.colores": "Colores",
    "barra.color_n": "Color {n}",
    "barra.paleta": "Paletas",
    "barra.quitar_color": "−",
    "barra.anadir_color": "+",
    "barra.origen": "Colores de cada jornada",
    "barra.origen_cuales": "Qué colores usar",
    "origen.fijo": "Los de abajo",
    "origen.aleatorio": "Al azar",
    "origen.favoritos": "De mis favoritos",
    "barra.dado": "🎲 Otros colores",
    "barra.guardar_favorito": "Guardar en favoritos",
    "barra.quitar_favorito": "Quitar el último",
    "barra.favoritos": "Favoritos: {n}",
    "barra.origen_pista": (
        "El dado cambia los colores solo hoy. Un favorito guarda el estilo, no los "
        "colores: cada vez sale un degradado distinto de la misma familia."
    ),
    "barra.restaurar": "Restaurar los colores de fábrica",
    "estilo.plano": "Plano",
    "estilo.degradado": "Degradado",
    "estilo.cambiante": "Cambiante",
    "estilo.movimiento": "En movimiento",
    "paleta.oceano": "Océano",
    "paleta.atardecer": "Atardecer",
    "paleta.aurora": "Aurora",
    "paleta.neon": "Neón",
    "paleta.bosque": "Bosque",
    "paleta.fuego": "Fuego",
    "paleta.lavanda": "Lavanda",
    "paleta.grafito": "Grafito",

    # ----------------------------------------------------------------- Avisos
    "avisos.hitos": "Hitos",
    "avisos.mostrar_hitos": "Avisar en momentos de la jornada",
    "avisos.valor_pista": (
        "Escribe 25 para un porcentaje, y 7:30 o 0:30 para un tiempo. "
        "Cuentan trabajo real, no lo que se ve con la curva."
    ),
    "avisos.col_tipo": "Tipo",
    "avisos.col_valor": "Valor",
    "avisos.col_mensaje": "Mensaje",
    "hito.porcentaje": "% de la jornada",
    "hito.trabajado": "Trabajado",
    "hito.restante": "Restante",
    "avisos.anadir": "Añadir hito",
    "avisos.quitar": "Quitar",
    "avisos.por_defecto": "Frases por defecto",
    "avisos.probar": "Probar aviso",
    "avisos.frases_pista": (
        "Separa varias frases con | y cada día saldrá una al azar. "
        "Variables: {restante} {trabajado} {salida} {porcentaje}"
    ),
    "avisos.donde": "Burbujas",
    "avisos.mostrar": "Dónde salen",
    "posicion.cursor": "Junto al cursor",
    "posicion.barra": "En la punta de la barra",
    "avisos.duracion": "Duración",
    "avisos.duracion_pista": "La automática depende del texto: entre 5 y 10 segundos.",
    "avisos.duracion_auto": "Automática",
    "avisos.duracion_fija": "Fija",
    "avisos.cerrar_pista": (
        "Las burbujas no se pueden pulsar: los clics pasan a la ventana de debajo. "
        "Para quitar una antes de tiempo, sacude el ratón a izquierda y derecha."
    ),
    "avisos.color": "Color",
    "burbuja.tema": "Del tema",
    "burbuja.modo": "Del modo actual",
    "burbuja.propio": "Personalizado",
    "avisos.comportamiento": "Comportamiento",
    "avisos.no_molestar": "No molestar",
    "avisos.no_molestar_pista": "Aplaza los avisos y la celebración si hay algo a pantalla completa.",
    "avisos.escritorio_remoto": "El escritorio remoto es trabajo normal",
    "avisos.escritorio_remoto_pista": (
        "Con una conexión a pantalla completa, los avisos salen y los descansos se detectan como siempre."
    ),
    "avisos.descanso_largo": "Avisar de un descanso largo",
    "avisos.descanso_largo_tras": "Cuando dure más de",
    "avisos.descanso_largo_pista": "En este mensaje también puedes usar {descanso}.",

    # ---------------------------------------------------------- Recordatorios
    "recordatorios.pista": (
        "Un aviso que no se va hasta que lo cierras. Sale con algo a pantalla completa, en un "
        "descanso y los días que no trabajas. Si has silenciado BarraJ, te espera en el panel de "
        "la bandeja."
    ),
    "recordatorios.vacio": "Todavía no hay recordatorios. Pon el primero: una reunión, el médico o sacar la basura.",
    "recordatorios.nombre": "Nombre",
    "recordatorios.nombre_ejemplo": "Reunión",
    "recordatorios.hora": "Hora",
    "recordatorios.antelaciones": "Minutos de antelación",
    "recordatorios.min_antes": "min antes",
    "recordatorios.repite": "Cuándo se repite",
    "recordatorios.activo": "Activado",
    "recordatorios.fecha": "Fecha",
    "recordatorios.dias": "Días de la semana",
    "repite.una": "Una vez",
    "repite.diario": "Cada día",
    "repite.dias": "Algunos días",
    "recordatorios.anadir": "Añadir recordatorio",
    "recordatorios.quitar": "Quitar",
    "recordatorios.antelaciones_pista": (
        "Puedes poner varias antelaciones separadas por comas; 0 es a su hora. Los de una vez "
        "se borran solos al día siguiente."
    ),
    "recordatorios.en_la_barra": "En la barra",
    "recordatorios.marcas": "Marcarlos en la barra",
    "recordatorios.marcas_pista": (
        "Una marca donde cae cada uno si trabajas sin parar desde ahora. Al pasar el ratón se "
        "ve cuál es."
    ),
    "recordatorio.en": "{nombre} en {tiempo}",
    "recordatorio.ahora": "{nombre}: ahora",
    "recordatorio.hace": "{nombre}: empezó hace {tiempo}",
    "recordatorio.perdidas": "Mientras no estabas: {lista}",
    "recordatorio.proximo": "Próximo aviso: {dia} a las {hora}",
    "recordatorio.no_avisara": "Ya no avisará: esa hora ha pasado",
    "recordatorio.apagado": "Apagado",
    "recordatorio.marca": "{nombre} a las {hora}",
    "recordatorio.vale": "Vale",
    "recordatorio.posponer": "En 5 min",
    "dia.ayer": "ayer",
    "dia.hoy": "hoy",
    "dia.manana": "mañana",

    # ------------------------------------------------------------ Celebración
    "celebracion.estilo": "Al completar la jornada",
    "celebracion.emojis": "Lluvia de emojis",
    "celebracion.emojis_propios": "Lluvia con tus emojis",
    "celebracion.imagen": "Lluvia con una imagen",
    "celebracion.texto": "Tarjeta con un texto",
    "celebracion.minimalista": "Minimalista",
    "celebracion.ninguna": "Ninguna",
    "celebracion_pista.emojis": "La clásica.",
    "celebracion_pista.emojis_propios": "Escríbelos seguidos o separados por espacios.",
    "celebracion_pista.imagen": "Mejor un PNG con fondo transparente.",
    "celebracion_pista.minimalista": "Una burbuja discreta, donde salgan los avisos.",
    "celebracion.examinar": "Examinar…",
    "celebracion.detalles": "Detalles",
    "celebracion.mensaje": "Texto",
    "celebracion.duracion": "Duración",
    "celebracion.probar": "Probar celebración",
    "celebracion.tipo_imagenes": "Imágenes",
    "celebracion.tipo_todos": "Todos",

    # ------------------------------------------------------------- Apariencia
    "apariencia.tema_app": "Tema",
    "tema_app.sistema": "Sistema",
    "tema_app.claro": "Claro",
    "tema_app.oscuro": "Oscuro",
    "tema_app.medianoche": "Medianoche",
    "tema_app.sakura": "Sakura",
    "tema_app.bosque": "Bosque",
    "tema_app.terminal": "Terminal",
    "tema_app.cafe": "Café",
    "tema_app.contraste": "Alto contraste",
    "tema_app.propio": "Mi tema",
    "apariencia.crear_tema": "Crear mi tema",
    "apariencia.crear_tema_pista": "Elige un color y el resto se calcula para que todo se lea bien.",
    "apariencia.desde_color": "Desde un color",
    "apariencia.desde_windows": "Desde Windows",
    "apariencia.sorprendeme": "Sorpréndeme",
    "apariencia.usar_paleta": "Colores del tema en la barra",
    "apariencia.usar_paleta_pista": "Cambia los colores de trabajo y descanso por los que van con el tema.",
    "apariencia.usar": "Usar",
    "apariencia.tema_barra": "Barra",
    "apariencia.fondo_barra": "Fondo de la barra",
    "tema_barra.app": "Igual que la app",
    "tema_barra.sistema": "Como la barra de tareas",
    "tema_barra.claro": "Claro",
    "tema_barra.oscuro": "Oscuro",
    "tema_barra.ninguno": "Sin tema, colores tal cual",
    "apariencia.atenuacion": "Atenuación en oscuro",
    "apariencia.atenuacion_pista": "Apaga un poco los colores para que no deslumbren.",
    "apariencia.brillo": "Brillo de la punta",
    "apariencia.brillo_activo": "Brillo al avanzar",
    "apariencia.brillo_activo_pista": "Una estela de cometa en la punta de la barra.",
    "apariencia.cada": "Cada cuánto",
    "apariencia.rango_pista": "Con dos valores distintos, cada vez se elige uno al azar entre ellos.",
    "brillo_modo.continuo": "En cada píxel",
    "brillo_modo.pixeles": "Por píxeles",
    "brillo_modo.minutos": "Por minutos",
    "apariencia.intervalo": "Intervalo",
    "apariencia.desde": "Desde",
    "apariencia.hasta": "Hasta",
    "apariencia.a": "a",
    "unidad.pixeles": "píxeles",
    "unidad.minutos": "minutos",
    "apariencia.saltos": "Avance por saltos",
    "apariencia.saltos_pista": "La barra espera y avanza de golpe con cada destello.",
    "apariencia.preaviso": "Preaviso",
    "apariencia.preaviso_pista": "La punta brilla antes de saltar.",
    "apariencia.recta": "Recta final",
    "apariencia.recta_pista": "Los últimos minutos avanza sin saltos. Con 0, nunca.",

    # ------------------------------------------------------------- Mis gastos
    "gastos.activo": "Ver qué pagas con cada hora",
    "gastos.activo_pista": (
        "Lo que ganas mientras trabajas va pagando tus gastos, uno a uno. "
        "Los datos se guardan solo en este equipo."
    ),
    "gastos.periodo": "Del {desde} al {hasta}",
    "gastos.dia": "{dia} de {mes}",
    "gastos.mes": "{mes} de {anio}",
    "gastos.ganado": "ganado",
    "gastos.pagado_ya": "pagado",
    "gastos.total": "gastos y cuotas",
    "gastos.sobra": "quedará libre",
    "gastos.falta": "faltará",
    "gastos.ahora": "Ahora pagando: {nombre} ({porcentaje} %)",
    "gastos.cubiertos": "Gastos cubiertos. Lo que ganas ahora es para ti.",
    "gastos.sin_gastos": "Añade tus gastos para empezar.",
    "gastos.deficit": "⚠️ Los gastos superan en {falta} lo que ganas en el periodo.",
    "gastos.horas": "{directo} con la barra encendida y {auto} completadas con tu horario.",
    "gastos.sueldo": "Sueldo y horario",
    "gastos.sueldo_tipo": "Cómo lo sabes",
    "sueldo.periodo": "Neto al mes",
    "sueldo.hora": "Por hora",
    "gastos.neto": "Neto al mes",
    "gastos.por_hora": "Por hora",
    "gastos.sale_a": "Este periodo sale a {por_hora} la hora.",
    "gastos.horario": "Horario",
    "gastos.horario_pista": (
        "Es el de General. Los días que no uses BarraJ se completan con él: cuentan como "
        "ganados, pero no pagan gastos."
    ),
    "gastos.horario_cambiar": "Cambiar en General",
    "dia.0": "Lun",
    "dia.1": "Mar",
    "dia.2": "Mié",
    "dia.3": "Jue",
    "dia.4": "Vie",
    "dia.5": "Sáb",
    "dia.6": "Dom",
    "mes.1": "enero",
    "mes.2": "febrero",
    "mes.3": "marzo",
    "mes.4": "abril",
    "mes.5": "mayo",
    "mes.6": "junio",
    "mes.7": "julio",
    "mes.8": "agosto",
    "mes.9": "septiembre",
    "mes.10": "octubre",
    "mes.11": "noviembre",
    "mes.12": "diciembre",
    "gastos.dia_inicio": "Día en que empieza el mes",
    "gastos.dia_inicio_pista": "Por ejemplo, el día en que cobras.",
    "gastos.gastos": "Gastos",
    "gastos.nombre": "Nombre",
    "gastos.importe": "Importe",
    "gastos.periodicidad": "Cada cuánto se paga",
    "periodicidad.semanal": "a la semana",
    "periodicidad.mensual": "al mes",
    "periodicidad.trimestral": "al trimestre",
    "periodicidad.anual": "al año",
    "gastos.vacio": "Todavía no hay gastos. Empieza por el alquiler, una suscripción o el gimnasio.",
    "gastos.anadir": "Añadir gasto",
    "gastos.quitar": "Quitar",
    "gastos.cuesta": "Te cuesta {tiempo} de trabajo este mes ({coste})",
    "gastos.hecho": "Pagado ✔️ con {tiempo} de trabajo",
    "gastos.sorteo_pista": "Cada mes se pagan en un orden distinto, al azar. No se sabe cuál toca después.",
    "gastos.metas": "Metas",
    "gastos.metas_vacio": "Algo que quieras comprarte. Con fecha, se aparta una cuota cada mes; sin ella, una parte de lo que sobre.",
    "gastos.anadir_meta": "Añadir meta",
    "gastos.para_cuando": "Para cuándo",
    "gastos.sin_fecha": "Sin fecha",
    "gastos.meta_ahorrado": "{ahorrado} de {importe}",
    "gastos.meta_conseguida": "¡Conseguida! 🎉",
    "gastos.meta_cuota": "Cuota de {cuota} este mes",
    "gastos.meta_estimada": "Unos {cuota} al mes: lista en {mes}",
    "gastos.meta_sin_sobra": "Este mes no sobra nada para ella",
    "gastos.meta_no_cabe": "⚠️ La cuota no cabe en lo que sobra. Lo más pronto, {mes}",
    "gastos.meta_imposible": "⚠️ No sobra nada para ella después de los gastos",
    "gastos.reparto": "Entre varias metas",
    "gastos.reparto_pista": "Si no llega para todas.",
    "reparto.igual": "A partes iguales",
    "reparto.prioridad": "Por orden",
    "gastos.parte_libre": "Para las metas sin fecha",
    "gastos.parte_libre_pista": "Parte de lo que sobra después de los gastos.",
    "gastos.burbujas": "Avisos",
    "gastos.avisos": "Avisar en una burbuja",
    "gastos.avisos_pista": "Al empezar y al terminar de pagar cada gasto.",

    # ------------------------------------------------------------ pie y errores
    "pie.recordar": "Recordar para los próximos días",
    "pie.recordar_pista": "Si no, los cambios valen solo para hoy. El horario, los recordatorios y Mis gastos se guardan siempre.",
    "pie.guardar": "Guardar",
    "pie.empezar": "Empezar jornada",
    "error.inicio": "Hora de inicio no válida. Usa 9 o 9:30.",
    "error.duracion": "Duración no válida. Usa 8 o 8:30.",
    "error.fecha": "Fecha no válida: «{valor}». Usa 24/12 o 24/12/2026.",
    "error.fecha_repetida": "La fecha {valor} está dos veces.",
    "error.fecha_pasada": "La fecha {valor} ya ha pasado.",
    "error.hora": "Hora no válida: «{valor}». Usa 13 o 13:00.",
    "error.antelaciones": "Antelación no válida: «{valor}». Usa minutos separados por comas, como 10, 1.",
    "error.dias": "Elige algún día de la semana para «{nombre}».",
    "error.recordatorio_sin_nombre": "A un recordatorio le falta el nombre.",
    "error.hito": "Hito no válido: «{valor}». Usa 25 para % o 0:30 para tiempos.",
    "error.hito_vacio": "vacío",
    "error.imagen": "No encuentro la imagen de la celebración.",
    "error.emojis": "Escribe al menos un emoji propio.",
    "error.importe": "Importe no válido: «{valor}». Usa 12 o 12,50.",
    "error.sueldo": "Escribe tu sueldo para poder calcular.",
    "error.horario": "Mis gastos necesita las horas de algún día de la semana.",
    "error.sin_nombre": "A un gasto o meta le falta el nombre.",
    "error.ventana": (
        "No he podido abrir la ventana de ajustes.\n\n"
        "Necesita Microsoft Edge WebView2, que viene con Windows 11. Si falta, "
        "instálalo desde la web de Microsoft.\n\n{detalle}"
    ),

    # ---------------------------------------------------- burbujas de Mis gastos
    # Varias por tipo: cada vez sale una al azar.
    "burbuja_empieza.1": "Las próximas {tiempo} son para {nombre}",
    "burbuja_empieza.2": "Ahora toca {nombre}: {tiempo} de trabajo",
    "burbuja_empieza.3": "Empiezas a pagar {nombre}. Te llevará {tiempo} ⏳",
    "burbuja_empieza_meta.1": "Ahora trabajas para {nombre} ({k}/{n}) 🎯",
    "burbuja_empieza_meta.2": "Las próximas {tiempo} van a tu meta: {nombre} ({k}/{n})",
    "burbuja_pagado.1": "{nombre}, pagado. Este mes ya es tuyo ✔️",
    "burbuja_pagado.2": "Uno menos: {nombre} ✔️",
    "burbuja_pagado.3": "{nombre}: cubierto. A por el siguiente 💪",
    "burbuja_pagados.1": "Pagados de una vez: {nombre} ✔️",
    "burbuja_pagados.2": "Varios menos: {nombre} ✔️",
    "burbuja_cuota.1": "Cuota de {nombre} guardada ({k}/{n}) 🐷",
    "burbuja_cuota.2": "{nombre}, un paso más cerca ({k}/{n})",
    "burbuja_conseguida.1": "¡Ya te has ganado {nombre}! 🎉",
    "burbuja_conseguida.2": "Meta conseguida: {nombre} 🏆",
    "burbuja_todo.1": "Gastos del mes cubiertos. Desde aquí, todo lo que ganas es para ti 💰",
    "burbuja_todo.2": "Todo pagado este mes. Lo que viene ahora es tuyo 🎈",
    "burbuja_fuera.1": "Mientras estabas fuera se pagaron: {nombre} 🏖️",
    "burbuja_fuera.2": "Pagado en tu ausencia: {nombre} 🌴",
    "comun.y": "{lista} y {ultimo}",

    # ---------------------------------------------------------------- bandeja
    "bandeja.cambiar_modo": "Cambiar modo",
    "bandeja.configurar": "Configurar",
    "bandeja.gastos": "Mis gastos",
    "bandeja.recordatorios": "Recordatorios",
    "bandeja.hoy_trabajo": "Hoy trabajo…",
    "bandeja.otra_duracion": "Otra…",
    "bandeja.dado": "🎲 Otros colores para hoy",
    "bandeja.guardar_colores": "Guardar estos colores en favoritos",
    "bandeja.silenciar": "Silenciar todo hasta mañana, también los recordatorios",
    "bandeja.deshacer_descanso": "Deshacer descanso automático",
    "bandeja.terminar": "Terminar",
    "bandeja.en_silencio": "en silencio hasta mañana",
    "bandeja.por_ver": "{n} por ver",

    # ------------------------------------------------------ panel de la bandeja
    "panel.llevas": "Llevas {trabajado} de {objetivo}",
    "panel.trabajo": "Trabajando · sales a las {salida}",
    "panel.descanso": "En descanso, {tiempo} · sales a las {salida}",
    "panel.de_mas": "Jornada completada · {tiempo} de más",
    "panel.sin_jornada": "Sin jornada en marcha",
    "panel.en_espera": "BarraJ espera al próximo día de trabajo.",
    "panel.empezar": "Empezar ahora",
    "panel.colores": "Colores al azar",
    "panel.silenciar": "Silenciar",
    "panel.en_silencio": "En silencio",
    "panel.pista_silenciar": (
        "Silenciar calla todo menos la barra, también los recordatorios, hasta mañana."
    ),
    "panel.pista_en_silencio": (
        "Hasta mañana no sale nada, tampoco los recordatorios. Los que venzan te esperan aquí."
    ),
    "panel.configurar": "Configurar",
    "panel.mientras": "Mientras estabas en silencio",
    "panel.y_mas": "y {n} más",
    "panel.visto": "Visto",
    "panel.hoy_trabajo": "Hoy trabajo",
    "panel.otra": "otra…",
    "panel.rapido": "Recordar: 13:00 Reunión o 20m Llamar",
    "panel.gastos": "Mis gastos",
    "panel.recordatorios": "Recordatorios",
    "panel.deshacer": "Deshacer descanso automático",
    "panel.terminar": "Terminar",
    "panel.terminar_jornada": "¿Terminar? BarraJ se cierra y se borra el progreso de hoy.",
    "panel.terminar_espera": "¿Terminar? Con BarraJ cerrada no hay recordatorios.",
    "rapido.apuntado": "Apuntado: {nombre}, {dia} a las {hora}.",
    "rapido.no_entiendo": "No lo entiendo. Escribe algo como «13:00 Reunión» o «20m Llamar».",
    "rapido.hora": "«{valor}» no es una hora. Usa algo como 13:00.",
    "rapido.solo_hora": (
        "Aquí solo entiendo la hora: «13:00 Reunión» o «20m Llamar». Para otro día, en "
        "Recordatorios."
    ),
    "rapido.sin_nombre": "Falta de qué te aviso. Por ejemplo, «13:00 Reunión».",
    "rapido.largo": "Es muy largo: caben {maximo} letras.",
    "rapido.sin_guardar": "No he podido guardarlo. Prueba otra vez en un momento.",

    # --------------------------------------------------------------- silencio
    "silencio.pendiente": "{cuando} {nombre}",

    # ---------------------------------------------------------------- tooltip
    "tooltip.trabajo": "Trabajo",
    "tooltip.descanso": "Descanso",
    "tooltip.base": "{modo}  ·  {trabajado} / {objetivo}",
    "tooltip.con_descanso": "  ·  descanso {descanso}",
    "tooltip.de_mas": "  ·  +{tiempo} de más",
    "tooltip.quedan": "  ·  quedan {restante} (salida {salida})",
    "tooltip.silencio": "  ·  en silencio",
    "tooltip.deficit": "  ⚠️",

    # -------------------------------------------------------- resumen y avisos
    "resumen.completada": "Jornada completada",
    "resumen.trabajado": "Has trabajado {trabajado}",
    "resumen.descanso": "  ·  descanso {descanso}",
    "aviso.empezada": (
        "Jornada empezada a las {hora}{margen}. Si no es correcto, cámbialo en Configurar, "
        "en el icono de la bandeja."
    ),
    "aviso.empezada_margen": ", con {margen} min de margen",
    "aviso.duracion_hoy": "Hoy trabajas {duracion}. Sales a las {salida}.",
    "aviso.horario_unico": (
        "Mis gastos usa ahora el horario de General, el mismo que la barra. Lo que ganas por "
        "hora puede haber cambiado: míralo en Configurar."
    ),
    "aviso.sin_inicio_windows": "No he podido cambiar el inicio con Windows.",
    "aviso.favorito": "Guardado en favoritos 🎨",
    "aviso.prueba": "Así se verán los avisos 👋",
    "aviso.descanso_contado": (
        "He contado {tiempo} como descanso. Si no lo era, deshazlo desde la bandeja."
    ),
    "aviso.descanso_deshecho": "Descanso automático deshecho: ese rato cuenta como trabajo.",
    "aviso.tras_silencio": "Mientras estabas en silencio: {lista}. Lo tienes en el panel de la bandeja.",
    "aviso.no_guardado": (
        "No he podido guardar en la carpeta de datos. Si cierras BarraJ ahora, "
        "se perderán los últimos cambios."
    ),

    # ---------------------------- valores de fábrica que el usuario puede editar
    "fabrica.hito_25": "Primer cuarto hecho. Buen ritmo. | 25 % fuera. Arrancada sólida.",
    "fabrica.hito_33": "Un tercio despachado. Lo más pesado ya está rodando.",
    "fabrica.hito_50": (
        "Ecuador de la jornada. De aquí en adelante, cuesta abajo. | "
        "Mitad hecha. La otra mitad ya te conoce."
    ),
    "fabrica.hito_75": "Tres cuartos. Ya se ve la salida desde aquí.",
    "fabrica.quedan_30": "Media hora y libre. Ve cerrando frentes.",
    "fabrica.quedan_10": "10 minutos. Guarda, commit y respira. Sales a las {salida}.",
    "fabrica.descanso_largo": "Llevas {descanso} de descanso. ¿Volvemos?",
    "fabrica.celebracion": "¡Jornada completada!",
}


def tx(clave: str, **datos) -> str:
    """Texto de la interfaz. Sin datos, las {variables} se dejan tal cual."""
    texto = ES[clave]
    return texto.format(**datos) if datos else texto
