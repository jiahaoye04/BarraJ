@echo off
rem Lanzador de BarraJ. Debe estar junto a BarraJ.pyw y la carpeta barraj
rem Si Python no esta en el PATH, cambia la ruta de abajo por la de tu pythonw.exe

set "PYTHONW={your_location}\Python\bin\pythonw.exe"

if exist "%PYTHONW%" (
    start "" "%PYTHONW%" "%~dp0BarraJ.pyw"
) else (
    start "" pythonw "%~dp0BarraJ.pyw"
)
