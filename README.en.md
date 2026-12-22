[🇪🇸 Español](README.md) · 🇬🇧 English

<img src="docs/img/logo.png" width="128" alt="BarraJ logo: a sunset over the water">

# BarraJ

![Version](https://img.shields.io/badge/version-4.0.0-2f81f7)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Platform](https://img.shields.io/badge/platform-Windows%2011-555555)
![Dependencies](https://img.shields.io/badge/dependencies-pystray%20%C2%B7%20pillow%20%C2%B7%20pywebview-2e8b57)

**A very thin bar above the taskbar that fills up over your workday.**

BarraJ shows you at a glance how much you have done and how much is left, with
no windows, no alarms and without stealing focus. You can't click it and it
doesn't get in the way: clicks go straight through.

- See the day move forward without watching the clock.
- Breaks don't count as work: your finishing time is recalculated for you.
- A bubble next to the cursor tells you when you are halfway or have 10 minutes
  left.
- If you like, it tells you which expense each hour is paying for.
- And when you finish, it celebrates.

> **The app is in Spanish for now.** This page gives the labels as they appear
> on screen, with a translation.

> ### 🆕 New in 4.0 · “Interfaz nueva” (New interface)
>
> A **new settings window**, in the style of Windows 11, and **Mis gastos** (my
> expenses): what you earn pays your expenses, one by one, and your goals.
>
> [Read the release notes →](docs/notas-de-version/4.0.0.en.md) ·
> [New in 3.2 →](docs/notas-de-version/3.2.0.en.md)

---

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Getting started](#getting-started)
- [The tray icon](#the-tray-icon)
- [Work and breaks](#work-and-breaks)
- [Starting with Windows](#starting-with-windows)
- [Settings](#settings)
- [Milestone bubbles](#milestone-bubbles)
- [Glow and jumps](#glow-and-jumps)
- [Themes](#themes)
- [My expenses](#my-expenses)
- [When your workday ends](#when-your-workday-ends)
- [FAQ](#faq)
- [Troubleshooting](#troubleshooting)
- [Your data](#your-data)
- [Versions](#versions)

---

## Requirements

**Windows 11.** Nothing else, if you use `BarraJ.exe`.

To run it from the source code you also need **Python 3.11 or later**, from the
official [python.org](https://www.python.org/downloads/) installer, and three
libraries:

```
pip install pystray pillow pywebview
```

---

## Installation

1. Download `BarraJ-X.Y.Z-windows.zip` from the
   [latest release](https://github.com/jiahaoye04/BarraJ/releases/latest).
2. Extract it to where it will stay. `BarraJ.exe` needs the `_internal` folder
   next to it.
3. Double-click `BarraJ.exe`.

> **“Windows protected your PC”.** You may see this the first time, because the
> executable is not signed. Click **More info → Run anyway**.

### From the source code

1. Download the repository: **Code → Download ZIP**, or
   `git clone https://github.com/jiahaoye04/BarraJ.git`.
2. Keep `BarraJ.bat`, `BarraJ.pyw` and the `barraj` folder together.
3. Double-click `BarraJ.bat`.

**If nothing happens when you open it**, see [Troubleshooting](#troubleshooting).

### Updating from 2.x

Install 3.0 as if it were new and open it. **Don't click *Terminar* in the old
version**, because it deletes today's progress: 3.0 closes it for you, copies
your data and carries on. You can then delete the old version's files.

### Updating from 3.0 or later

1. Close BarraJ. If your day is over, use **Terminar** in the tray. If a workday
   is in progress, end BarraJ from **Task Manager**: that way your progress is
   not deleted.
2. Replace the folder with the new one.
3. Open it as usual.

The installed version is shown at the bottom left of **Configurar**.

---

## Getting started

1. Double-click `BarraJ.exe` (or `BarraJ.bat`). The settings window opens.
2. Fill in:
   - **Hora de inicio** (start time): when you started. `9`, `9:30`, `9.30` and
     `9,30` all work.
   - **Trabajo efectivo** (working time): how long you want to work today. `8`
     or `8:30`.
3. Click **Empezar jornada** (start workday). The bar appears at the bottom and starts to fill.

That's it. There is nothing else to do during the day.

> **Don't want to fill it all in every morning?** Turn on **Recordar para los
> próximos días** (remember for the coming days) and it will be filled in tomorrow. The default is 8:30 hours. And if you turn on
> [starting with Windows](#starting-with-windows), it can start on its own.

---

## The tray icon

A **coloured circle** appears next to the Windows clock. It is the remote
control for the app.

- **Left click** → switches between **work** and **break**.
- **Right click** → menu:

| Option | What it does |
|---|---|
| **Cambiar modo** (switch mode) | The same as a left click. |
| **Configurar** (settings) | Opens the settings window. |
| **Mis gastos** (my expenses) | Opens that settings page. |
| **🎲 Otros colores para hoy** (other colours for today) | Changes the bar's colours for random ones. |
| **Guardar estos colores en favoritos** (save to favourites) | Saves the style of today's random colours. |
| **Probar celebración** (test celebration) | Plays the chosen celebration, so you can see it without waiting. |
| **Silenciar avisos hoy** (mute bubbles today) | Silences bubbles until tomorrow. |
| **Deshacer descanso automático** (undo automatic break) | Turns the last break marked for inactivity back into work. |
| **Terminar** (finish) | Closes the app and deletes the day's progress. |

> If you can't see the circle, click the `^` arrow on the taskbar: Windows hides
> new icons there. Drag it out to keep it in view.

---

## Work and breaks

- **Work** (blue by default): the time counts towards your workday.
- **Break** (green by default): the time does **not** count. The bar adjusts and
  your finishing time moves back.

For example, if you set 8 hours and take 1 hour for lunch, you finish 9 hours
after you started.

Each stretch keeps the colour of its mode, so you can see how the day went.

**How much is left?** Move the mouse to the very bottom, over the bar. A tooltip
shows the time worked, the total break time, what is left and **when you
finish**.

### Automatic breaks

Optional, in **Configurar → General**. If you don't touch the mouse or keyboard
for N minutes, the bar switches to break **from your last movement**. When you
return, a bubble tells you how much it counted.

Breaks are not marked during a **call** (microphone or camera in use) or with
something in **full screen**. If it still gets it wrong, use **Deshacer descanso
automático** (undo automatic break) in the tray.

---

## Starting with Windows

In **Configurar → General → Arranque** (startup):

- **Iniciar con Windows** (start with Windows): BarraJ opens when you sign in
  and asks for your start time.
- **Empezar sola** (start on its own): it doesn't ask.
  The workday starts at the time you sign in or come back to the computer, and a
  bubble tells you. If it's wrong, change it in **Configurar**.

**Does your computer sleep instead of shutting down?** That works too. When your
workday ends, the bar goes away and BarraJ waits in the tray. When you return
another day, a new one starts. While it waits, clicking the icon opens
**Configurar**.

Working past midnight doesn't interrupt anything: a new day only starts after 3
hours without using the computer, and never on its own before 5:00.

---

## Settings

![The Apariencia page](docs/img/apariencia.png)

There are seven pages. You see almost every visual change **live** on the bar as
you make it; **Cancelar** (cancel) puts everything back.

Unless **Recordar para los próximos días** is on, changes are for today only.

### General

- **Start time** and **working time**.
- **Avance de la barra** (how the bar advances):
  - *Real*: constant pace.
  - *Equilibrado* (balanced): slow at first and fast at the end, which is how
    the day feels. Four strengths: Lineal, Suave, Media, Fuerte. The default is
    the one that best suits your hours.
- **Al completar la jornada** (when the workday is complete): celebrate and
  close, or celebrate and **keep counting overtime**.
- **Inactividad** (inactivity): automatic breaks.
- **Arranque** (startup): [starting with Windows](#starting-with-windows) and
  starting on its own.

### Barra (bar)

- **Visibility**:

| Mode | What it does |
|---|---|
| **Siempre visible** (always visible) | It is there all day. |
| **Oculta** (hidden) | Slides up when you rest the mouse on the bottom edge and hides 5 seconds after you move away. |
| **Oculta, y se asoma de vez en cuando** (hidden, and peeks) | It also peeks out by itself every N minutes for a few seconds. |
| **Oculta, y aparece con cada salto** (hidden, and appears with each jump) | Appears 2 s before each jump and hides afterwards. Only with jumps turned on; best with jumps of 10 minutes or more. |

- **Height** from 2 to 8 pixels, adapted to each display's scaling, and **marks** for each hour worked.
- **Work colour** and **break colour**, each with its own style:

| Style | What it does |
|---|---|
| **Plano** (solid) | A single colour. |
| **Degradado** (gradient) | From 2 to 5 colours along the whole bar. |
| **Cambiante** (changing) | One colour that moves through yours as the day advances. |
| **En movimiento** (moving) | A gradient that moves gently. |

- **Palettes**: Océano, Atardecer, Aurora, Neón, Bosque, Fuego, Lavanda and
  Grafito.
- **Colores de cada jornada** (colours for each workday): yours, **new at
  random**, or random ones based on **your favourites**. The dice 🎲 change them
  for today only. *Guardar en favoritos* saves the style, not the colours: each time you
  get a different gradient of the same family.
- Animated **preview**, above the buttons.

### Monitores (monitors)

| Option | What it does |
|---|---|
| **En un monitor fijo** (fixed) | The one you choose. By default, the main one. |
| **Siguiendo al ratón** (following the mouse) | Moves to the cursor's monitor once it has been there for a second. |
| **En varios monitores, en cadena** (chained) | The workday is split equally between the ones you choose on the map, in the order you click them. |

If you unplug a chosen monitor, the bar stays on the others or goes back to the
main one, and returns by itself when you plug it in.

### Avisos, Celebración, Apariencia and Mis gastos

Bubbles, celebration, appearance and expenses each have their own section below.

---

## Milestone bubbles

A bubble tells you when you reach a point you choose. By default it appears
**next to the cursor**, where you are looking:

- **It follows you smoothly.** If you move the mouse a little, only the tail
  moves, always pointing at you; if you move away, the bubble follows.
- **You can't click it**: your clicks always go to the window underneath.
- **To dismiss it, shake the mouse**: a short, quick zigzag left and right
  (→ ← →) is enough, and it disappears instantly.
- **It lasts as long as it takes to read**: 4 s + 0.3 s per word, between 5 and
  10 s. You can also set a fixed time.

If you prefer it above the tip of the bar, change it in **Configurar → Avisos →
Dónde salen**. Below that you choose its **colour**: from the theme, from the current
mode or custom.

On the same page, each milestone has a type, a value and a message:

| Type | Value | Appears when… |
|---|---|---|
| **% de la jornada** (% of the workday) | `25` | you have done 25 % of your working time |
| **Trabajado** (worked) | `6:00` | you have worked 6 hours |
| **Restante** (remaining) | `0:30` | there are 30 minutes left |

- **Several messages** separated by `|`: one is picked at random each day.
- **Variables**: `{restante}` (remaining), `{trabajado}` (worked), `{salida}`
  (finishing time) and `{porcentaje}` (percentage). For example:
  `10 minutes left. You finish at {salida}.`
- Percentages use the **actual work done**, not what the balanced bar shows.
- Each milestone appears **once a day**, even if you restart.
- **Do not disturb**: during a game, a full-screen video, a presentation or a
  locked session, bubbles wait.
- Optional **long break bubble**, with the `{descanso}` (break) variable.

---

## Glow and jumps

In **Configurar → Apariencia → Brillo de la punta**.

The **glow** is a comet-like flash at the tip of the bar:

| Mode | When it flashes |
|---|---|
| **En cada píxel** (every pixel) | With every pixel it advances. |
| **Por píxeles** (by pixels) | Each time the bar covers that distance. |
| **Por minutos** (by minutes) | At that interval. Every 5 minutes by default. |

With two different values, each flash picks one at random within the range; with
equal values, the interval is fixed.

**Jumps** (*avance por saltos*): the bar stays still, builds up progress and
releases it all at once. Each jump has three stages:

1. **Warning**: the white head lights up and breathes while the bar is still. It
   lasts 2 s by default and can be set from 0 to 5 s.
2. **Jump**: the tip runs to its place. The more it has built up, the faster it
   runs: 5 minutes are released in 0.6 s and 30 minutes in 1.5 s.
3. **Fade**: once in place, the light slowly goes out.

In the **final stretch**, the last 10 minutes (configurable), the jumps stop and
the bar advances continuously until you finish. The tooltip and the bubbles
always use the real time.

---

## Themes

- **App theme**: Sistema (system), Claro (light), Oscuro (dark), Medianoche
  (midnight), Sakura, Bosque (forest), Terminal, Café (coffee) or Alto contraste
  (high contrast). It affects the settings window, the tooltip and the bubbles.
  It changes immediately and, with *Sistema*, follows Windows within seconds.
- **Crear mi tema** (create my theme): from a colour, from the Windows accent
  colour or with **Sorpréndeme** (surprise me). Text is adjusted automatically so
  that it is easy to read.
- **Colores del tema en la barra**: makes the bar match the theme.
- **Fondo de la barra** (bar background), set separately:

| Option | What it does |
|---|---|
| **Igual que la app** (same as the app) | Follows the theme above. |
| **Como la barra de tareas** (like the taskbar) | Follows the Windows taskbar, which can differ from the apps. |
| **Claro** (light) | Light background. |
| **Oscuro** (dark) | Dark background and **dimmed** colours, to avoid glare (0–40 %, adjustable). |
| **Sin tema, colores tal cual** (no theme) | Colours exactly as they are. |

---

## My expenses

![The Mis gastos page, with made-up data](docs/img/mis-gastos.png)

Optional, in **Configurar → Mis gastos**. Enter your **pay** (net per month or per
hour), your **schedule** and your **expenses**, and each hour with the bar running
will pay for one:

- Each expense is shown **as working time**.
- The order is **drawn at random each month**.
- A bubble tells you when you start and finish paying each one, and the bar's
  tooltip says which one is being paid.
- **Days when you don't open BarraJ** are filled in with your schedule: they count
  as earned, but don't pay. If a holiday leaves no time to pay for everything,
  those hours cover the rest.

**Goals** (*metas*) are one-off purchases:

| | What it does |
|---|---|
| **With a date** | Puts aside an instalment each month, which joins the draw. |
| **Without a date** | Takes a share of what is left over (25 % by default) and estimates when you will get there. |

A ⚠️ warns you if your expenses exceed what you earn or if a goal doesn't fit. The
month can start on any day, such as the day you get paid.

The figures are a guide: BarraJ doesn't connect to your bank or to the internet.

---

## When your workday ends

When you complete your hours you get the **celebration**, which you choose in
**Configurar → Celebración**:

| Style | What you see |
|---|---|
| **Lluvia de emojis** (emoji shower) | A shower of emojis. |
| **Lluvia con tus emojis** (your own emojis) | The same shower, with yours. |
| **Lluvia con una imagen** (image) | Your image falling in several sizes. |
| **Tarjeta con un texto** (text card) | A card with your message and a summary of the day. |
| **Minimalista** (minimal) | A discreet bubble, wherever your bubbles appear. |
| **Ninguna** (none) | Nothing. |

You can keep working meanwhile: it doesn't block anything. Then, depending on
your choice, the bar **closes by itself** or **keeps counting overtime** in its
own colour. If [starting with Windows](#starting-with-windows) is on, it waits in
the tray for the next day after closing.

---

## FAQ

**If I close the app by mistake, do I lose the day?**
No. Open it again: it recovers your progress automatically, without asking.

**If I open it twice, do I get two bars?**
No. The second one closes by itself and, if BarraJ was waiting for the next day,
opens **Configurar**.

**It marked a break while I was watching a video.**
That only happens if it isn't in full screen. Use *Deshacer descanso automático* in the tray. If it happens often, increase the
minutes or turn the option off.

**Does the bar cover right-click menus?**
No. While a menu is open the bar stays underneath, and it comes back on top less
than half a second after the menu closes.

**The bar disappears with some programs.**
With those that are truly full screen (videos, games with F11). It comes back by
itself when you leave that mode.

**The bar looks thicker since 3.2.**
On scaled displays (125 %, 150 %…) the height now adapts to the monitor, so that
it looks the same on all of them. Lower it in **Configurar → Barra**.

**The bubble doesn't point at the bar or the cursor properly.**
Create an empty file called `diagnostico.on` in `%APPDATA%\BarraJ\`, wait for a
bubble to appear and send the `diagnostico.log` file that shows up next to it. To
turn it off, delete `diagnostico.on`.

**Does it use a lot of resources?**
No. When idle it updates once per second; it only animates during a flash, a jump
or with the moving gradient. While a bubble is on screen, the bubble is redrawn at
60 fps to follow the mouse.

**Progress is deleted the next day. Is that normal?**
Yes. Each morning a new day starts and it asks for your start time, unless you
have turned on **Empezar sola**.

---

## Troubleshooting

**Nothing happens when I double-click `BarraJ.bat`.**
Usually a library is missing (see [Requirements](#requirements)) or
Windows can't find Python. In the second case, edit `BarraJ.bat` with Notepad and
put the full path to your `pythonw.exe` in the `set "PYTHONW=..."` line.

**The settings window doesn't open.**
It needs **Microsoft Edge WebView2**. It comes with Windows 11; if you have removed
it, install it from Microsoft's website. Meanwhile, the bar works with the last
remembered settings.

**The bar is frozen or you can't find the icon.**
Double-click **`BarraJ-cerrar.bat`**. It asks for confirmation (`S` = yes,
`N` = no), force-closes the app and deletes the day's progress. Your settings are
kept.

**You want to see the actual error.**
With the source code, open a console in the BarraJ folder and run
`python -m barraj`. If something fails, the message appears there.

---

## Your data

Everything stays on your computer, in `%APPDATA%\BarraJ\`:

| File | What it stores | When it is deleted |
|---|---|---|
| `preferencias.json` | Your remembered settings | Never, unless you delete it |
| `estado.json` | Today's progress | With *Terminar*, or when it closes by itself at the end of the day; it is no longer used the next day |
| `gastos.json` | Your pay, schedule, expenses and goals | Never, unless you delete it |
| `gastos_estado.json` | The month's hours, the draw and what you have saved for goals | Never, unless you delete it |

They are written safely: a sudden shutdown won't leave them half-written. If you
edit `preferencias.json` by hand, the changes apply immediately.

If you come from 2.x, the old folder, `%APPDATA%\barra_jornada\`, stays as a
backup. You can delete it whenever you like.

---

## Versions

| Version | Date | Main changes |
|---------|------|--------------|
| **4.0.0** | 2026-12-07 | New settings window, expenses and goals · [notes](docs/notas-de-version/4.0.0.en.md) |
| 3.2.0 | 2026-12-07 | Fixed monitor, following the mouse or chained; calls are not breaks · [notes](docs/notas-de-version/3.2.0.en.md) |
| 3.1.0 | 2026-12-07 | Random colours, favourites, 5-colour gradients, 8 themes and a generator · [notes](docs/notas-de-version/3.1.0.en.md) |
| 3.0.0 | 2026-12-07 | `BarraJ.exe`, starting with Windows, automatic start, a single name · [notes](docs/notas-de-version/3.0.0.en.md) |
| 2.1.1 | 2026-12-04 | A short zigzag dismisses bubbles instantly · [notes (Spanish)](docs/notas-de-version/2.1.1.md) |
| 2.1.0 | 2026-11-19 | Bubbles next to the cursor, shake to dismiss, jumps with a warning, final stretch · [notes (Spanish)](docs/notas-de-version/2.1.0.md) |
| 2.0.0 | 2026-11-18 | Milestone bubbles, jumps, colour styles, themes, celebrations · [notes (Spanish)](docs/notas-de-version/2.0.0.md) |
| 1.2.1 | 2026-11-05 | Launcher fix and requirements in the README |
| 1.2.0 | 2026-10-29 | Balanced progress and glowing tip |
| 1.1.0 | 2026-07-20 | Coloured stretches, breaks don't use up the workday, hidden mode |
| 1.0.0 | 2026-07-15 | First version |

- [Full changelog (Spanish)](CHANGELOG.md)
- [Release notes](docs/notas-de-version/)
- [Technical development notes (Spanish)](docs/NOTAS_TECNICAS.md)
