"""Configuración del pipeline: valores comunes + los del proyecto tipográfico.

El pipeline vive en la carpeta `pipeline/` (submódulo de Git) de cada fuente.
Lo propio de cada fuente está en `proyecto.py`, en la raíz de su repositorio:
nombre, métricas, set de caracteres, espaciado y archivos de partida.
Aquí solo hay valores por defecto y rutas derivadas; no edites este archivo
para una fuente concreta.

Raíz del proyecto, en este orden:
  1. La variable de entorno TIPO_PROYECTO.
  2. La carpeta que contiene a `pipeline/` (uso normal, como submódulo).
  3. El directorio actual, si tiene `proyecto.py`.
"""
import importlib.util
import os
from pathlib import Path

PIPELINE = Path(__file__).resolve().parent.parent


def _find_root():
    env = os.environ.get("TIPO_PROYECTO")
    if env:
        return Path(env).resolve()
    if (PIPELINE.parent / "proyecto.py").is_file():
        return PIPELINE.parent
    cwd = Path.cwd()
    for p in [cwd, *cwd.parents]:
        if (p / "proyecto.py").is_file():
            return p
    return PIPELINE.parent


ROOT = _find_root()

# --- Valores por defecto (cada proyecto los sobrescribe en proyecto.py) ------
FAMILY = "SinNombre"
SLUG = None                 # nombre de archivos: por defecto FAMILY en minúsculas y con guiones
STYLE = "Regular"
VERSION = "0.001"
DESIGNER = "Citlalli HG"
COPYRIGHT = None            # por defecto: "Copyright (c) <año>, DESIGNER."
VENDOR = "CHG "

# Métricas verticales (unidades de fuente)
UPM = 1000
ASCENT = 800                # ascent + descent = UPM
DESCENT = 200
X_HEIGHT = 500
CAP_HEIGHT = 700
ASCENDER = 740
DESCENDER = -200
SIDEBEARING = 40            # margen lateral de glifos nuevos o importados
OVERSHOOT = None            # sobresalto de redondas; None = medirlo en la o

# Clase de la fuente: con qué familias publicadas se comparan el peso, el gris y el espaciado ("serif" o "sans").
CLASE = "serif"

# Estabilizar también mayúsculas y cifras en la altura de mayúsculas (10_estabilizar.py)
ESTABILIZAR_MAYUSCULAS = False
# Acentos propios para mayúsculas: hoja semilla S15 con acute.case y tilde.case, dibujados a su
# altura final (03_limpiar.py los usa en Á É Í Ó Ú Ñ…). False = el acento de minúscula, subido.
ACENTOS_MAYUSCULA = False
# Glifos que además se dibujan a mano, fuera del set semilla: se añaden a la hoja S14-especiales.
SEMILLA_EXTRA = ()
# Avance común de las cifras (tabulares), con la tinta centrada; None = cada una con sus lados.
AVANCE_CIFRAS = None
OVERSHOOT_MAY = 10          # sobresalto de las redondas de caja alta y cifras
ZONA_MAY = 20               # cuánto por dentro de la línea se buscan extremos (las contraformas se descartan)

# Etapa "completar": fuente de partida (OTF/TTF) y corrección de línea base.
FUENTE_BASE = None          # ruta relativa a la raíz del proyecto
BASELINE_SHIFT = 0

# Limpieza de curvas al completar (pipeline/scripts/curvas.py): puntos en los
# extremos, asas H/V y armonización G2. None = no se toca nada; "bocetos" = solo
# los glifos que proyecto/completar.py marca como boceto; "todo" = toda la fuente
# (los glifos de partida se limpian ANTES de construir, así las piezas que se
# toman de ellos ya salen limpias); o una lista de nombres.
# No se aplica a glifos dibujados a mano salvo que se pida aquí.
LIMPIAR_CURVAS = None
LIMPIAR_QUIEBRES = False    # además, alisar quiebres accidentales (< 8°)

# Potrace (02_importar.py): ver pipeline/docs/vectorizacion.md
POTRACE = {"alphamax": 1.0, "opttolerance": 0.2, "turdsize": 10}

# Espaciado provisional por lados (método de Tracy). Vacío = no se toca.
LADOS_MIN = {"recto": 40, "redondo": 28, "diagonal": 8, "abierto": 14}
LADOS_MAY = {"recto": 55, "redondo": 38, "diagonal": 8, "abierto": 20}
ESPACIADO = {}

