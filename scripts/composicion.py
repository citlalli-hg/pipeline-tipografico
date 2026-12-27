"""Qué piezas forman cada letra con acento y dónde va cada una.

Lo usan 03_limpiar.py (referencias en el maestro .sfd) y 16_publicar.py (componentes en
los UFO), para que las dos salidas coincidan. No depende de FontForge ni de fontTools.
"""
import unicodedata

# Marca combinante → acento suelto de la fuente
MARCA = {0x0301: "acute", 0x0300: "grave", 0x0308: "dieresis", 0x0303: "tilde", 0x0302: "circumflex",
         0x0327: "cedilla", 0x030A: "ring", 0x030C: "caron", 0x0304: "macron", 0x0306: "breve",
         0x0307: "dotaccent", 0x030B: "hungarumlaut", 0x0328: "ogonek", 0x0326: "commaaccent"}
SIN_PUNTO = {"i": "dotlessi", "j": "dotlessj"}
CON_COMA = "GgKkLlNnRr"            # Unicode dice «cedilla», pero en letón se dibuja una coma
CARON_LATERAL = "dlLt"             # ď ľ Ľ ť: el carón se dibuja como coma al costado
ASCENDENTE = "bdfhklt"             # minúsculas altas: el acento va a la altura de las mayúsculas
# Dónde cae el ogonek, en fracción del ancho de la tinta de la letra
OGONEK = {"A": .86, "a": .86, "E": .74, "e": .62, "I": .5, "i": .5, "U": .52, "u": .84}


def piezas(ch):
    """(letra base, acento, clase) o None. clase: arriba, abajo, ogonek, lateral."""
    nfd = unicodedata.normalize("NFD", ch)
    if len(nfd) != 2 or ord(nfd[1]) not in MARCA:
        return None
    base, m = nfd[0], MARCA[ord(nfd[1])]
    if m == "cedilla" and base in CON_COMA:
        return (base, "commaturned", "arriba") if base == "g" else (base, "commaaccent", "abajo")
    if m == "caron" and base in CARON_LATERAL:
        return base, "caron.alt", "lateral"
    if m == "ogonek":
        return base, m, "ogonek"
    return base, m, "abajo" if m in ("cedilla", "commaaccent") else "arriba"


def variante(base, acento, clase, existe):
    """Mayúsculas y letras altas usan el acento .case, si la fuente lo tiene."""
    alta = base.isupper() or base in ASCENDENTE
    return acento + ".case" if clase == "arriba" and alta and existe(acento + ".case") else acento


def desplazar(base, clase, tinta_base, tinta_acento, borde_alto):
    """dx del acento. `borde_alto`: borde derecho de la base por encima de 0,85 de la altura de x."""
    (bx0, _, bx1, _), (mx0, _, mx1, _) = tinta_base, tinta_acento
    if clase == "ogonek":
        return bx0 + (bx1 - bx0) * OGONEK.get(base, .5) - (mx0 + .78 * (mx1 - mx0))
    if clase == "lateral":
        return borde_alto + 26 - mx0
    return (bx0 + bx1) / 2 - (mx0 + mx1) / 2
