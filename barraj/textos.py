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
    "comun.aceptar": "Aceptar",
    "comun.cancelar": "Cancelar",
    "comun.color": "Color",
    "comun.s": "s",
    "comun.min": "min",
    "comun.px": "px",
    "comun.porcentaje": "{valor} %",

    # --------------------------------------------------------------- arranque
    "arranque.faltan_librerias": (
        "Faltan librerías para arrancar ({error}).\n\n"
        "Instálalas desde una consola con:\npip install pystray pillow"
    ),
    "arranque.version_antigua": (
        "Hay una versión anterior abierta y no he podido cerrarla.\n\n"
        "Ejecuta BarraJ-cerrar.bat o reinicia el equipo, y vuelve a abrir BarraJ."
    ),

    # --------------------------------------------------------------- pestañas
    "pestana.general": "General",
    "pestana.barra": "Barra",
    "pestana.monitores": "Monitores",
    "pestana.avisos": "Avisos",
    "pestana.celebracion": "Celebración",
    "pestana.apariencia": "Apariencia",

    # ---------------------------------------------------------------- General
    "general.inicio": "Hora de inicio",
    "general.duracion": "Trabajo efectivo (h:mm)",
    "general.avance": "Avance de la barra",
    "general.avance_real": "Real (ritmo constante)",
    "general.avance_curva": "Equilibrado (lento al principio, rápido al final)",
    "general.intensidad": "Intensidad de la curva: {nombre}",
    "curva.Lineal": "Lineal",
    "curva.Suave": "Suave",
    "curva.Media": "Media",
    "curva.Fuerte": "Fuerte",
    "general.completar": "Al completar la jornada",
    "general.completar_cerrar": "Celebrar y cerrar la barra",
    "general.completar_extra": "Celebrar y seguir contando horas extra",
    "general.color_extra": "Color de las horas extra",
    "general.inactividad": "Inactividad",
    "general.descanso_auto": "Descanso automático tras",
    "general.descanso_auto_fin": "min sin ratón ni teclado",
    "general.descanso_auto_pista": (
        "Cuenta como descanso desde tu último movimiento. Si no lo era, "
        "se deshace desde el icono de la bandeja. No se marca en una llamada "
        "(micrófono o cámara en uso) ni con algo a pantalla completa."
    ),

    "general.arranque": "Arranque",
    "general.con_windows": "Iniciar con Windows",
    "general.empezar_sola": "Empezar sola con la hora de encendido",
    "general.arranque_pista": (
        "También al reanudar el equipo otro día: al acabar la jornada, BarraJ "
        "espera en la bandeja. La hora se corrige aquí, en Hora de inicio."
    ),

    # ------------------------------------------------------------------ Barra
    "monitores.donde": "Dónde se ve la barra",
    "monitores.fijo": "En un monitor fijo:",
    "monitores.raton": "Siguiendo al ratón",
    "monitores.raton_pista": "Pasa al monitor del cursor cuando lleva en él un segundo.",
    "monitores.cadena": "En varios monitores, en cadena",
    "monitores.cadena_pista": (
        "La jornada se reparte a partes iguales y la barra pasa de un monitor al "
        "siguiente, en este orden. Con dos, el primero llega hasta el 50 %."
    ),
    "monitores.principal": "El principal",
    "monitores.nombre": "Monitor {n} · {ancho} × {alto}",
    "monitores.nombre_principal": "Monitor {n} · {ancho} × {alto} (principal)",
    "monitores.nombre_ausente": "Monitor {n} · {ancho} × {alto} (desconectado)",
    "monitores.subir": "↑",
    "monitores.bajar": "↓",
    "monitores.pista": (
        "Si se desconecta un monitor elegido, la barra se queda en los demás o "
        "vuelve al principal, y regresa sola cuando lo conectes. La altura se "
        "adapta a la escala de cada pantalla."
    ),

    "barra.visibilidad": "Visibilidad",
    "barra.vis_siempre": "Siempre visible",
    "barra.vis_auto": "Oculta; aparece al pasar el ratón por abajo",
    "barra.vis_asomar": "Al pasar el ratón + asomar cada",
    "barra.vis_asomar_durante": "min durante",
    "barra.vis_salto": "Al pasar el ratón + aparecer con cada salto",
    "barra.vis_salto_pista": (
        "Aparece antes de cada salto y se esconde al terminar. Necesita el avance por "
        "saltos (pestaña Apariencia); mejor con saltos de 10 min o más."
    ),
    "barra.tamano": "Tamaño",
    "barra.altura": "Altura",
    "barra.marcas": "Marca por cada hora trabajada",
    "barra.color_trabajo": "Color en trabajo",
    "barra.color_descanso": "Color en descanso",
    "barra.estilo": "Estilo",
    "barra.paleta": "Paleta",
    "barra.elegir_paleta": "Elegir…",
    "barra.quitar_color": "−",
    "barra.anadir_color": "+",
    "barra.origen": "Colores de cada jornada",
    "origen.fijo": "Los de arriba",
    "origen.aleatorio": "Nuevos al azar",
    "origen.favoritos": "Al azar, de mis favoritos",
    "barra.dado": "🎲 Otros colores",
    "barra.guardar_favorito": "Guardar esta",
    "barra.quitar_favorito": "Quitar la última",
    "barra.favoritos": "Favoritos: {n}",
    "barra.origen_pista": (
        "El dado cambia los colores solo hoy. Un favorito guarda el estilo, no los "
        "colores: cada vez sale un degradado distinto de la misma familia."
    ),
    "barra.restaurar": "Restaurar colores",
    "barra.vista_previa": "Vista previa",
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
    "avisos.mostrar_hitos": "Mostrar avisos de hito en una burbuja",
    "avisos.valor_pista": (
        "Valor: 25 para un % de la jornada; 7:30 o 0:30 para tiempos. "
        "Los % cuentan trabajo real, no lo que se ve con la curva."
    ),
    "avisos.col_tipo": "Tipo",
    "avisos.col_valor": "Valor",
    "avisos.col_mensaje": "Mensaje",
    "hito.porcentaje": "% jornada",
    "hito.trabajado": "Trabajado",
    "hito.restante": "Restante",
    "avisos.anadir": "+ Añadir hito",
    "avisos.por_defecto": "Frases por defecto",
    "avisos.probar": "Probar aviso",
    "avisos.frases_pista": (
        "Varias frases separadas con | → cada día sale una al azar.   "
        "Variables: {restante} {trabajado} {salida} {porcentaje}"
    ),
    "avisos.donde": "Dónde y cuánto",
    "avisos.mostrar": "Mostrar",
    "avisos.en_cursor": "Junto al cursor",
    "avisos.en_barra": "En la punta de la barra",
    "avisos.duracion": "Duración",
    "avisos.duracion_auto": "Automática según el texto",
    "avisos.duracion_fija": "Fija",
    "avisos.cerrar_pista": (
        "Los avisos no se pueden pulsar: los clics pasan a la ventana de debajo. "
        "Para quitar uno antes de tiempo, sacude el ratón a izquierda y derecha "
        "(→ ← →). Automática: 4 s + 0,3 s por palabra, entre 5 y 10 s."
    ),
    "avisos.color": "Color",
    "burbuja.tema": "Del tema",
    "burbuja.modo": "Del modo actual",
    "burbuja.propio": "Personalizado",
    "avisos.comportamiento": "Comportamiento",
    "avisos.no_molestar": "No molestar: aplazar avisos y celebración si hay algo a pantalla completa",
    "avisos.descanso_largo": "Aviso de descanso largo tras",
    "avisos.descanso_largo_pista": "Variable extra para este mensaje: {descanso}",

    # ------------------------------------------------------------ Celebración
    "celebracion.estilo": "Estilo de la celebración",
    "celebracion.emojis": "Emojis (lluvia de emojis, la clásica)",
    "celebracion.emojis_propios": "Emojis propios",
    "celebracion.imagen": "Imagen PNG",
    "celebracion.examinar": "Examinar…",
    "celebracion.texto": "Texto",
    "celebracion.minimalista": (
        "Minimalista (una burbuja discreta, donde salgan los avisos, con el texto de arriba)"
    ),
    "celebracion.ninguna": "Ninguna",
    "celebracion.duracion": "Duración",
    "celebracion.probar": "Probar celebración",
    "celebracion.pista": (
        "Emojis propios: escríbelos seguidos o separados por espacios. "
        "Imagen: mejor un PNG con fondo transparente; se usa en varios tamaños. "
        "Si la imagen no se puede abrir, se usa la lluvia de emojis."
    ),
    "celebracion.elegir_imagen": "Imagen para la celebración",
    "celebracion.tipo_imagenes": "Imágenes",
    "celebracion.tipo_todos": "Todos",

    # ------------------------------------------------------------- Apariencia
    "apariencia.tema_app": "Tema de la aplicación",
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
    "apariencia.usar_paleta": "Usar sus colores en la barra",
    "apariencia.crear_tema": "Crear mi tema",
    "apariencia.desde_color": "Desde un color…",
    "apariencia.desde_windows": "Desde Windows",
    "apariencia.sorprendeme": "Sorpréndeme",
    "apariencia.tema_app_pista": (
        "Afecta a este diálogo, al tooltip y a los avisos. Se aplica al momento."
    ),
    "apariencia.tema_barra": "Tema de la barra",
    "tema_barra.app": "Igual que la app",
    "tema_barra.sistema": "Sistema (sigue a la barra de tareas de Windows)",
    "tema_barra.claro": "Claro",
    "tema_barra.oscuro": "Oscuro (colores un poco atenuados)",
    "tema_barra.ninguno": "Sin tema (colores tal cual, como en la v1)",
    "apariencia.atenuacion": "Atenuación en oscuro",
    "apariencia.brillo": "Brillo de la punta",
    "apariencia.brillo_activo": "Brillo al avanzar (estela tipo cometa)",
    "apariencia.brillo_continuo": "Continuo (en cada píxel que avanza)",
    "apariencia.cada": "Cada",
    "apariencia.a": "a",
    "unidad.pixeles": "píxeles",
    "unidad.minutos": "minutos",
    "apariencia.saltos": "Avance por saltos: la barra espera y avanza de golpe con cada destello",
    "apariencia.preaviso": "Preaviso: la cabeza brilla",
    "apariencia.preaviso_fin": "s antes de saltar",
    "apariencia.recta": "Recta final: avance normal los últimos",
    "apariencia.recta_fin": "min (0 = nunca)",
    "apariencia.brillo_pista": (
        "Con dos valores distintos, cada pulso elige uno al azar dentro "
        "de ese rango. Con dos iguales, el intervalo es fijo. "
        "Los saltos necesitan «Cada … píxeles» o «Cada … minutos»; cuanto "
        "más tiempo se acumula, más rápido corre la punta."
    ),

    # ------------------------------------------------------------ pie y errores
    "pie.recordar": "Recordar esta configuración para los próximos días",
    "error.inicio": "Hora de inicio no válida. Usa 9 o 9:30.",
    "error.duracion": "Duración no válida. Usa 8 o 8:30.",
    "error.hito": "Hito no válido: «{valor}». Usa 25 para % o 0:30 para tiempos.",
    "error.hito_vacio": "vacío",
    "error.imagen": "No encuentro la imagen de la celebración.",
    "error.emojis": "Escribe al menos un emoji propio.",

    # ---------------------------------------------------------------- bandeja
    "bandeja.cambiar_modo": "Cambiar modo",
    "bandeja.configurar": "Configurar",
    "bandeja.dado": "🎲 Otros colores para hoy",
    "bandeja.guardar_colores": "Guardar estos colores en favoritos",
    "bandeja.probar_celebracion": "Probar celebración",
    "bandeja.silenciar": "Silenciar avisos hoy",
    "bandeja.deshacer_descanso": "Deshacer descanso automático",
    "bandeja.terminar": "Terminar",

    # ---------------------------------------------------------------- tooltip
    "tooltip.trabajo": "Trabajo",
    "tooltip.descanso": "Descanso",
    "tooltip.base": "{modo}  ·  {trabajado} / {objetivo}",
    "tooltip.con_descanso": "  ·  descanso {descanso}",
    "tooltip.de_mas": "  ·  +{tiempo} de más",
    "tooltip.quedan": "  ·  quedan {restante} (salida {salida})",
    "tooltip.silencio": "  ·  avisos en silencio",

    # -------------------------------------------------------- resumen y avisos
    "resumen.completada": "Jornada completada",
    "resumen.trabajado": "Has trabajado {trabajado}",
    "resumen.descanso": "  ·  descanso {descanso}",
    "aviso.empezada": (
        "Jornada empezada a las {hora}. Si no es correcto, cámbialo en Configurar, "
        "en el icono de la bandeja."
    ),
    "aviso.sin_inicio_windows": "No he podido cambiar el inicio con Windows.",
    "aviso.favorito": "Guardado en favoritos 🎨",
    "aviso.prueba": "Así se verán los avisos 👋",
    "aviso.descanso_contado": (
        "He contado {tiempo} como descanso. Si no lo era, deshazlo desde la bandeja."
    ),
    "aviso.descanso_deshecho": "Descanso automático deshecho: ese rato cuenta como trabajo.",
    "aviso.silencio_si": "Avisos en silencio hasta mañana.",
    "aviso.silencio_no": "Avisos activados de nuevo.",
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
