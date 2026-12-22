"""
Rehace barraj/recursos/barraj.ico y docs/img/logo.png, el del README, a partir de logo_32.png
y logo_16.png. Solo hace falta si cambia el dibujo: los dos van en el repositorio.

    python empaquetado/icono.py

Es pixel art: los tamaños grandes salen por vecino más cercano, nunca suavizados. El de
16 px está dibujado aparte, no es una reducción.
"""

import os

from PIL import Image

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECURSOS = os.path.join(RAIZ, "barraj", "recursos")


def main() -> None:
    logo = {n: Image.open(os.path.join(RECURSOS, f"logo_{n}.png")).convert("RGBA") for n in (16, 32)}
    for n in (64, 256):
        logo[n] = logo[32].resize((n, n), Image.Resampling.NEAREST)
    logo[256].save(
        os.path.join(RECURSOS, "barraj.ico"), format="ICO", sizes=[(n, n) for n in sorted(logo)],
        append_images=[logo[n] for n in (16, 32, 64)],
    )
    logo[256].save(os.path.join(RAIZ, "docs", "img", "logo.png"), optimize=True)


if __name__ == "__main__":
    main()
