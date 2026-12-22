// Abre la página de ajustes en Chromium con el Puente de verdad detrás (puente.py).
// const { abrir } = require("/mnt/project-files/barraj-pruebas-linux/pagina.js")
// const { page, ultimo, fin } = await abrir({ cfg: {...}, hoy: "2026-12-22" })
const { chromium } = require(process.env.CANAL ? "playwright-core" : "playwright"); const { spawn } = require("child_process");
let puerto = 8700 + Math.floor(Math.random() * 1000), navegador;
exports.abrir = async (opciones = {}, vista = { width: 1000, height: 1500 }) => {
  const n = puerto++, base = `http://127.0.0.1:${n}`;
  const py = spawn(process.env.PY || "/tmp/venv/bin/python", [__dirname + "/puente.py", n, JSON.stringify(opciones)], { stdio: ["ignore", "inherit", "inherit"] });
  for (let i = 0; i < 80; i++) { try { await fetch(base + "/ultimo"); break; } catch { await new Promise((r) => setTimeout(r, 100)); } }
  navegador ??= await chromium.launch(process.env.CANAL ? { channel: process.env.CANAL } : {});
  const page = await navegador.newPage({ viewport: vista, deviceScaleFactor: 1.5 });
  page.on("pageerror", (e) => console.log("ERROR EN LA PÁGINA:", e.message)); page.on("console", (m) => m.type() === "error" && console.log("consola:", m.text()));
  await page.exposeFunction("__api", async (m, a) => (await fetch(`${base}/api/${m}`, { method: "POST", body: JSON.stringify(a) })).json());
  await page.addInitScript(() => { window.pywebview = { api: new Proxy({}, { get: (_, m) => (...a) => window.__api(m, a.map((x) => x === undefined ? null : x)) }) }; });
  await page.goto(base); await page.evaluate(() => window.dispatchEvent(new Event("pywebviewready"))); await page.waitForTimeout(500);
  return { page, ultimo: async () => (await fetch(base + "/ultimo")).json(), fin: async () => { await page.close(); py.kill(); } };
};
exports.cerrar = () => navegador?.close();
