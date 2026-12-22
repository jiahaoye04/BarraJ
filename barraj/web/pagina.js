"use strict";
/* La página solo guarda lo que se elige en F y lo enseña. Validar, calcular y
   hablar con la barra es cosa de Python (ventana.py y formulario.py). */

const D = JSON.parse(document.getElementById("datos").textContent);
const O = D.opciones, F = D.formulario, C = F.cfg, G = F.gastos;
let aspecto = D.aspecto, temas = D.temas, calculo = null, tocado = false;

const $ = (s) => document.querySelector(s);
const api = () => window.pywebview.api;
const igual = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const copia = (x) => JSON.parse(JSON.stringify(x));

function t(clave, datos) {
  const texto = O.textos[clave] ?? clave;
  return datos ? texto.replace(/\{(\w+)\}/g, (todo, k) => datos[k] ?? todo) : texto;
}

/* Crea un elemento. Los textos van como nodos, nunca como HTML. */
function h(etiqueta, props = {}, ...hijos) {
  const e = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(props)) {
    if (k === "style") for (const [p, x] of Object.entries(v)) e.style.setProperty(p, x);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && !k.startsWith("aria")) e[k] = v;
    else if (v != null) e.setAttribute(k, v);
  }
  e.append(...hijos.flat(Infinity).filter((x) => x != null && x !== false));
  return e;
}

/* ---------------------------------------------------------------- cambios */
let refrescos = [];                       // lo que hay que repasar en la página tras un cambio
const alRefrescar = (f) => { refrescos.push(f); f(); };
const refrescar = () => refrescos.forEach((f) => f());

/* Trozo que se repinta entero: los repasos de lo que había antes se tiran. */
function zona() {
  let propios = [];
  refrescos.push(() => propios.forEach((f) => f()));
  return (pintar) => {
    const deLaPagina = refrescos;
    refrescos = [];
    pintar();
    propios = refrescos;
    refrescos = deLaPagina;
  };
}

let temporizador = 0, pidiendo = false, pendiente = false;
function cambio() {
  tocado = true;
  ponerError("");
  refrescar();
  clearTimeout(temporizador);
  temporizador = setTimeout(previsualizar, 60);
}

/* Una petición cada vez: si cambia algo mientras tanto, se pide otra al volver. */
async function previsualizar() {
  if (pidiendo) { pendiente = true; return; }
  pidiendo = true;
  try {
    do {
      pendiente = false;
      aplicar(await api().cambiar(F));
    } while (pendiente);
  } finally { pidiendo = false; }
}

function aplicar(a) {
  aspecto = a;
  const raiz = document.documentElement.style;
  for (const [k, v] of Object.entries(a.tokens)) raiz.setProperty("--" + k, v);
  raiz.setProperty("--base", a.base === "oscuro" ? "dark" : "light");
  const m = $("#muestra");
  m.style.setProperty("--m_fondo", a.barra.fondo);
  m.style.height = C.altura + "px";
  for (const modo of ["trabajo", "descanso"]) {
    const capa = m.querySelector("." + modo);
    capa.classList.toggle("movimiento", a.barra[modo].tipo === "movimiento");
    capa.style.setProperty("--tira", `linear-gradient(90deg, ${a.barra[modo].tira.join(",")})`);
  }
  refrescar();
}

/* La barra de muestra, en el borde de abajo, imita el brillo y los saltos. */
function latir() {
  const m = $("#muestra"), salta = C.saltos && C.brillo_modo !== "continuo";
  if (!C.brillo) { m.classList.remove("brilla"); return void setTimeout(latir, 1000); }
  m.classList.add("brilla");
  const espera = salta ? Math.min(C.preaviso_s, 2) * 1000 + 400 : 600;
  if (salta) m.style.setProperty("--m_punta", "70%");
  setTimeout(() => {
    m.style.setProperty("--m_punta", "78%");
    setTimeout(() => m.classList.remove("brilla"), 550);
  }, espera);
  setTimeout(() => { if (salta) m.style.setProperty("--m_punta", "70%"); setTimeout(latir, 900); }, espera + 2200);
}

/* -------------------------------------------------------------- controles */
const interruptor = (o, k, nombre) => {
  const b = h("button", {
    className: "interruptor", role: "switch", "aria-label": nombre,
    onclick: () => { o[k] = !o[k]; cambio(); },
  });
  alRefrescar(() => b.setAttribute("aria-checked", !!o[k]));
  return b;
};

const numero = (o, k, min, max, nombre, unidad) => {
  const i = h("input", {
    type: "number", min, max, value: o[k], "aria-label": nombre,
    oninput: () => { const v = parseInt(i.value, 10); if (v >= min && v <= max) { o[k] = v; cambio(); } },
    onblur: () => {
      const v = parseInt(i.value, 10);
      if (!isNaN(v) && v !== o[k]) { o[k] = Math.max(min, Math.min(max, v)); cambio(); }
      i.value = o[k];
    },
  });
  alRefrescar(() => { if (document.activeElement !== i) i.value = o[k]; });
  return unidad ? h("label", { className: "control" }, i, unidad) : i;
};

const texto = (o, k, props = {}) => {
  const i = h("input", {
    type: "text", value: o[k], spellcheck: false, autocomplete: "off", ...props,
    oninput: () => { o[k] = i.value; i.classList.remove("mal"); cambio(); },
  });
  return i;
};

const deslizador = (o, k, min, max, nombre, formato) => {
  const s = h("output"), i = h("input", {
    type: "range", min, max, value: o[k], "aria-label": nombre,
    oninput: () => { o[k] = +i.value; cambio(); },
  });
  alRefrescar(() => { i.value = o[k]; s.textContent = formato(o[k]); });
  return h("div", { className: "control" }, i, s);
};

const desplegable = (o, k, opciones, nombre) => {
  const s = h("select", { "aria-label": nombre, onchange: () => { o[k] = s.value; cambio(); } },
    opciones.map(([v, txt]) => h("option", { value: v }, txt)));
  alRefrescar(() => { s.value = o[k]; });
  return s;
};

