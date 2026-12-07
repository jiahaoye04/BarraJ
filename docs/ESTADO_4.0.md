# Estado del trabajo · 4.0.0

Nota temporal para retomar el trabajo. **Se borra antes de abrir el PR de la
4.0.0.**

## Versiones

| Versión | Rama | Estado |
|---|---|---|
| 3.1.0 | `release/3.1.0` | Terminada. PR 6 abierto contra `main`, sin fusionar |
| 3.2.0 | `release/3.2.0` | Terminada. PR 7 abierto contra `main`; se fusiona después del 6 |
| 4.0.0 | `release/4.0.0` (sale de la 3.2.0) | A medias, sin PR |

## 4.0.0: hecho

- pywebview 6.2.1 + pythonnet 3.2.1 abren una ventana con Python 3.14 en
  Windows 11 y el puente JS ↔ Python funciona. Solo se ha probado en un entorno
  virtual; todavía no está en `empaquetado/requirements.txt`.
- `barraj/gastos.py`: toda la lógica de Mis gastos, sin interfaz (periodos,
  sorteo, horas en directo y autocompletadas, vacaciones, metas y avisos).
- `tests/test_gastos.py`: sus pruebas.
- `config.leer_o_apartar`: aparta una copia de cualquier JSON dañado.

Nada de esto está conectado aún a la barra. `VERSION` sigue en 3.2.0.

## 4.0.0: falta, en este orden

1. **Ventana de ajustes** en un proceso aparte (`--ventana`, que se mira en
   `__main__` antes que la instancia única):
   - Canal: `multiprocessing.connection` con tubería con nombre y clave, y
     mensajes JSON con `send_bytes`. Si el canal se corta, cuenta como cancelar.
   - HTML, CSS y JS en `barraj/web/`, metidos en la página con `html=` para no
     abrir un servidor local. Tokens del tema como variables CSS.
   - `pedir_configuracion` sigue siendo síncrona para quien la llama
     (`wait_variable`), con la vista previa en vivo como ahora.
   - Si la ventana no puede abrirse: aviso, y la jornada empieza con las
     preferencias guardadas.
   - Al terminar, se borra `barraj/dialogo.py`. Antes hay que pasar todo lo que
     hace, incluida la pestaña Monitores.
2. **Mis gastos en la app**: página en esa ventana (con `gastos.simular` para
   los cálculos en vivo), entrada en la bandeja, burbujas con varias plantillas
   por tipo y línea en el tooltip.
   - La barra llama a `registrar` y `avanzar` con el día en que empezó la
     jornada, después de comprobar si ha pasado la noche, y guarda cada minuto.
   - `cerrar_jornada` va en *Terminar*, al pasar a la espera y al arrancar sin
     jornada de hoy.
   - Abrirla en espera no debe empezar la jornada al guardar.
3. Textos en `textos.py`; la prueba de textos tiene que mirar también `web/`.
4. Empaquetado con pywebview, y probar el `.exe`.
5. `VERSION`, documentación completa (Python 3.11 o superior), PR y textos de
   las tres releases.

## Decisiones tomadas

- El aviso ⚠️ de que los gastos superan el ingreso no tiene burbuja, pero las de
  pago siguen saliendo.
- Las cuotas de las metas nunca pasan de lo que sobra tras los gastos.
- Las horas extra con la barra encendida cuentan como horas en directo.
- Los meses con Mis gastos apagado no cuentan para las metas.
