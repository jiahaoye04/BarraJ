@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion
title BarraJ - Terminar la jornada

rem La segunda carpeta es la de la version 2, por si aun no se ha actualizado
set "ESTADO=%APPDATA%\BarraJ\estado.json"
set "ESTADO_V2=%APPDATA%\barra_jornada\estado.json"

echo.
echo   ================================================
echo     TERMINAR LA JORNADA
echo   ================================================
echo.
echo   Esto cierra el programa y borra el progreso de hoy.
echo   Tu configuracion (horas y colores) se conserva.
echo.

choice /C SN /N /M "   Continuar? (S = si, N = no): "
if errorlevel 2 (
    echo.
    echo   Cancelado. No se ha tocado nada.
    echo.
    echo   Pulsa una tecla para salir.
    pause >nul
    exit /b
)

echo.
echo   Cerrando el programa...

rem Solo procesos de BarraJ: el .exe, o Python ejecutando BarraJ (tambien la v2)
set "ENCONTRADO="
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command ^
  "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'BarraJ.exe' -or ($_.Name -like 'python*' -and $_.CommandLine -match 'BarraJ\.pyw|-m barraj|barra_jornada\.py') } | Select-Object -ExpandProperty ProcessId"`) do (
    set "ENCONTRADO=1"
    taskkill /F /PID %%P >nul 2>&1
    rem Si ya no existe, esta cerrado: a veces cae solo al cerrar el anterior
    tasklist /FI "PID eq %%P" 2>nul | "%SystemRoot%\System32\find.exe" " %%P " >nul
    if not errorlevel 1 (
        echo   [X] No se pudo cerrar el proceso %%P
    ) else (
        echo   [OK] Proceso %%P cerrado.
    )
)

if not defined ENCONTRADO echo   [ ] No habia ningun proceso en marcha.

echo.
echo   Borrando el progreso de hoy...

set "BORRADO="
for %%F in ("%ESTADO%" "%ESTADO_V2%") do (
    if exist "%%~F" (
        set "BORRADO=1"
        del /F /Q "%%~F" >nul 2>&1
        if exist "%%~F" (
            echo   [X] No se pudo borrar el progreso.
            echo       Borralo a mano: %%~F
        ) else (
            echo   [OK] Progreso borrado.
        )
    )
)
if not defined BORRADO echo   [ ] No habia progreso guardado.

echo.
echo   Listo. La proxima vez que abras BarraJ
echo   empezaras un dia nuevo desde cero.
echo.
echo   Pulsa una tecla para salir.
pause >nul
