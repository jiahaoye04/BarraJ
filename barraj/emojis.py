"""Separación de textos en emojis completos. Sin Tk ni Windows."""

EMOJIS_DEF = "🎉🎊✨🥳🎈🌟💪🛋️😴🍻👏🔥⭐🏆🙌"


def separar_emojis(texto: str) -> list[str]:
    """
    Parte un texto en emojis completos: respeta selectores de variación,
    tonos de piel, uniones ZWJ (👨‍💻), teclas (1️⃣) y banderas (🇪🇸).
    """
    grupos: list[str] = []
    actual = ""
    for c in texto:
        if c.isspace():
            if actual:
                grupos.append(actual)
                actual = ""
            continue
        cp = ord(c)
        unir = bool(actual) and (
            cp in (0xFE0F, 0xFE0E, 0x200D, 0x20E3)
            or 0x1F3FB <= cp <= 0x1F3FF
            or 0xE0020 <= cp <= 0xE007F
            or actual[-1] == "\u200d"
            or (
                0x1F1E6 <= cp <= 0x1F1FF
                and len(actual) == 1
                and 0x1F1E6 <= ord(actual) <= 0x1F1FF
            )
        )
        if unir:
            actual += c
        else:
            if actual:
                grupos.append(actual)
            actual = c
    if actual:
        grupos.append(actual)
    return grupos
