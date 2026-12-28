"""Medidas de microtipografía: cómo se comporta una fuente cuando forma bloques de texto.

Lo usa 17_microtipografia.py. No modifica ninguna fuente. El fundamento de cada medida y sus
fuentes bibliográficas están en docs/microtipografia.md.

Requiere numpy, uharfbuzz, freetype-py y pyphen (requirements-publicar.txt).
"""
import io
import itertools
import math
from collections import Counter

import freetype
import numpy as np
import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

XH_PX = 120                       # altura de x, en píxeles, con que se mide la forma
TOPE_LADO = 0.18                  # hasta dónde cuenta el blanco dentro de una letra abierta (× altura de x)
MINUSCULAS = "abcdefghijklmnopqrstuvwxyz"


class Fuente:
    """Una fuente abierta con lo que hace falta para medir, componer y rasterizar."""

    def __init__(self, ruta):
        self.ruta = str(ruta)
        self.tt = TTFont(self.ruta)
        self.tt.flavor = None
        buf = io.BytesIO()
        self.tt.save(buf)
        self.datos = buf.getvalue()
        self.tt = TTFont(io.BytesIO(self.datos))
        self.upm = self.tt["head"].unitsPerEm
        self.gs, self.cmap = self.tt.getGlyphSet(), self.tt.getBestCmap()
        self.orden = self.tt.getGlyphOrder()
        self.hb = hb.Font(hb.Face(self.datos))
        self.ft = freetype.Face(io.BytesIO(self.datos))
        self._raster, self._caja, self._ancho = {}, {}, {}
        self.xh, self.cap = self._alto("x"), self._alto("H")
        self.n_n = self.hueco("n", "n") or 1

    def _alto(self, ch):
        return self.caja(self.cmap[ord(ch)], sin_cache=True)[3]

    def caja(self, n, sin_cache=False):
        if not sin_cache and n in self._caja:
            return self._caja[n]
        p = BoundsPen(self.gs)
        self.gs[n].draw(p)
        b = p.bounds or (0, 0, 0, 0)
        if not sin_cache:
            self._caja[n] = b
        return b

    def componer(self, texto, rasgos=None):
        """[(glifo, avance, dx, dy, índice en el texto)] con el kerning de la fuente."""
        b = hb.Buffer()
        b.add_str(texto)
        b.guess_segment_properties()
        hb.shape(self.hb, b, rasgos or {})
        return [(self.orden[i.codepoint], p.x_advance, p.x_offset, p.y_offset, i.cluster)
                for i, p in zip(b.glyph_infos, b.glyph_positions)]

    def ancho(self, texto):
        if texto not in self._ancho:
            self._ancho[texto] = sum(g[1] for g in self.componer(texto))
        return self._ancho[texto]

    def avance(self, ch):
        return self.tt["hmtx"][self.cmap[ord(ch)]][0]

    # --- forma grande, sin ajuste a la rejilla ---
    def raster(self, ch):
        """(matriz de tinta 0–1 de la banda de la altura de x, columna 0 = origen del avance, avance en px)."""
        if ch in self._raster:
            return self._raster[ch]
        esc = XH_PX / self.xh
        self.ft.set_char_size(int(self.upm * esc * 64), 0, 72, 72)
        self.ft.load_char(ch, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        s = self.ft.glyph
        bm = s.bitmap
        a = np.array(bm.buffer, dtype=np.uint8).reshape(bm.rows, bm.pitch)[:, :bm.width] / 255 if bm.rows else np.zeros((0, 0))
        av = self.avance(ch) * esc
        m = 40
        lienzo = np.zeros((XH_PX, int(math.ceil(av)) + 2 * m))
        for r in range(bm.rows):
            y = s.bitmap_top - 1 - r                       # fila de la rejilla por encima de la base
            if 0 <= y < XH_PX:
                x = s.bitmap_left + m
                x0, x1 = max(0, x), min(lienzo.shape[1], x + bm.width)
                if x1 > x0:
                    lienzo[y, x0:x1] = a[r, x0 - x:x1 - x]
        self._raster[ch] = (lienzo, m, av)
        return self._raster[ch]

    def tinta(self, ch):
        """Gris de una letra: tinta en la banda de la x ÷ (avance × altura de x)."""
        a, _, av = self.raster(ch)
        return a.sum() / (av * XH_PX)

    def _perfil(self, ch, lado):
        a, m, av = self.raster(ch)
        lleno = a > .5
        tope = TOPE_LADO * XH_PX
        hay = lleno.any(axis=1)
        if not hay.any():
            return None
        if lado == "der":
            borde = np.where(hay, a.shape[1] - 1 - lleno[:, ::-1].argmax(axis=1), -10**6)
            filo = borde.max()
            hondo = np.minimum(filo - borde, tope)
            return (m + av) - filo - 1 + hondo
        borde = np.where(hay, lleno.argmax(axis=1), 10**6)
        filo = borde.min()
        return filo - m + np.minimum(borde - filo, tope)

    def hueco(self, a, b):
        """Blanco entre dos letras en la banda de la x (unidades de la fuente), con kerning."""
        p, q = self._perfil(a, "der"), self._perfil(b, "izq")
        if p is None or q is None:
            return None
        g = self.componer(a + b)
        if len(g) != 2:
            return None
        kern = (sum(x[1] for x in g) - self.avance(a) - self.avance(b))
        return float((p + q).mean() * self.xh / XH_PX + kern)


# --- Texto --------------------------------------------------------------------------------------

def frecuencias(texto):
    """(letras, pares) de minúsculas básicas dentro de palabra, con su frecuencia."""
    import unicodedata
    limpio = "".join(c for c in unicodedata.normalize("NFD", texto) if not unicodedata.combining(c))
    letras = Counter(c for c in limpio if c in MINUSCULAS)
    pares = Counter(a + b for a, b in zip(limpio, limpio[1:]) if a in MINUSCULAS and b in MINUSCULAS)
    return letras, pares


def _media_cv(valores, pesos):
    v, w = np.array(valores, float), np.array(pesos, float)
    m = (v * w).sum() / w.sum()
    return m, math.sqrt((w * (v - m) ** 2).sum() / w.sum()) / m


def gris_letras(f, letras):
    """Gris medio, variación y desvío de cada letra (%)."""
    t = {c: f.tinta(c) for c in letras}
    m, cv = _media_cv(list(t.values()), [letras[c] for c in t])
    return m, cv, {c: 100 * (v / m - 1) for c, v in t.items()}


def blancos_pares(f, pares, todos=False):
    """Hueco medio entre letras, variación y desvío de cada par (en unidades / altura de x × 100).
    todos: además, el desvío de los 676 pares de minúsculas, aunque no salgan en el texto."""
    h = {p: f.hueco(*p) for p in pares}
    h = {p: v for p, v in h.items() if v is not None}
    m, cv = _media_cv(list(h.values()), [pares[p] for p in h])
    if todos:
        h = {a + b: v for a, b in itertools.product(MINUSCULAS, repeat=2) if (v := f.hueco(a, b)) is not None}
    return m, cv, {p: 100 * (v - m) / f.xh for p, v in h.items()}


def contraforma(f, ch="n"):
    """Blanco interior de la n a media altura de x."""
    a, _, _ = f.raster(ch)
    fila = a[int(XH_PX * .45)] > .5
    d = np.flatnonzero(np.diff(fila.astype(int)))
    return (d[2] - d[1]) * f.xh / XH_PX if len(d) >= 4 else 0


# --- Imagen de un bloque ------------------------------------------------------------------------------

def renglones_bandera(f, texto, ancho):
    """Corta en palabras sin justificar. `ancho` en unidades de la fuente."""
    esp, out, act, l = f.avance(" "), [], [], 0
    for w in texto.split():
        a = f.ancho(w)
        if act and l + esp + a > ancho:
            out.append(" ".join(act))
            act, l = [], 0
        l += (esp if act else 0) + a
        act.append(w)
    return out + ([" ".join(act)] if act else [])


def imagen(f, renglones, px_em, interlinea, ajuste=False, fase=0.0):
    """Bloque de texto en grises (0 = blanco, 1 = tinta). px_em = cuerpo en píxeles."""
    ft = f.ft
    ft.set_char_size(int(round(px_em * 64)), 0, 72, 72)
    k = px_em / f.upm
    alto = int(math.ceil(interlinea * px_em * (len(renglones) + .6)))
    ancho = int(max(sum(g[1] for g in f.componer(r)) for r in renglones) * k * 1.6) + 20
    out = np.zeros((alto, ancho))
    banderas = freetype.FT_LOAD_RENDER | (freetype.FT_LOAD_TARGET_LIGHT if ajuste else freetype.FT_LOAD_NO_HINTING)
    tope = 0
    for i, r in enumerate(renglones):
        y, x = int(round(px_em * (interlinea * i + 1))), 5.0 + fase
        for n, av, dx, dy, _ in f.componer(r):
            ft.set_transform(freetype.Matrix(0x10000, 0, 0, 0x10000), freetype.Vector(int((x % 1) * 64), 0))
            ft.load_glyph(f.tt.getGlyphID(n), banderas)
            s, bm = ft.glyph, ft.glyph.bitmap
            if bm.rows:
                a = np.array(bm.buffer, dtype=np.uint8).reshape(bm.rows, bm.pitch)[:, :bm.width] / 255
                x0, y0 = int(x) + int(round(dx * k)) + s.bitmap_left, y - int(round(dy * k)) - s.bitmap_top
                x0, y0 = max(0, x0), max(0, y0)
                h, w = min(bm.rows, alto - y0), min(bm.width, ancho - x0)
                if h > 0 and w > 0:
                    out[y0:y0 + h, x0:x0 + w] = np.maximum(out[y0:y0 + h, x0:x0 + w], a[:h, :w])
            x += av * k
        tope = max(tope, x)
    ft.set_transform(freetype.Matrix(0x10000, 0, 0, 0x10000), freetype.Vector(0, 0))
    return out[:, :int(tope) + 6]


def periodicidad(f, texto):
    """Primer pico de la autocorrelación horizontal (Wilkins et al.): cuánto se parece el texto a
    un patrón de rayas verticales. Más alto = más rayado. Altura de x normalizada a 27 px."""
    px = 27 * f.upm / f.xh
    img = imagen(f, renglones_bandera(f, texto, 1100 / px * f.upm)[:14], px, 1.15 * 1.17)
    n = min(1000, img.shape[1])
    img = img[:, :n]
    r = []
    for d in range(1, 46):
        a, b = img[:, :-d].ravel(), img[:, d:].ravel()
        r.append(np.corrcoef(a, b)[0, 1])
    i = 1
    while i < len(r) - 1 and r[i + 1] < r[i]:
        i += 1
    j = i
    while j < len(r) - 1 and r[j + 1] >= r[j]:
        j += 1
    return float(r[j]), (j + 1) / 27


# --- Composición justificada (Knuth y Plass, simplificado) -----------------------------------------------

_SILABAS = {}


def silabas(palabra, idioma):
    import pyphen
    d = _SILABAS.setdefault(idioma, pyphen.Pyphen(lang=idioma, left=2, right=3))
    nucleo = palabra.strip("«»“”¿?¡!.,;:()")
    if len(nucleo) < 5 or not nucleo.isalpha() or nucleo[0].isupper():
        return []
    ini = palabra.index(nucleo)
    return [ini + p for p in d.positions(nucleo)]


def justificar(f, parrafo, medida, idioma="es", encoge=.80, estira=1.33, aire=0.0):
    """Parte un párrafo buscando el conjunto de renglones más parejo.
    → [(texto, relación del espacio con el normal, ¿termina con guion?)]; el último va en bandera.
    `aire`: cuánto puede absorber cada renglón con interletra y escala de glifo (0.02 = ±2 % del texto)."""
    esp = f.avance(" ")
    piezas = []                                # (texto, ancho, tipo tras la pieza: espacio, guion)
    for w in parrafo.split():
        cortes = [0, *silabas(w, idioma), len(w)]
        for a, b in zip(cortes, cortes[1:]):
            piezas.append((w[a:b], b == len(w)))
    anchos = {}

    def largo(i, j):
        t = "".join(p + (" " if fin else "") for p, fin in piezas[i:j]).rstrip()
        if not piezas[j - 1][1]:
            t += "-"
        if t not in anchos:
            anchos[t] = (sum(f.ancho(w) for w in t.split()), t.count(" "))
        return t, *anchos[t]

    n = len(piezas)
    mejor = {0: (0.0, None, None, False)}
    for j in range(1, n + 1):
        cand = None
        guion = not piezas[j - 1][1]
        for i in range(j - 1, -1, -1):
            if i not in mejor:
                continue
            t, a, k = largo(i, j)
            if a * (1 - aire) + k * esp * encoge > medida:
                break
            sobra = medida - a - k * esp               # lo que toman las letras antes de tocar los espacios
            a += math.copysign(min(abs(sobra), a * aire), sobra)
            if j == n:
                rel = min(1.0, (medida - a) / (k * esp)) if k else 1.0
                coste = 0
            elif k == 0:
                rel, coste = 9.0, 1e9
            else:
                rel = (medida - a) / (k * esp)
                z = (rel - 1) / (estira - 1) if rel > 1 else (1 - rel) / (1 - encoge)
                coste = (1 + 100 * min(z, 6) ** 3) ** 2 / 100
            coste += 25 if guion else 0
            coste += 60 if guion and mejor[i][3] else 0
            total = mejor[i][0] + coste
            if cand is None or total < cand[0]:
                cand = (total, i, (t, rel, guion), guion)
        if cand:
            mejor[j] = cand
    if n not in mejor:
        return []
    out, j = [], n
    while j:
        _, i, linea, _ = mejor[j]
        out.append(linea)
        j = i
    return out[::-1]


def bloque(f, texto, medida, idioma="es", aire=0.0):
    """Todos los párrafos: [(texto, relación, guion, ¿último del párrafo?)]."""
    out = []
    for p in texto.strip().split("\n"):
        ls = justificar(f, p, medida, idioma, aire=aire)
        out += [(*x, i == len(ls) - 1) for i, x in enumerate(ls)]
    return out


def calidad_bloque(f, renglones, encoge=.80, estira=1.33):
    """Medidas de un bloque ya justificado."""
    esp = f.avance(" ")
    r = [x[1] for x in renglones if not x[3]]
    fuera = sum(1 for v in r if v > estira + .005 or v < encoge - .005)
    # ríos: espacios encadenados en tres o más renglones seguidos
    cent = []
    for t, rel, _, _ in renglones:
        x, c = 0, []
        for i, w in enumerate(t.split()):
            if i:
                c.append((x, x + esp * rel))
                x += esp * rel
            x += f.ancho(w)
        cent.append(c)
    rios, vivos = 0, []
    for c in cent:
        nuevos = []
        for a, b in c:
            prev = [k for p, q, k in vivos if min(b, q) - max(a, p) > .5 * min(b - a, q - p)]
            k = max(prev, default=0) + 1
            if k == 4:
                rios += 1
            nuevos.append((a, b, k))
        vivos = nuevos
    seg = mx = 0
    for x in renglones:
        seg = seg + 1 if x[2] else 0
        mx = max(mx, seg)
    return {"renglones": len(renglones), "espacio_medio": float(np.mean(r)), "espacio_desv": float(np.std(r)),
            "espacio_max": float(max(r)), "fuera": 100 * fuera / len(r), "guiones": 100 * sum(x[2] for x in renglones) / len(renglones),
            "guiones_seguidos": mx, "rios": 100 * rios / len(renglones)}


# --- Pantalla ---------------------------------------------------------------------------------------------

def _pixeles(f, texto, px, fase=0.0):
    """Tinta recortada a lo ancho, con las primeras columnas vacías quitadas."""
    img = imagen(f, [texto], px, 1.3, ajuste=True, fase=fase)
    c = np.flatnonzero(img.max(axis=0) > .02)
    return img[:, c[0]:c[-1] + 1] if len(c) else img


def filete_pantalla(f, px):
    """Tinta del filete más débil (barra de la e, 0–1) y del asta de la n a ese cuerpo en pantalla."""
    v = [_filete(f, px, q) for q in (0, .25, .5, .75)]
    return sum(x[0] for x in v) / 4, sum(x[1] for x in v) / 4


def _filete(f, px, fase):
    e, n = _pixeles(f, "e", px, fase), _pixeles(f, "n", px, fase)
    cols = np.flatnonzero(e.max(axis=0) > .1)
    c = e[:, cols[0] + len(cols) // 3: cols[0] + 2 * len(cols) // 3 + 1]
    filas = c.mean(axis=1)
    y = np.flatnonzero(filas > .05)
    medio = filas[y[0] + max(1, len(y) // 5): y[-1] - max(1, len(y) // 5) + 1]
    return float(medio.max()) if len(medio) else 0.0, float(n.max())


def parecido(f, a, b, px):
    """Correlación entre dos formas rasterizadas a ese cuerpo, en su mejor alineación (1 = iguales).
    Se prueban posiciones a cuartos de píxel: una sola depende de dónde caiga la rejilla."""
    mejor, m = -1, 3
    for fa in (0, .25, .5, .75):
        p = _pixeles(f, a, px, fa)
        for fb in (0, .25, .5, .75):
            q = _pixeles(f, b, px, fb)
            w = max(p.shape[1], q.shape[1]) + 2 * m
            A = np.zeros((p.shape[0], w))
            A[:, m:m + p.shape[1]] = p
            for d in range(2 * m + 1):
                k = min(q.shape[1], w - d)
                B = np.zeros_like(A)
                B[:, d:d + k] = q[:, :k]
                mejor = max(mejor, np.corrcoef(A.ravel(), B.ravel())[0, 1])
    return float(mejor)


CONFUSIONES = [("I", "l"), ("l", "1"), ("I", "1"), ("rn", "m"), ("c", "e"), ("O", "0"), ("S", "5"), ("B", "8"),
               ("6", "8"), ("3", "8"), ("i", "j"), ("h", "b"), ("n", "u"), ("a", "s"), ("cl", "d"), ("vv", "w")]


def choque_renglones(f):
    """Interlínea (× cuerpo) desde la que ningún acento de mayúscula toca un descendente."""
    arriba = max(f.caja(f.cmap[ord(c)])[3] for c in "ÁÉÍÓÚÜÑÅ" if ord(c) in f.cmap)
    abajo = min(f.caja(f.cmap[ord(c)])[1] for c in "gjpqyÇç" if ord(c) in f.cmap)
    return (arriba - abajo) / f.upm


def todo(f, texto, letras, pares):
    """Las medidas que se comparan con las familias de referencia."""
    g, gcv, gl = gris_letras(f, letras)
    h, hcv, hl = blancos_pares(f, pares)
    pico, paso = periodicidad(f, texto)
    e = f.avance(" ")
    conf = {a + "/" + b: parecido(f, a, b, 13 * .5 / (f.xh / f.upm)) for a, b in CONFUSIONES}
    return {"xh": f.xh / f.upm, "gris": g, "gris_cv": gcv, "gris_letras": gl, "hueco": h / f.xh, "hueco_cv": hcv,
            "hueco_pares": hl, "contraforma_hueco": contraforma(f) / f.n_n, "pico": pico, "paso": paso,
            "espacio_em": e / f.upm, "espacio_hueco": (e + h) / h, "espacio_contraforma": e / contraforma(f),
            "filete_px": filete_pantalla(f, 13 * .5 / (f.xh / f.upm))[0], "confusion": conf,
            "ancho_alfabeto": f.ancho(MINUSCULAS) / f.xh}