/* Grupo de opciones con una sola elegida; las flechas pasan de una a otra. */
function grupo(elemento, botones, leer, poner) {
  elemento.setAttribute("role", "radiogroup");
  botones.forEach(([b, v]) => {
    b.setAttribute("role", "radio");
    b.addEventListener("click", () => { poner(v); cambio(); });
  });
  elemento.addEventListener("keydown", (e) => {
    const paso = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    const vivos = botones.filter(([b]) => !b.disabled);
    const i = vivos.findIndex(([b]) => b === document.activeElement);
    if (!paso || i < 0) return;
    e.preventDefault();
    const [b, v] = vivos[(i + paso + vivos.length) % vivos.length];
    poner(v); cambio(); b.focus();
  });
  alRefrescar(() => {
    const actual = leer();
    const hay = botones.some(([, v]) => v === actual);
    botones.forEach(([b, v], i) => {
      b.setAttribute("aria-checked", v === actual);
      b.tabIndex = v === actual || (!hay && !i) ? 0 : -1;
    });
  });
  return elemento;
}

const segmentos = (o, k, opciones, nombre, alPoner) => {
  const bs = opciones.map(([v, txt]) => [h("button", {}, txt), v]);
  return grupo(h("div", { className: "segmentos", "aria-label": nombre }, bs.map(([b]) => b)), bs,
    () => o[k], (v) => { o[k] = v; alPoner?.(v); });
};

/* Opciones a lo ancho, con explicación. `extra` sale debajo de la elegida. */
const opciones = (o, k, lista, nombre) => {
  const bs = lista.map((x) => [h("button", { className: "opcion" },
    h("span", {}, h("span", {}, x.titulo), x.pista && h("div", { className: "pista" }, x.pista))), x.valor]);
  const hijos = lista.flatMap((x, i) => {
    if (x.activa) alRefrescar(() => { bs[i][0].disabled = !x.activa(); });
    if (!x.extra) return [bs[i][0]];
    return [bs[i][0], ...[x.extra].flat().map((e) => { mostrarSi(e, () => o[k] === x.valor); return e; })];
  });
  return grupo(h("div", { className: "tarjeta", "aria-label": nombre }, hijos), bs,
    () => o[k], (v) => { o[k] = v; });
};

const color = (leer, poner, nombre) => {
  const i = h("input", { type: "color", "aria-label": nombre, oninput: () => { poner(i.value); cambio(); } });
  alRefrescar(() => { if (document.activeElement !== i || i.value !== leer()) i.value = leer(); });
  return h("span", { className: "color" }, i);
};

const boton = (txt, onclick, clase = "") => h("button", { className: "boton " + clase, onclick }, txt);
const icono = (codigo) => h("span", { className: "icono", "aria-hidden": "true" }, String.fromCharCode(codigo));
const quitar = (onclick, nombre) => h("button", { className: "boton fino", title: nombre, "aria-label": nombre, onclick }, icono(0xE711));

const mostrarSi = (e, condicion) => { alRefrescar(() => { e.hidden = !condicion(); }); return e; };
const fila = (titulo, pista, ...controles) => h("div", { className: "fila" },
  h("div", { className: "texto" }, titulo, pista && h("div", { className: "pista" }, pista)),
  h("div", { className: "control" }, controles));
const sub = (...x) => { const f = fila(...x); f.classList.add("sub"); return f; };
const bloque = (...x) => h("div", { className: "bloque" }, x);
const tarjeta = (...x) => h("div", { className: "tarjeta" }, x);
const seccion = (titulo, ...x) => [h("h2", {}, titulo), ...x];
const nota = (txt) => h("div", { className: "pista nota" }, txt);
const activo = (o, k, titulo, pista) => fila(titulo, pista, interruptor(o, k, titulo));
const pares = (valores, prefijo) => valores.map((v) => [v, t(prefijo + v)]);

/* ---------------------------------------------------------------- General */
/* Las horas de hoy siguen al horario mientras no se escriban a mano; borrarlas vuelve a él. */
function campoHoy() {
  const hoy = {
    get valor() { return F.duracion; },
    set valor(v) { F.duracion = v; F.solo_hoy = v.trim() !== ""; },
  };
  const i = texto(hoy, "valor", { className: "corto", "data-campo": "duracion", "aria-label": t("general.duracion"), onblur: () => refrescar() });
  alRefrescar(() => { if (!F.solo_hoy && document.activeElement !== i) i.value = F.duracion = aspecto.duracion_hoy; });
  return i;
}

function listaFechas() {
  const filas = h("div", { className: "fechas" });
  const pintar = () => filas.replaceChildren(...F.excepciones.map((x, i) => h("div", { className: "control" },
    texto(x, "fecha", { className: "corto", placeholder: "24/12", "data-campo": "fecha-" + i, "aria-label": t("general.excepcion_fecha") }), "→",
    texto(x, "horas", { className: "corto", placeholder: t("general.excepcion_festivo"), "data-campo": "horas-" + i, "aria-label": t("general.excepcion_horas") }),
    quitar(() => { F.excepciones.splice(i, 1); pintar(); cambio(); }, t("general.excepcion_quitar")))));
  pintar();
  return bloque(t("general.excepciones"), h("div", { className: "pista" }, t("general.excepciones_pista")), filas,
    boton(t("general.excepcion_anadir"), () => { F.excepciones.push({ fecha: "", horas: "" }); pintar(); cambio(); filas.lastChild.querySelector("input").focus(); }));
}