# Familia (15_familia.py, docs/familia.md). Vacío = un solo estilo, no cambia nada.
# ESTILOS: {"Regular": {"wght": 400, "asta": 88}, …}; asta = grosor del asta de la n.
# "ancho" (opcional) ensancha el maestro sin engordarlo; "aire" (con SEPARADAS) abre la letra, en unidades por lado.
# ESTILO_DIBUJO: el que está dibujado.
ESTILOS = {}
ESTILO_DIBUJO = None
FILETE_MIN = 30             # al aligerar, ningún filete baja de aquí
ARRASTRE_REMATE = 0.85      # cuánto acompaña la punta del remate al borde del asta (1 = vuelo constante)
ESPACIO_PALABRA = 250       # ancho del espacio en las fuentes de la familia

# Fuentes separadas (16_publicar.py): True = cada estilo de ESTILOS es una fuente propia, con su dibujo y su
# kerning (sources/kern-<estilo>.fea). No hay intermedios ni variable, y las hojas admiten otros nodos.
SEPARADAS = False
# Itálicas (italica.py, docs/italica.md): {"angulo": 10, "ancho": .95}. None = no tiene. Pide SEPARADAS.
ITALICA = None
# Letras y marcas para todos los idiomas latinos (idiomas.py, docs/idiomas.md). Pide SEPARADAS y proyecto/idiomas.py.
# True = todos; una cadena con caracteres = solo esos, para ampliar por etapas.
IDIOMAS = False
# Medidas del brief que comprueba `mise run lanzamiento` (19_qa.py, docs/qa.md)
BRIEF = []

# Versalitas (versalitas.py, docs/versalitas.md): {"alto": 565, "ancho": 1.08, "lados": .95}. None = no tiene.
VERSALITAS = None
# Glifos clave (scripts/claves.py): {clave: "letras que la siguen"}, solo lo que cambia
CLAVES = {}
# True = la regla va sobre la corrección a mano: un trazo que salga del margen (grueso 6 %, fino 15 %) vuelve a su medida
REGLA_CLAVES = False

# Publicación (16_publicar.py, docs/publicar.md). Vacío = no se escribe en la fuente.
METRICAS_LINEA = None       # (ascendente, descendente negativo) de typo y hhea; None = ASCENT y -DESCENT
LICENCIA = None             # "OFL" o el texto de una licencia comercial
LICENCIA_URL = None         # dirección de la licencia comercial (con "OFL" se pone sola)
FUNDICION = None            # nombre comercial de la fundición; None = DESIGNER
URL = None                  # sitio de la fundición
DESCRIPCION = None          # texto de la tabla name (ID 10)
AUTOHINT = True             # ttfautohint en los TTF estáticos

# Microtipografía (17_microtipografia.py, docs/microtipografia.md): umbrales de la última compuerta.
MICRO = {
    "espacio": (0.167, 0.25, 0.333),   # espacio de palabra en em: mínimo, óptimo, máximo
    "justificado": (0.80, 1.33),       # cuánto puede encoger y crecer el espacio al justificar
    "medidas": (40, 45, 50, 55, 60, 65, 70, 75),   # caracteres por renglón que se componen
    "medida_base": 65,                 # la medida en la que el bloque tiene que salir bien
    "aire": 0.02,                      # ± que pueden absorber interletra y escala de glifo por renglón
    "fuera_max": 5,                    # % de renglones que pueden salirse de «justificado», ya con «aire»
    "guiones_seguidos": 2,
    "rios_max": 5,                     # espacios encadenados en 4 renglones, por cada 100
    "letra": 6,                        # desvío de gris de una letra (%) desde el que se avisa
    "filete_pt": 0.25,                 # filete más fino que aguanta la impresión
    "cuerpo_pt": 9,                    # cuerpo de texto más pequeño que debe funcionar en papel
    "pantalla_cm": 50, "pixel_mm": 0.2,
    "freno": 2.0, "lado_max": 30, "lado_min": 5,   # propuesta de espaciado
}
# Unidades que se suman a los lados (izquierdo, derecho) de una letra en toda la familia, sobre ESPACIADO.
AJUSTE_LADOS = {}
# QA del gris (20_gris.py, docs/gris.md): umbrales que cambian; los demás, los del script.
GRIS = {}
# Rondas de corrección: área (unidades²) desde la que un glifo cuenta como cambiado aunque ningún nodo se
# haya movido más de 3 unidades. None = solo por nodos, como siempre. Necesita shapely.
CORRECCION_AREA_MIN = None
# Propuestas de la QA del gris que son decisión de diseño y no se aplican: {"Regular": ["b:filete-arriba"], "*": [...]}.
GRIS_EXCLUIR = {}

