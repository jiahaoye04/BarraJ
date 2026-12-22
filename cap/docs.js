const { abrir, cerrar } = require("./pagina.js"); const dir = process.argv[2];
const seg = (d, h, m) => Date.UTC(2026, 11, d, h - 1, m) / 1000;
(async () => {
  const cfg = { tema_app: "oscuro", horario: [510,510,510,510,360,0,0], excepciones: { "2026-12-24": 300, "2027-01-06": 0 }, progreso: "curva", empezar_sola: true, margen_min: 3,
    estilo_trabajo: { tipo: "degradado", colores: ["#2f81f7", "#a371f7"] } };
  const G = (id, nombre, precio, periodicidad = "mensual") => ({ id, nombre, precio, periodicidad });
  const gastos = { activo: true, sueldo: { tipo: "periodo", neto: 150000 }, gastos: [G("a", "Gimnasio", 3000), G("b", "Música", 1099), G("c", "Internet", 3500), G("d", "Compra", 11500, "semanal"), G("e", "Seguro", 24000, "anual")],
    metas: [{ id: "m", nombre: "Cascos", importe: 12000, fecha: "2027-03" }] };
  const directo = {}; for (const d of [1,2,3,4,7,8,9,10,11,14]) directo["2026-12-" + String(d).padStart(2, "0")] = [[seg(d, 8, 30), seg(d, 14, 0)], [seg(d, 15, 0), seg(d, 17, 0)]];
  const gastos_estado = { periodo: ["2026-12-01", "2027-01-01"], orden: ["d", "c", "m", "b", "e", "a"], directo, auto_dia: "2026-12-14" };
  const agenda = { marcas: true, recordatorios: [
    { id: "a", nombre: "Reunión de equipo", hora: "13:00", antelaciones: [10, 1], repite: "dias", dias: [0, 2], activo: true },
    { id: "b", nombre: "Dentista", hora: "17:30", antelaciones: [60, 10], repite: "una", fecha: "2027-01-14", activo: true },
    { id: "c", nombre: "Regar las plantas", hora: "20:00", antelaciones: [0], repite: "diario", activo: false }] };
  const op = { hoy: "2026-12-22", inicio: "08:27", duracion: 510, cfg, gastos, gastos_estado, agenda };
  const { page, fin } = await abrir(op, { width: 1000, height: 720 });
  const foto = async (n) => { await page.mouse.move(1, 1); await page.evaluate(() => document.activeElement?.blur()); await page.waitForTimeout(500); await page.screenshot({ path: `${dir}/${n}.png` }); };
  const ir = async (n) => { await page.click(`[data-pagina="${n}"]`); await page.evaluate(() => { document.querySelector("#pagina").scrollTop = 0; }); await page.waitForTimeout(400); };
  for (const n of ["general", "recordatorios", "apariencia"]) { await ir(n); await foto(n); }
  await ir("gastos"); await foto("mis-gastos");
  await ir("barra"); await page.click("text=Al azar"); await page.waitForTimeout(500);
  await page.evaluate(() => { document.querySelector("#pagina").scrollTop = 1e5; }); await foto("barra");
  await fin(); await cerrar();
})();