function paginaGeneral() {
  const dias = F.horario.map((_, i) => texto(F.horario, i, { "data-campo": "horario-" + i, placeholder: "—" }));
  const semana = h("div", { className: "dias" }, dias.map((d, i) => h("label", {}, t("dia." + i), d)));
  const copiarLunes = () => { for (let i = 1; i < 5; i++) { F.horario[i] = dias[i].value = dias[0].value; dias[i].classList.remove("mal"); } cambio(); };
  return [
    ...(!D.empezar ? [] : seccion(t("general.hoy"), tarjeta(
      fila(t("general.inicio"), D.margen ? t("general.inicio_margen", D) : t("general.inicio_pista"), texto(F, "inicio", { className: "corto", "data-campo": "inicio", "aria-label": t("general.inicio") })),
      fila(t("general.duracion"), t("general.duracion_pista"), campoHoy())))),
    ...seccion(t("general.horario"), tarjeta(
      bloque(t("general.horario_dias"), h("div", { className: "pista", style: { "margin-bottom": "9px" } }, t("general.horario_pista")),
        semana, h("div", { className: "botones", style: { "margin-top": "10px" } }, boton(t("general.copiar_lunes"), copiarLunes))),
      listaFechas())),
    ...seccion(t("general.avance"), tarjeta(
      fila(t("general.ritmo"), t("general.ritmo_pista"), segmentos(C, "progreso", [["real", t("general.avance_real")], ["curva", t("general.avance_curva")]], t("general.ritmo"))),
      mostrarSi(sub(t("general.intensidad"), t("general.intensidad_pista"), segmentos(C, "curva", [[null, t("curva.auto")], ...pares(O.curvas, "curva.")], t("general.intensidad"))), () => C.progreso === "curva"))),
    ...seccion(t("general.completar"), tarjeta(
      fila(t("general.tras_celebrar"), null, segmentos(C, "al_completar", [["cerrar", t("general.completar_cerrar")], ["extra", t("general.completar_extra")]], t("general.completar"))),
      mostrarSi(sub(t("general.color_extra"), null, color(() => C.color_extra, (v) => { C.color_extra = v; }, t("general.color_extra"))), () => C.al_completar === "extra"))),
    ...seccion(t("general.inactividad"), tarjeta(
      activo(C, "inactividad", t("general.descanso_auto"), t("general.descanso_auto_pista")),
      mostrarSi(sub(t("general.descanso_auto_tras"), null, numero(C, "inactividad_min", 1, 240, t("general.descanso_auto_tras"), t("comun.min"))), () => C.inactividad))),
    ...seccion(t("general.arranque"), tarjeta(
      activo(F, "con_windows", t("general.con_windows"), t("general.arranque_pista")),
      mostrarSi(activo(C, "empezar_sola", t("general.empezar_sola"), t("general.empezar_sola_pista")), () => F.con_windows),
      fila(t("general.margen"), t("general.margen_pista"), numero(C, "margen_min", 0, O.margen_max, t("general.margen"), t("comun.min"))))),
  ];
}

/* ------------------------------------------------------------------ Barra */
/* Tocar un color a mano convierte los del azar en los configurados. */
function pasarAFijo() {
  if (F.azar) for (const modo of ["trabajo", "descanso"]) C["estilo_" + modo] = copia(aspecto.estilos[modo]);
  F.azar = null;
  C.origen_color = "fijo";
}

const coloresDe = (modo) => F.azar?.[modo] ?? C["estilo_" + modo].colores;

function ponerColores(nuevos) {
  pasarAFijo();
  for (const [modo, colores] of Object.entries(nuevos)) {
    const estilo = C["estilo_" + modo];
    estilo.colores = [...colores];
    delete estilo.reparto;                  // era de los colores del azar
    if (estilo.tipo === "plano") estilo.tipo = "degradado";
  }
  cambio();
}

async function tirarDado() {
  F.azar = await api().dado(F);
  cambio();
}

function tarjetaColor(modo) {
  const estilo = { get tipo() { return F.azar ? aspecto.estilos[modo].tipo : C["estilo_" + modo].tipo; }, set tipo(v) { C["estilo_" + modo].tipo = v; } };
  const [min, max] = O.colores, fichas = h("div", { className: "botones" }), repintar = zona();
  let pintados = -1;
  const cambiarNumero = (n) => {
    pasarAFijo();
    const c = C["estilo_" + modo].colores;
    delete C["estilo_" + modo].reparto;     // era para el número de colores que había
    if (n > 0 && c.length < max) c.push(c[0]); else if (n < 0 && c.length > min) c.pop();
    cambio();
  };
  const menos = boton(t("barra.quitar_color"), () => cambiarNumero(-1), "fino");
  const mas = boton(t("barra.anadir_color"), () => cambiarNumero(1), "fino");
  alRefrescar(() => {
    const total = coloresDe(modo).length, plano = !F.azar && C["estilo_" + modo].tipo === "plano";
    const n = plano ? 1 : total;
    if (n !== pintados) {
      pintados = n;
      repintar(() => fichas.replaceChildren(...Array.from({ length: n }, (_, i) => color(() => coloresDe(modo)[i] ?? "#000000",
        (v) => { pasarAFijo(); C["estilo_" + modo].colores[i] = v; }, t("barra.color_n", { n: i + 1 }))), menos, mas));
    }
    menos.hidden = mas.hidden = plano;
    menos.disabled = n <= min; mas.disabled = n >= max;
  });
  return tarjeta(
    fila(t("barra.estilo"), null, segmentos(estilo, "tipo", pares(O.estilos, "estilo."), t("barra.estilo"))),
    fila(t("barra.colores"), null, fichas),
    fila(t("barra.paleta"), null, h("div", { className: "paletas" }, Object.entries(O.paletas).map(([id, c]) => h("button", {
      title: t("paleta." + id), "aria-label": t("paleta." + id), style: { background: `linear-gradient(90deg in oklch, ${c.join(",")})` },
      onclick: () => ponerColores({ [modo]: c }),
    })))));
}

