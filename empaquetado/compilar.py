"""
Compila BarraJ.exe y lo deja en dist/BarraJ-X.Y.Z-windows.zip.

    python -m pip install -r empaquetado/requirements.txt
    python empaquetado/compilar.py
"""

import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import PyInstaller.__main__  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from barraj.config import config_por_defecto  # noqa: E402
from barraj.version import NOMBRE_APP, VERSION  # noqa: E402

BUILD = os.path.join(RAIZ, "build")
DIST = os.path.join(RAIZ, "dist")


def crear_icono(ruta: str) -> None:
    """El mismo círculo de la bandeja, con los colores de trabajo de fábrica."""
    estilo = config_por_defecto()["estilo_trabajo"]
    lado = 1024                             # se reduce: bordes suaves
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    caja = (48, 48, lado - 48, lado - 48)
    d.ellipse(caja, fill=estilo["colores"][0])
    if estilo["tipo"] != "plano":
        d.pieslice(caja, -90, 90, fill=estilo["colores"][1])
    img = img.resize((256, 256), Image.Resampling.LANCZOS)
    img.save(ruta, sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 256)])


def crear_datos_version(ruta: str) -> None:
    """Lo que enseña Windows en Propiedades → Detalles."""
    numeros = tuple(int(n) for n in VERSION.split(".")) + (0,)
    campos = {
        "ProductName": NOMBRE_APP, "FileDescription": NOMBRE_APP,
        "ProductVersion": VERSION, "FileVersion": VERSION,
        "InternalName": NOMBRE_APP, "OriginalFilename": f"{NOMBRE_APP}.exe",
    }
    cadenas = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in campos.items())
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(
            f"VSVersionInfo(ffi=FixedFileInfo(filevers={numeros}, prodvers={numeros}), kids=["
            f"StringFileInfo([StringTable('0C0A04B0', [{cadenas}])]), "
            "VarFileInfo([VarStruct('Translation', [0x0C0A, 1200])])])"
        )


def main() -> None:
    os.makedirs(BUILD, exist_ok=True)
    icono, version = os.path.join(BUILD, "BarraJ.ico"), os.path.join(BUILD, "version.txt")
    crear_icono(icono)
    crear_datos_version(version)
    PyInstaller.__main__.run([
        os.path.join(RAIZ, "BarraJ.pyw"),
        "--name", NOMBRE_APP, "--onedir", "--windowed", "--noconfirm", "--clean",
        "--icon", icono, "--version-file", version,
        "--paths", RAIZ, "--collect-data", "barraj", "--hidden-import", "pystray._win32",
        "--distpath", DIST, "--workpath", BUILD, "--specpath", BUILD,
    ])
    shutil.copy(os.path.join(RAIZ, "BarraJ-cerrar.bat"), os.path.join(DIST, NOMBRE_APP))
    print(shutil.make_archive(
        os.path.join(DIST, f"{NOMBRE_APP}-{VERSION}-windows"), "zip", DIST, NOMBRE_APP
    ))


if __name__ == "__main__":
    main()
