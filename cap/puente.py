"""Servidor de mentira para la página de ajustes: python puente.py PUERTO ['{"cfg": {...}, "gastos": {...}, ...}']
GET / da la página; POST /api/<método> llama al Puente de verdad (ventana.py). /ultimo da lo último que se mandó a la barra."""
import json, os, sys
from datetime import date
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path[:0] = [os.getcwd(), os.path.dirname(os.path.abspath(__file__))]
import falso; falso.instalar()
from barraj import config, formulario, gastos, ventana
from barraj.monitores import Monitor
puerto, op = int(sys.argv[1]), json.loads(sys.argv[2] if len(sys.argv) > 2 else "{}")
cfg = config.normalizar_config(op.get("cfg", {}))
cuentas = gastos.Cuentas(op.get("gastos"), op.get("gastos_estado")); cuentas.datos["horario"] = cfg["horario"]
MON = [Monitor(r"\\.\DISPLAY1", (0, 0, 1920, 1080), (0, 0, 1920, 1040), 96, True)]
datos = json.loads(json.dumps(formulario.datos_iniciales(cfg, op.get("azar"), op.get("inicio", "08:57"), op.get("con_windows", True), MON, cuentas,
    op.get("pagina", ""), op.get("empezar", True), op.get("duracion"), date.fromisoformat(op.get("hoy", "2026-12-22")), op.get("margen", 0), op.get("agenda"))))
enviados = []
ventana.escribir = lambda c, m: enviados.append(m)
class V:
    def destroy(s): pass
p = ventana.Puente(None, datos); p._ventana = V(); p.lista = lambda: None
def html():
    inicial = {**formulario.aspecto(p._base, datos["formulario"]["azar"]), "duracion_hoy": formulario.duracion_de_hoy(p._base, p._hoy)}
    return ventana.pagina({**{k: v for k, v in datos.items() if k != "gastos_estado"}, "opciones": formulario.opciones(),
        "aspecto": inicial, "temas": formulario.muestras_temas(p._base)})
class H(BaseHTTPRequestHandler):
    def log_message(s, *a): pass
    def dar(s, cuerpo, tipo):
        b = cuerpo.encode(); s.send_response(200); s.send_header("Content-Type", tipo + "; charset=utf-8"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        if s.path == "/ultimo": return s.dar(json.dumps(enviados[-1] if enviados else None), "application/json")
        s.dar(html(), "text/html")
    def do_POST(s):
        args = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); s.dar(json.dumps(getattr(p, s.path[5:])(*args)), "application/json")
HTTPServer(("127.0.0.1", puerto), H).serve_forever()
