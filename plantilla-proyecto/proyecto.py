"""{{FAMILIA}} — configuración del proyecto.

Lo que es propio de esta fuente. Todo lo demás (scripts, documentación,
integración continua) viene del pipeline común en `pipeline/`.
Lista completa de opciones y valores por defecto: pipeline/scripts/config.py
"""

# --- Identidad -------------------------------------------------------------------
FAMILY = "{{FAMILIA}}"
STYLE = "Regular"
VERSION = "0.001"
DESIGNER = "Citlalli HG"
CLASE = "serif"             # "serif" o "sans": con qué familias publicadas se comparan peso, gris y espaciado

# --- Métricas verticales (unidades de fuente, UPM 1000) -------------------------------
X_HEIGHT = 500
CAP_HEIGHT = 700
ASCENDER = 740
DESCENDER = -200

# --- Punto de partida (opcional) -------------------------------------------------------
# Si la fuente parte de vectores existentes, `mise run completar` los toma de aquí.
# Si se dibuja desde cero, deja FUENTE_BASE = None y usa plantilla → digitalizar → importar.
FUENTE_BASE = None          # p. ej. "sources/originales/MiFuente.otf"
BASELINE_SHIFT = 0

# --- Set de caracteres -------------------------------------------------------------------
# DRAWN: glifos que se dibujan a mano (plantilla). "semilla" = el set mínimo de
# pipeline/docs/set-semilla.md (68 glifos, en orden de dibujo); None = núcleo completo.
DRAWN = "semilla"
# Acentos propios para mayúsculas, más bajos y anchos: añade la hoja S15 (acute.case, tilde.case)
ACENTOS_MAYUSCULA = False
# Glifos que también dibujas a mano, p. ej. ("at", "Euro"): se añaden a la hoja S14-especiales
SEMILLA_EXTRA = ()
# Avance común de las cifras, con la tinta centrada (p. ej. 530); None = cada una con sus lados
AVANCE_CIFRAS = None

# --- Curvas (opcional) ----------------------------------------------------------------
# Puntos en extremos, asas H/V y armonización G2 al completar: None, "bocetos" o lista de glifos.
LIMPIAR_CURVAS = None       # None, "bocetos", "todo" o lista de glifos
LIMPIAR_QUIEBRES = False    # además, alisar quiebres accidentales (< 8°)
# Mayúsculas y cifras planas en la altura de mayúsculas y redondas con sobresalto
ESTABILIZAR_MAYUSCULAS = False
OVERSHOOT_MAY = 10
OVERSHOOT = 10              # sobresalto de las redondas de caja baja; fija la guía de las hojas
# Potrace para glifos escaneados (ver pipeline/docs/vectorizacion.md)
# POTRACE = {"alphamax": 1.0, "opttolerance": 0.2, "turdsize": 10}

# --- Espaciado provisional por lados (opcional, método de Tracy) --------------------------
# ESPACIADO = {"n": ("recto", "recto"), "o": ("redondo", "redondo"), ...}
ESPACIADO = {}

# --- Familia (opcional, ver pipeline/docs/familia.md) -----------------------------------------
# asta = grosor del asta de la n; ESTILO_DIBUJO = el estilo que está dibujado.
# ESTILOS = {"Regular": {"wght": 400, "asta": 88}, "Bold": {"wght": 700, "asta": 144, "ancho": 1.07}}
#   "aire": 5 abre la letra de un peso 5 unidades por lado (con SEPARADAS; docs/familia.md)
# ESTILO_DIBUJO = "Regular"

# --- Fuentes separadas e itálicas (opcional, ver pipeline/docs/italica.md) -------------------------
# SEPARADAS = True
# ITALICA = {"angulo": 10, "ancho": .95}

# --- Glifos clave (opcional, ver pipeline/docs/claves.md) ---------------------------------------
# CLAVES = {"t": ""}             # cambia qué letras siguen a una clave
# REGLA_CLAVES = True   # la regla de peso va sobre la corrección a mano

# --- Versalitas (opcional, ver pipeline/docs/versalitas.md) ------------------------------------
# alto: entre 1,08 y 1,2 veces la altura de x; ancho: cuánto más anchas que la mayúscula reducida.
# VERSALITAS = {"alto": 565, "ancho": 1.08}

# --- Todos los idiomas latinos (opcional, ver pipeline/docs/idiomas.md) ---------------------------
# IDIOMAS = True                 # pide SEPARADAS y un proyecto/idiomas.py con las letras base nuevas

# --- Medidas del brief (opcional, ver pipeline/docs/qa.md) ----------------------------------------
# BRIEF = [("Altura de x", "alto", "x", 495, 505), ("Asta de caja baja", "asta", "n", 86, 90, 200)]

# --- Publicación (opcional, ver pipeline/docs/publicar.md) --------------------------------------
# METRICAS_LINEA = (960, -280)   # interlineado común: por encima del acento más alto y debajo de lo más bajo
# LICENCIA = "OFL"               # o el texto de una licencia comercial, con LICENCIA_URL
# FUNDICION, URL, DESCRIPCION, AUTOHINT = "Nombre", "https://…", "Texto", True

# --- Microtipografía (opcional, ver pipeline/docs/microtipografia.md) ----------------------------
# AJUSTE_LADOS = {"a": (10, -24)}   # propuesta de `mise run micro-espaciado`, sobre ESPACIADO
# MICRO = {"cuerpo_pt": 8}          # solo los umbrales que cambian
# GRIS = {"asta": .05}              # QA del gris (pipeline/docs/gris.md): solo los umbrales que cambian
# CORRECCION_AREA_MIN = 300         # propagar también retoques finos (área que difiere, en unidades²)
# GRIS_EXCLUIR = {"Regular": ["b:filete-arriba"], "*": ["F:asta"]}   # decisiones de diseño: la QA del gris no las aplica