# Texto para el PDF de pruebas
TEXTO_PRUEBAS = ("La tipografía nace del trazo, del ritmo y del blanco entre las letras. "
                 "¿Quién lee sin ver la forma? Pingüino, ñandú, árbol, café.")

# --- Geometría de la plantilla de dibujo (milímetros) --------------------------
# Cada celda contiene una "caja eme": su altura equivale a UPM unidades y la
# línea base queda a DESCENT unidades del borde inferior.
MM_PER_UNIT = 0.03                  # 1000 unidades = 30 mm
CELL_W_FACTOR = 1.2                 # ancho de la caja respecto a la altura
LABEL_MM = 5
GAP_MM = 4
PAGE_W_MM, PAGE_H_MM = 215.9, 279.4 # tamaño carta
MARKER_MM = 8
MARGIN_MM = 12
DPI = 600

# --- Set de caracteres -----------------------------------------------------------
UPPER = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
LOWER = [chr(c) for c in range(ord("a"), ord("z") + 1)] + ["dotlessi"]
DIGITS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
PUNCT = [
    "period", "comma", "colon", "semicolon", "exclam", "exclamdown", "question",
    "questiondown", "hyphen", "endash", "emdash", "parenleft", "parenright",
    "quoteleft", "quoteright", "quotedblleft", "quotedblright", "guillemotleft",
    "guillemotright", "ampersand", "at", "numbersign", "dollar", "percent",
    "slash", "asterisk",
]
MARKS = ["acute", "grave", "dieresis", "tilde", "circumflex"]
DRAWN = None                # glifos que se dibujan a mano; None = todo el núcleo; "semilla" = SEMILLA

# Set semilla (docs/set-semilla.md): lo mínimo que hay que dibujar para que el
# pipeline genere una fuente completa, en el orden en que conviene dibujarlo.
SEMILLA = (
    # 1. Controles: fijan asta, filete, panza, remate y sobresalto
    ["n", "o", "H", "O"]
    # 2. Minúsculas por familia (cada una aporta una pieza que se reutiliza)
    + ["h", "m", "u", "r", "b", "d", "p", "q", "c", "e", "a", "s", "g",
       "i", "l", "j", "f", "t", "v", "w", "x", "y", "k", "z"]
    # 3. Mayúsculas por familia
    + ["I", "L", "E", "F", "T", "D", "C", "G", "Q", "B", "P", "R", "S", "U", "J",
       "A", "V", "W", "X", "Y", "K", "M", "N", "Z"]
    # 4. No letras que no salen bien por construcción
    + ["period", "comma", "question", "exclam", "parenleft", "hyphen",
       "acute", "tilde", "cedilla",
       "one", "two", "three", "four", "six", "seven", "ampersand"]
)

COMPOSITES = [
    0x00E1, 0x00E9, 0x00ED, 0x00F3, 0x00FA, 0x00FC, 0x00F1,  # á é í ó ú ü ñ
    0x00C1, 0x00C9, 0x00CD, 0x00D3, 0x00DA, 0x00DC, 0x00D1,  # Á É Í Ó Ú Ü Ñ
    0x00E0, 0x00E8, 0x00EC, 0x00F2, 0x00F9,                  # à è ì ò ù
    0x00E2, 0x00EA, 0x00EE, 0x00F4, 0x00FB,                  # â ê î ô û
    0x00E4, 0x00EB, 0x00EF, 0x00F6,                          # ä ë ï ö
]

LABELS = {
    "dotlessi": "ı", "dotlessj": "ȷ", "zero": "0", "one": "1", "two": "2", "three": "3",
    "four": "4", "five": "5", "six": "6", "seven": "7", "eight": "8",
    "nine": "9", "period": ".", "comma": ",", "colon": ":", "semicolon": ";",
    "exclam": "!", "exclamdown": "¡", "question": "?", "questiondown": "¿",
    "hyphen": "-", "endash": "–", "emdash": "—", "parenleft": "(",
    "parenright": ")", "quoteleft": "‘", "quoteright": "’",
    "quotedblleft": "“", "quotedblright": "”", "guillemotleft": "«",
    "guillemotright": "»", "ampersand": "&", "at": "@", "numbersign": "#",
    "dollar": "$", "percent": "%", "slash": "/", "asterisk": "*",
    "acute": "´", "grave": "`", "dieresis": "¨", "tilde": "˜",
    "circumflex": "ˆ",
}