function paginaBarra() {
  const conSaltos = () => C.brillo && C.saltos && C.brillo_modo !== "continuo";
  const guardar = boton(t("barra.guardar_favorito"), () => { C.favoritos = [...C.favoritos, F.azar.receta].slice(-O.favoritos_max); cambio(); });
  const borrar = boton(t("barra.quitar_favorito"), () => { C.favoritos.pop(); if (!C.favoritos.length && C.origen_color === "favoritos") C.origen_color = "aleatorio"; cambio(); });
  const cuantos = h("span", { className: "pista" });
  const origen = segmentos(C, "origen_color", pares(O.origenes, "origen."), t("barra.origen"), (v) => { F.azar = null; if (v !== "fijo") tirarDado(); });
  alRefrescar(() => {
    guardar.disabled = !F.azar || C.favoritos.some((r) => igual(r, F.azar.receta));
    borrar.disabled = !C.favoritos.length;
    origen.children[O.origenes.indexOf("favoritos")].disabled = !C.favoritos.length;
    cuantos.textContent = t("barra.favoritos", { n: C.favoritos.length });
    if (C.visibilidad === "salto" && !conSaltos()) C.visibilidad = "auto";
  });
  return [
    ...seccion(t("barra.visibilidad"), opciones(C, "visibilidad", [
      { valor: "siempre", titulo: t("barra.vis_siempre") },
      { valor: "auto", titulo: t("barra.vis_auto"), pista: t("barra.vis_auto_pista") },
      { valor: "asomar", titulo: t("barra.vis_asomar"), pista: t("barra.vis_asomar_pista"), extra: [
        sub(t("barra.vis_asomar_cada"), null, numero(C, "asomar_cada_min", 1, 240, t("barra.vis_asomar_cada"), t("comun.min"))),
        sub(t("barra.vis_asomar_durante"), null, numero(C, "asomar_seg", 1, 120, t("barra.vis_asomar_durante"), t("comun.s")))] },
      { valor: "salto", titulo: t("barra.vis_salto"), pista: t("barra.vis_salto_pista"), activa: conSaltos },
    ], t("barra.visibilidad"))),
    ...seccion(t("barra.tamano"), tarjeta(
      fila(t("barra.altura"), t("barra.altura_pista"), deslizador(C, "altura", ...O.altura, t("barra.altura"), (v) => v + " " + t("comun.px"))),
      activo(C, "marcas_hora", t("barra.marcas")))),
    ...seccion(t("barra.origen"), tarjeta(
      fila(t("barra.origen_cuales"), null, origen),
      bloque(h("div", { className: "botones" }, boton(t("barra.dado"), tirarDado), guardar, borrar, cuantos))), nota(t("barra.origen_pista"))),
    ...seccion(t("barra.color_trabajo"), tarjetaColor("trabajo")),
    ...seccion(t("barra.color_descanso"), tarjetaColor("descanso")),
    h("div", { className: "nota" }, boton(t("barra.restaurar"), () => {
      F.azar = null; C.origen_color = "fijo"; Object.assign(C, copia(O.fabrica)); cambio();
    })),
  ];
}

/* -------------------------------------------------------------- Monitores */
function paginaMonitores() {
  const conectados = D.monitores.filter((m) => m.limites), fichas = conectados.map((m) => m.ficha);
  const principal = conectados.find((m) => m.limites[0] === 0 && m.limites[1] === 0) ?? conectados[0];
  const cadena = () => (C.monitores_cadena.length ? C.monitores_cadena : fichas);
  const pulsar = (m) => {
    if (C.monitor_modo === "fijo") C.monitor_fijo = m === principal ? null : m.ficha;
    else {
      const lista = cadena(), sin = lista.filter((f) => !igual(f, m.ficha));
      const nueva = sin.length < lista.length ? sin : [...lista, m.ficha];
      if (!nueva.length) return;
      C.monitores_cadena = igual(nueva, fichas) ? [] : nueva;
    }
    cambio();
  };
  const xs = conectados.flatMap((m) => [m.limites[0], m.limites[2]]), ys = conectados.flatMap((m) => [m.limites[1], m.limites[3]]);
  const x0 = Math.min(...xs), y0 = Math.min(...ys), ancho = Math.max(...xs) - x0, alto = Math.max(...ys) - y0;
  const k = Math.min(560 / ancho, 230 / alto);
  const botones = conectados.map((m) => h("button", {
    title: m.nombre, "aria-label": m.nombre, onclick: () => pulsar(m),
    style: { left: (m.limites[0] - x0) * k + "px", top: (m.limites[1] - y0) * k + "px", width: (m.limites[2] - m.limites[0]) * k - 4 + "px", height: (m.limites[3] - m.limites[1]) * k - 4 + "px" },
  }, m.numero, h("small", {}, `${m.ficha.ancho} × ${m.ficha.alto}`)));
  const ausentes = h("div", { className: "pista" }), instrucciones = h("div", { className: "pista" });
  alRefrescar(() => {
    const modo = C.monitor_modo, lista = cadena(), vivos = lista.filter((f) => fichas.some((x) => igual(x, f)));
    botones.forEach((b, i) => {
      const m = conectados[i], orden = vivos.findIndex((f) => igual(f, m.ficha));
      const elegido = modo === "cadena" ? orden >= 0 : modo === "fijo" && (C.monitor_fijo ? igual(C.monitor_fijo, m.ficha) : m === principal);
      b.setAttribute("aria-pressed", elegido);
      b.disabled = modo === "raton";
      b.classList.toggle("con_parte", modo === "cadena" && elegido);
      b.dataset.parte = modo === "cadena" && elegido ? t("monitores.parte", { desde: Math.round(100 * orden / vivos.length), hasta: Math.round(100 * (orden + 1) / vivos.length) }) : "";
    });
    const elegidas = modo === "cadena" ? lista : modo === "fijo" && C.monitor_fijo ? [C.monitor_fijo] : [];
    const faltan = D.monitores.filter((m) => !m.limites && elegidas.some((f) => igual(f, m.ficha)));
    ausentes.textContent = faltan.map((m) => m.nombre).join(" · ");
    instrucciones.textContent = modo === "fijo" ? t("monitores.elige_fijo") : modo === "cadena" ? t("monitores.elige_cadena") : t("monitores.elige_raton");
  });
  return [
    ...seccion(t("monitores.donde"), opciones(C, "monitor_modo", O.modos_monitor.map((m) => ({
      valor: m, titulo: t("monitor_modo." + m), pista: t("monitor_pista." + m),
    })), t("monitores.donde"))),
    ...seccion(t("monitores.tus_monitores"), tarjeta(bloque(instrucciones,
      h("div", { className: "mapa", style: { width: ancho * k + "px", height: alto * k + "px" } }, botones), ausentes)),
    nota(t("monitores.pista"))),
  ];
}