# --- Valores del proyecto -----------------------------------------------------------------
_spec_path = ROOT / "proyecto.py"
if _spec_path.is_file():
    _spec = importlib.util.spec_from_file_location("proyecto", _spec_path)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    for _k, _v in vars(_mod).items():
        if _k == "MICRO":
            MICRO = {**MICRO, **_v}            # el proyecto cambia solo los umbrales que diga
        elif _k == "GRIS":
            GRIS = {**GRIS, **_v}
        elif _k.isupper():
            globals()[_k] = _v

# --- Derivados ----------------------------------------------------------------------------
SLUG = SLUG or "-".join(FAMILY.lower().split())
PS_FAMILY = "".join(FAMILY.split())          # sin espacios: nombre PostScript y nombres de archivo
for _n, (_i, _d) in AJUSTE_LADOS.items():
    if _n in ESPACIADO:
        _t = LADOS_MAY if _n[:1].isupper() else LADOS_MIN
        ESPACIADO[_n] = tuple(_t.get(_v, _v) + _k for _v, _k in zip(ESPACIADO[_n], (_i, _d)))
COPYRIGHT = COPYRIGHT or f"Copyright (c) 2026, {DESIGNER}."
SEMILLA = tuple(SEMILLA) + tuple(SEMILLA_EXTRA)
if ACENTOS_MAYUSCULA:
    SEMILLA = tuple(SEMILLA) + ("acute.case", "tilde.case")
if DRAWN is None:
    DRAWN = UPPER + LOWER + DIGITS + PUNCT + MARKS
elif DRAWN == "semilla":
    DRAWN = list(SEMILLA)

SOURCES = ROOT / "sources"
SFD = SOURCES / f"{SLUG}.sfd"                  # maestro de FontForge: fuente de verdad
BASE_OTF = SOURCES / f"{SLUG}-base.otf"        # salida de `completar`
ESTABLE_OTF = SOURCES / f"{SLUG}-estable.otf"  # salida de `estabilizar`
FEATURES = SOURCES / "features.fea"
KERN_FEA = SOURCES / "kern.fea"
PESOS = ROOT / "proyecto" / "pesos.py"          # dibujo propio de cada peso (opcional, docs/familia.md)
COMPLETAR = ROOT / "proyecto" / "completar.py" # construcciones propias del proyecto (opcional)
FONTS = ROOT / "fonts"
PROOFS = ROOT / "proofs"
FONT_OTF = FONTS / f"{PS_FAMILY}-{STYLE}.otf"

EM_MM = UPM * MM_PER_UNIT
CELL_W_MM = CELL_W_FACTOR * EM_MM
GRID_INSET_MM = MARGIN_MM + MARKER_MM + 4
PX_PER_MM = DPI / 25.4


def grid_shape():
    usable_w = PAGE_W_MM - 2 * GRID_INSET_MM
    usable_h = PAGE_H_MM - 2 * GRID_INSET_MM
    cols = int((usable_w + GAP_MM) // (CELL_W_MM + GAP_MM))
    rows = int((usable_h + GAP_MM) // (LABEL_MM + EM_MM + GAP_MM))
    return cols, rows


def cell_box_mm(slot):
    """Caja eme de la celda número `slot` dentro de su página: (x, y, w, h) en mm,
    con y medida desde el borde superior de la página."""
    cols, rows = grid_shape()
    col, row = slot % cols, (slot // cols) % rows
    x = GRID_INSET_MM + col * (CELL_W_MM + GAP_MM)
    y = GRID_INSET_MM + row * (LABEL_MM + EM_MM + GAP_MM) + LABEL_MM
    return x, y, CELL_W_MM, EM_MM


def per_page():
    cols, rows = grid_shape()
    return cols * rows


def label(name):
    return LABELS.get(name, name)


def file_stem(name):
    """Nombre de archivo seguro en sistemas que no distinguen mayúsculas
    (macOS, Windows): 'A' -> 'A_', 'a' -> 'a' (convención UFO)."""
    return "".join(c + "_" if c.isupper() else c for c in name)


def rel(path):
    """Ruta relativa a la raíz del proyecto, para mensajes."""
    try:
        return Path(path).resolve().relative_to(ROOT)
    except ValueError:
        return path