/* ----------------------------------------------------------------- Avisos */
function paginaAvisos() {
  const lista = h("div");
  const pintar = () => lista.replaceChildren(...C.hitos.map((hito, i) => {
    const tipo = h("select", { "aria-label": t("avisos.col_tipo"), onchange: () => { hito.tipo = tipo.value; cambio(); } },
      pares(O.tipos_hito, "hito.").map(([v, x]) => h("option", { value: v, selected: v === hito.tipo }, x)));
    return h("div", { className: "hito" }, tipo,
      texto(hito, "valor", { className: "corto", placeholder: hito.tipo === "porcentaje" ? "25" : "0:30", "data-campo": "hito-" + i, "aria-label": t("avisos.col_valor") }),
      texto(hito, "mensaje", { className: "largo", placeholder: t("avisos.col_mensaje"), "aria-label": t("avisos.col_mensaje") }),
      quitar(() => { C.hitos.splice(i, 1); pintar(); cambio(); }, t("avisos.quitar")));
  }));
  pintar();
  const duracion = { get fija() { return C.aviso_segundos > 0; }, set fija(v) { C.aviso_segundos = v ? 6 : 0; } };
  const burbuja = h("div", { className: "burbuja" }, t("aviso.prueba"));
  alRefrescar(() => {
    const b = aspecto.burbuja;
    Object.assign(burbuja.style, { background: b.burbuja_fondo, color: b.burbuja_texto, borderColor: b.burbuja_borde });
  });
  return [
    ...seccion(t("avisos.hitos"), tarjeta(
      activo(C, "avisos", t("avisos.mostrar_hitos"), t("avisos.valor_pista")),
      mostrarSi(h("div", { className: "bloque", style: { padding: "0 0 12px" } }, lista,
        h("div", { className: "botones", style: { padding: "8px 16px 0" } },
          boton(t("avisos.anadir"), () => { C.hitos.push({ tipo: "porcentaje", valor: "", mensaje: "" }); pintar(); lista.lastChild.querySelector("input").focus(); }),
          boton(t("avisos.por_defecto"), () => { C.hitos = copia(O.hitos); pintar(); cambio(); }))), () => C.avisos)),
    nota(t("avisos.frases_pista"))),
    ...seccion(t("avisos.donde"), tarjeta(
      fila(t("avisos.mostrar"), null, segmentos(C, "aviso_posicion", pares(O.posiciones, "posicion."), t("avisos.mostrar"))),
      fila(t("avisos.duracion"), t("avisos.duracion_pista"),
        mostrarSi(numero(C, "aviso_segundos", 2, 60, t("avisos.duracion"), t("comun.s")), () => C.aviso_segundos > 0),
        segmentos(duracion, "fija", [[false, t("avisos.duracion_auto")], [true, t("avisos.duracion_fija")]], t("avisos.duracion"))),
      fila(t("avisos.color"), null,
        mostrarSi(color(() => C.burbuja_fondo, (v) => { C.burbuja_fondo = v; }, t("avisos.color")), () => C.burbuja_color === "propio"),
        segmentos(C, "burbuja_color", pares(O.burbujas, "burbuja."), t("avisos.color"))),
      fila(burbuja, null, boton(t("avisos.probar"), () => api().probar(F, "aviso")))),
    nota(t("avisos.cerrar_pista"))),
    ...seccion(t("avisos.comportamiento"), tarjeta(
      activo(C, "no_molestar", t("avisos.no_molestar"), t("avisos.no_molestar_pista")),
      activo(C, "escritorio_remoto", t("avisos.escritorio_remoto"), t("avisos.escritorio_remoto_pista")),
      activo(C, "descanso_largo", t("avisos.descanso_largo")),
      mostrarSi(sub(t("avisos.descanso_largo_tras"), null, numero(C, "descanso_largo_min", 1, 480, t("avisos.descanso_largo_tras"), t("comun.min"))), () => C.descanso_largo),
      mostrarSi(bloque(texto(C, "descanso_largo_msg", { className: "largo", "aria-label": t("avisos.col_mensaje") }), nota(t("avisos.descanso_largo_pista"))), () => C.descanso_largo))),
  ];
}

/* ---------------------------------------------------------- Recordatorios */
let proximos = {}, turnoProximos = 0;
async function verProximos() {
  const mio = ++turnoProximos, r = await api().proximos(F.agenda);
  if (mio === turnoProximos) { proximos = r; refrescar(); }
}

function diasSueltos(r) {
  const grupoDias = h("div", { className: "segmentos", role: "group", "aria-label": t("recordatorios.dias"), "data-campo": "dias-" + r.id, tabIndex: -1 },
    F.horario.map((_, d) => {
      const b = h("button", { onclick: () => { r.dias = r.dias.includes(d) ? r.dias.filter((x) => x !== d) : [...r.dias, d].sort(); cambio(); } }, t("dia." + d));
      alRefrescar(() => b.setAttribute("aria-pressed", r.dias.includes(d)));
      return b;
    }));
  return mostrarSi(grupoDias, () => r.repite === "dias");
}

function paginaRecordatorios() {
  const A = F.agenda, caja = h("div"), repintar = zona();
  const pintar = () => repintar(() => {
    caja.replaceChildren(...(A.recordatorios.length ? A.recordatorios.map((r, i) => h("div", { className: "partida" },
      h("div", { className: "linea" },
        interruptor(r, "activo", t("recordatorios.activo")),
        texto(r, "nombre", { className: "nombre", placeholder: t("recordatorios.nombre_ejemplo"), maxLength: 60, "data-campo": "nombre-" + r.id, "aria-label": t("recordatorios.nombre") }),
        texto(r, "hora", { className: "corto", placeholder: "13:00", "data-campo": "hora-" + r.id, "aria-label": t("recordatorios.hora") }),
        texto(r, "antelaciones", { className: "corto", placeholder: "0", "data-campo": "antelaciones-" + r.id, "aria-label": t("recordatorios.antelaciones"), title: t("recordatorios.antelaciones") }),
        t("recordatorios.min_antes"),
        quitar(() => { A.recordatorios.splice(i, 1); pintar(); cambio(); }, t("recordatorios.quitar"))),
      h("div", { className: "linea cuando" },
        desplegable(r, "repite", pares(O.repeticiones, "repite."), t("recordatorios.repite")),
        mostrarSi(texto(r, "fecha", { className: "corto", placeholder: "24/12", "data-campo": "fecha-" + r.id, "aria-label": t("recordatorios.fecha") }), () => r.repite === "una"),
        diasSueltos(r), h("span", { className: "pista" }, dato(() => proximos[r.id]))))) : [h("div", { className: "vacio" }, t("recordatorios.vacio"))]));
  });
  pintar();
  let antes = JSON.stringify(A), espera = 0;
  alRefrescar(() => {
    const ahora = JSON.stringify(A);
    if (ahora !== antes) { antes = ahora; clearTimeout(espera); espera = setTimeout(verProximos, 150); }
  });
  verProximos();
  return [
    h("div", { className: "pista", style: { "margin-bottom": "12px" } }, t("recordatorios.pista")),
    tarjeta(caja, bloque(boton(t("recordatorios.anadir"), () => {
      const [, mes, dia] = D.calendario.split("-").map(Number);
      A.recordatorios.push({
        id: crypto.getRandomValues(new Uint32Array(2)).join(""), nombre: "", hora: "", antelaciones: O.antelaciones,
        repite: "una", fecha: `${dia}/${mes}`, dias: [], activo: true,
      });
      pintar(); cambio();
      caja.lastChild.querySelector("input").focus();
    }))),
    nota(t("recordatorios.antelaciones_pista")),
    ...seccion(t("recordatorios.en_la_barra"), tarjeta(activo(A, "marcas", t("recordatorios.marcas"), t("recordatorios.marcas_pista")))),
  ];
}

/* ------------------------------------------------------------ Celebración */
function paginaCelebracion() {
  const ruta = texto(C, "imagen_ruta", { className: "largo", "data-campo": "imagen", "aria-label": t("celebracion.imagen") });
  const extras = {
    emojis_propios: bloque(texto(C, "emojis_propios", { className: "largo", "data-campo": "emojis", "aria-label": t("celebracion.emojis_propios") })),
    imagen: bloque(h("div", { className: "botones", style: { "flex-wrap": "nowrap" } }, ruta, boton(t("celebracion.examinar"), async () => {
      const elegida = await api().elegir_imagen();
      if (elegida) { C.imagen_ruta = ruta.value = elegida; cambio(); }
    }))),
  };
  return [
    ...seccion(t("celebracion.estilo"), opciones(C, "celebracion", O.celebraciones.map((v) => ({
      valor: v, titulo: t("celebracion." + v), pista: O.textos["celebracion_pista." + v], extra: extras[v],
    })), t("celebracion.estilo"))),
    mostrarSi(h("div", {}, ...seccion(t("celebracion.detalles"), tarjeta(
      mostrarSi(fila(t("celebracion.mensaje"), null, texto(C, "texto_celebracion", { "aria-label": t("celebracion.mensaje"), size: 34 })), () => ["texto", "minimalista"].includes(C.celebracion)),
      fila(t("celebracion.duracion"), null, numero(C, "segundos_celebracion", 2, 60, t("celebracion.duracion"), t("comun.s"))),
      bloque(boton(t("celebracion.probar"), () => api().probar(F, "celebracion")))))), () => C.celebracion !== "ninguna"),
  ];
}

/* ------------------------------------------------------------- Apariencia */
function paginaApariencia() {
  const bs = O.temas_app.map((v) => [h("button", {}, h("span", { className: "vista" }, h("b"), h("s"), h("i")), t("tema_app." + v)), v]);
  const galeria = grupo(h("div", { className: "temas", "aria-label": t("apariencia.tema_app") }, bs.map(([b]) => b)), bs, () => C.tema_app, (v) => { C.tema_app = v; });
  alRefrescar(() => bs.forEach(([b, v]) => {
    const c = temas[v], vista = b.querySelector(".vista");
    Object.assign(vista.style, { background: c.fondo, borderColor: c.borde });
    vista.querySelectorAll("b, s").forEach((x) => { x.style.background = c.texto; });
    vista.querySelector("i").style.background = c.acento;
  }));
  const crear = async (desde, valor) => {
    const semillas = await api().crear_tema(F, desde, valor ?? "");
    if (!semillas) return;
    C.tema_propio = semillas; C.tema_app = "propio";
    temas = await api().temas(F);
    cambio();
  };
  const rango = (a, b, max, unidad) => [numero(C, a, 1, max, t("apariencia.desde")), t("apariencia.a"), numero(C, b, 1, max, t("apariencia.hasta")), unidad];
  const puedeSaltar = () => C.brillo && C.brillo_modo !== "continuo";
  return [
    ...seccion(t("apariencia.tema_app"), tarjeta(galeria,
      fila(t("apariencia.crear_tema"), t("apariencia.crear_tema_pista"),
        color(() => C.tema_propio.acento, (v) => { C.tema_propio.acento = v; crear("color", v); }, t("apariencia.desde_color")),
        boton(t("apariencia.desde_windows"), () => crear("windows")), boton(t("apariencia.sorprendeme"), () => crear("azar"))),
      fila(t("apariencia.usar_paleta"), t("apariencia.usar_paleta_pista"), boton(t("apariencia.usar"), async () => ponerColores(await api().colores_tema(F)))))),
    ...seccion(t("apariencia.tema_barra"), tarjeta(
      fila(t("apariencia.fondo_barra"), null, desplegable(C, "tema_barra", pares(O.temas_barra, "tema_barra."), t("apariencia.tema_barra"))),
      fila(t("apariencia.atenuacion"), t("apariencia.atenuacion_pista"), deslizador(C, "atenuacion", 0, 40, t("apariencia.atenuacion"), (v) => t("comun.porcentaje", { valor: v }))))),
    ...seccion(t("apariencia.brillo"), tarjeta(
      activo(C, "brillo", t("apariencia.brillo_activo"), t("apariencia.brillo_activo_pista")),
      mostrarSi(fila(t("apariencia.cada"), t("apariencia.rango_pista"), segmentos(C, "brillo_modo", pares(O.modos_brillo, "brillo_modo."), t("apariencia.cada"))), () => C.brillo),
      mostrarSi(sub(t("apariencia.intervalo"), null, rango("brillo_px_min", "brillo_px_max", 2000, t("unidad.pixeles"))), () => C.brillo && C.brillo_modo === "pixeles"),
      mostrarSi(sub(t("apariencia.intervalo"), null, rango("brillo_min_min", "brillo_min_max", 240, t("unidad.minutos"))), () => C.brillo && C.brillo_modo === "minutos"),
      mostrarSi(activo(C, "saltos", t("apariencia.saltos"), t("apariencia.saltos_pista")), puedeSaltar),
      mostrarSi(sub(t("apariencia.preaviso"), t("apariencia.preaviso_pista"), numero(C, "preaviso_s", 0, 5, t("apariencia.preaviso"), t("comun.s"))), () => puedeSaltar() && C.saltos),
      mostrarSi(sub(t("apariencia.recta"), t("apariencia.recta_pista"), numero(C, "recta_final_min", 0, 120, t("apariencia.recta"), t("comun.min"))), () => puedeSaltar() && C.saltos))),
  ];
}

/* ------------------------------------------------------------- Mis gastos */
let turno = 0, temporizadorGastos = 0;
async function recalcular() {
  const mio = ++turno, r = await api().calcular(G, F.horario);
  if (mio === turno) { calculo = r; refrescar(); }
}
const cambioGastos = () => { clearTimeout(temporizadorGastos); temporizadorGastos = setTimeout(recalcular, 150); };

function progreso(fraccion) {
  const i = h("i"), p = h("div", { className: "progreso" }, i);
  alRefrescar(() => { i.style.transform = `scaleX(${Math.max(0, Math.min(1, fraccion() || 0))})`; });
  return p;
}

const dato = (leer, clase = "") => {
  const s = h("span", { className: clase });
  alRefrescar(() => { const v = leer() ?? ""; s.textContent = v; s.hidden = !v; });
  return s;
};

function listaPartidas(cual, importe, vacio, nueva, linea, detalle) {
  const caja = h("div"), repintar = zona();
  const pintar = () => repintar(() => {
    caja.replaceChildren(...(G[cual].length ? G[cual].map((p, i) => h("div", { className: "partida" },
      h("div", { className: "linea" },
        texto(p, "nombre", { placeholder: t("gastos.nombre"), maxLength: 60, "data-campo": "nombre-" + p.id, "aria-label": t("gastos.nombre") }),
        texto(p, importe, { className: "dinero", placeholder: "0,00", "data-campo": "importe-" + p.id, "aria-label": t("gastos.importe") }), "€",
        linea(p),
        quitar(() => { G[cual].splice(i, 1); pintar(); cambio(); }, t("gastos.quitar"))),
      h("div", { className: "detalle pista" }, detalle(p)))) : [h("div", { className: "vacio" }, vacio)]));
  });
  pintar();
  return tarjeta(caja, bloque(boton(nueva, () => {
    const id = crypto.getRandomValues(new Uint32Array(2)).join("");
    G[cual].push(cual === "gastos" ? { id, nombre: "", precio: "", periodicidad: "mensual" } : { id, nombre: "", importe: "", fecha: "" });
    pintar(); cambio();
    caja.lastChild.querySelector("input").focus();
  })));
}

/* Los próximos cinco años. Un <input type="month"> saldría en el idioma de Windows. */
function meses(elegido) {
  const [anio, mes] = D.hoy.split("-").map(Number);
  const lista = Array.from({ length: 60 }, (_, i) => `${anio + Math.floor((mes + i) / 12)}-${String((mes + i) % 12 + 1).padStart(2, "0")}`);
  if (elegido && !lista.includes(elegido)) lista.unshift(elegido);
  return [["", t("gastos.sin_fecha")], ...lista.map((f) => [f, t("gastos.mes", { mes: t("mes." + +f.slice(5)), anio: f.slice(0, 4) })])];
}

function paginaGastos() {
  const R = (k) => () => calculo?.resumen?.[k];
  const cifra = (k, txt) => h("div", { className: "cifra" }, h("b", {}, dato(R(k))), h("span", {}, txt));
  const ahora = h("div", { className: "ahora" }, dato(R("ahora")));
  const deficit = mostrarSi(h("div", { className: "alerta" }, dato(R("deficit"))), () => !!calculo?.resumen?.deficit);
  const P = (p, k) => calculo?.partidas?.[p.id]?.[k], M = (m, k) => calculo?.metas?.[m.id]?.[k];
  let antes = JSON.stringify(G);
  const cuerpo = mostrarSi(h("div", {},
    mostrarSi(h("div", { className: "tarjeta cuentas", style: { "margin-top": "14px" } },
      h("div", { className: "periodo" }, dato(R("periodo"))),
      h("div", { className: "cifras" }, cifra("ganado", t("gastos.ganado")), cifra("pagado", t("gastos.pagado_ya")), cifra("total", t("gastos.total")), cifra("sobra", dato(() => (calculo?.resumen?.deficit ? t("gastos.falta") : t("gastos.sobra"))))),
      progreso(R("fraccion")), ahora, deficit,
      h("div", { className: "pista", style: { "margin-top": "9px" } }, dato(() => calculo?.resumen && t("gastos.horas", calculo.resumen)))), () => !!calculo?.resumen),
    ...seccion(t("gastos.sueldo"), tarjeta(
      fila(t("gastos.sueldo_tipo"), null, segmentos(G.sueldo, "tipo", pares(O.sueldos, "sueldo."), t("gastos.sueldo_tipo"))),
      mostrarSi(fila(t("gastos.neto"), dato(() => calculo?.resumen && t("gastos.sale_a", calculo.resumen)), texto(G.sueldo, "neto", { className: "dinero", "data-campo": "neto", placeholder: "0,00", "aria-label": t("gastos.neto") }), "€"), () => G.sueldo.tipo === "periodo"),
      mostrarSi(fila(t("gastos.por_hora"), null, texto(G.sueldo, "por_hora", { className: "dinero", "data-campo": "por_hora", placeholder: "0,00", "aria-label": t("gastos.por_hora") }), "€"), () => G.sueldo.tipo === "hora"),
      bloque(t("gastos.horario"), h("div", { className: "pista", style: { "margin-bottom": "9px" } }, t("gastos.horario_pista")),
        h("div", { className: "dias fijos" }, F.horario.map((horas, i) => h("div", {}, t("dia." + i), h("b", {}, horas.trim() || "—")))),
        h("div", { className: "botones", style: { "margin-top": "10px" } }, boton(t("gastos.horario_cambiar"), () => { irA("general"); document.querySelector('[data-campo="horario-0"]').focus(); }))),
      fila(t("gastos.dia_inicio"), t("gastos.dia_inicio_pista"), numero(G, "dia_inicio", 1, 31, t("gastos.dia_inicio"))))),
    ...seccion(t("gastos.gastos"), listaPartidas("gastos", "precio", t("gastos.vacio"), t("gastos.anadir"),
      (p) => desplegable(p, "periodicidad", pares(O.periodicidades, "periodicidad."), t("gastos.periodicidad")),
      (p) => [mostrarSi(progreso(() => P(p, "fraccion")), () => P(p, "fraccion") > 0),
        dato(() => P(p, "tiempo") && (P(p, "hecho") ? t("gastos.hecho", calculo.partidas[p.id]) : t("gastos.cuesta", calculo.partidas[p.id])))])),
    nota(t("gastos.sorteo_pista")),
    ...seccion(t("gastos.metas"), listaPartidas("metas", "importe", t("gastos.metas_vacio"), t("gastos.anadir_meta"),
      (m) => desplegable(m, "fecha", meses(m.fecha), t("gastos.para_cuando")),
      (m) => [mostrarSi(progreso(() => M(m, "fraccion")), () => M(m, "fraccion") != null), dato(() => M(m, "ahorrado")),
        (() => { const n = dato(() => M(m, "nota")); alRefrescar(() => n.classList.toggle("alerta", !!M(m, "alerta"))); return n; })()])),
    mostrarSi(h("div", { className: "tarjeta", style: { "margin-top": "8px" } },
      mostrarSi(fila(t("gastos.reparto"), t("gastos.reparto_pista"), segmentos(G, "reparto", pares(O.repartos, "reparto."), t("gastos.reparto"))), () => G.metas.length > 1),
      mostrarSi(fila(t("gastos.parte_libre"), t("gastos.parte_libre_pista"), deslizador(G, "parte_libre", 0, 100, t("gastos.parte_libre"), (v) => t("comun.porcentaje", { valor: v }))), () => G.metas.some((m) => !m.fecha))),
    () => G.metas.length > 1 || G.metas.some((m) => !m.fecha)),
    ...seccion(t("gastos.burbujas"), tarjeta(activo(G, "avisos", t("gastos.avisos"), t("gastos.avisos_pista"))))), () => G.activo);
  alRefrescar(() => { const ahora_ = JSON.stringify(G); if (ahora_ !== antes) { antes = ahora_; cambioGastos(); } });
  recalcular();
  return [h("div", { style: { height: "8px" } }), tarjeta(activo(G, "activo", t("gastos.activo"), t("gastos.activo_pista"))), cuerpo];
}

/* ------------------------------------------------------- navegación y pie */
const PAGINAS = {
  general: [0xE823, paginaGeneral], barra: [0xE75F, paginaBarra], monitores: [0xE7F4, paginaMonitores],
  avisos: [0xEA8F, paginaAvisos], recordatorios: [0xE787, paginaRecordatorios], celebracion: [0xE76E, paginaCelebracion],
  apariencia: [0xE790, paginaApariencia],
  gastos: [0xE8C7, paginaGastos],
};
let actual = "";

function irA(nombre) {
  if (!PAGINAS[nombre] || nombre === actual) return;
  actual = nombre;
  refrescos = [];
  const p = $("#pagina");
  p.classList.remove("entra");
  p.replaceChildren(h("h1", {}, t("pestana." + nombre)), ...PAGINAS[nombre][1]().filter(Boolean));
  p.scrollTop = 0;
  void p.offsetWidth;                     // reinicia la animación de entrada
  p.classList.add("entra");
  document.querySelectorAll("#menu button").forEach((b) => (b.dataset.pagina === nombre ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current")));
}

function ponerError(mensaje) { const e = $("#pie .error"); if (e) e.textContent = mensaje; }

async function guardar() {
  const r = await api().guardar(F);
  if (!r?.mensaje) return;
  irA(r.pagina);
  ponerError(r.mensaje);
  const campo = r.campo && document.querySelector(`[data-campo="${CSS.escape(r.campo)}"]`);
  if (campo) { campo.classList.add("mal"); campo.scrollIntoView({ block: "center" }); campo.focus({ preventScroll: true }); }
}

function montar() {
  $("#menu").append(...Object.entries(PAGINAS).flatMap(([nombre, [codigo]]) => [
    nombre === "gastos" && h("div", { className: "separador" }),
    h("button", { "data-pagina": nombre, title: t("pestana." + nombre), onclick: () => irA(nombre) }, icono(codigo), h("span", {}, t("pestana." + nombre))),
  ].filter(Boolean)), h("div", { className: "version" }, t("app.version", { version: O.version })));

  const recordar = h("button", { className: "interruptor", role: "switch", "aria-checked": "false", "aria-label": t("pie.recordar"), onclick: () => { F.recordar = !F.recordar; recordar.setAttribute("aria-checked", F.recordar); } });
  $("#pie").append(
    D.empezar ? h("div", { className: "recordar", title: t("pie.recordar_pista") }, recordar, t("pie.recordar")) : "",
    h("div", { className: "error", role: "alert" }),
    boton(t("comun.cancelar"), () => api().cancelar()),
    boton(D.empezar && !D.en_curso ? t("pie.empezar") : t("pie.guardar"), guardar, "principal"));
  $("#muestra").style.setProperty("--m_punta", "78%");
  irA(PAGINAS[D.pagina] ? D.pagina : "general");
  aplicar(aspecto);
  latir();
}

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && !tocado) api().cancelar();
  if (e.key === "Enter" && actual === "general" && e.target.matches?.("input[type=text], input[type=number]")) guardar();
  if (e.key === "s" && e.ctrlKey) { e.preventDefault(); guardar(); }
});

/* Con el tema del sistema, la ventana cambia cuando cambia Windows. */
setInterval(() => { if (C.tema_app === "sistema" || C.tema_barra === "sistema") previsualizar(); }, 3000);

window.addEventListener("pywebviewready", () => {
  montar();
  setTimeout(() => api().lista(), 0);     // requestAnimationFrame no corre con la ventana oculta
});
