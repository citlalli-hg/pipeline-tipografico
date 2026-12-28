"""Etapa 13: QA de lanzamiento. Revisa la familia ya compilada como se revisa un producto antes de salir.

Uso:  python pipeline/scripts/19_qa.py [--estricto] [--rapido]     (o `mise run lanzamiento`)
Lee fonts/{otf,ttf,webfonts}. Escribe proofs/lanzamiento.md y proofs/lanzamiento.html (textos por idioma).

Seis bloques: Glifos · Reproducibilidad · Coherencia · Accesibilidad · Idiomas y uso · Entrega.
Cada prueba termina en OK, REVISAR (lo decide la diseñadora) o BLOQUEA (no se publica).
--estricto: termina con error si algo bloquea. --rapido: sin la prueba de choques entre todas las letras.

Las medidas del brief se leen de BRIEF en proyecto.py; aquí no hay valores de ninguna fuente. Ver docs/qa.md.
"""
import html
import importlib
import itertools
import math
import os
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

try:
    import pyclipper
    import uharfbuzz as hb
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
except ImportError as e:
    sys.exit(f"Falta {e.name}: pip install -r pipeline/requirements-publicar.txt")

import pulir  # noqa: E402
from contornos import _flatten, bounds, tramos_x, tramos_y  # noqa: E402
from textos_idiomas import TEXTOS, USO  # noqa: E402

H = importlib.import_module("11_hojas")
OK, REVISAR, BLOQUEA = "OK", "REVISAR", "BLOQUEA"
SLUG = C.FAMILY.replace(" ", "")
DIR = C.ROOT / "fonts"
FORMATOS = {"otf": DIR / "otf", "ttf": DIR / "ttf", "woff2": DIR / "webfonts"}
if not FORMATOS["otf"].is_dir():               # proyecto de un solo estilo: todo en fonts/
    FORMATOS = dict.fromkeys(FORMATOS, DIR)
INFORME = C.ROOT / "proofs" / "lanzamiento.md"
MUESTRA = C.ROOT / "proofs" / "lanzamiento.html"
FUNDIDAS = pulir.FUNDIDAS | {"AE", "ae.sc", "ampersand", "ampersand.sc"}      # al engrosar cambian de huecos sin dejar de leerse
CONFUSAS = ("Il", "I1", "l1", "O0", "o0", "S5", "B8", "Z2", "ce", "ao", "6b", "9q", "uv")


# --- Lectura ---------------------------------------------------------------------------------

class Fuente:
    def __init__(self, ruta):
        self.ruta, self.t = ruta, TTFont(str(ruta))
        self.nombre = ruta.stem.split("-", 1)[1]
        self.orden, self.cmap = self.t.getGlyphOrder(), self.t.getBestCmap()
        self.gs, self._c, self._p = self.t.getGlyphSet(), {}, {}
        self.italica = "Italic" in self.nombre
        self.wght = self.t["OS/2"].usWeightClass

    def contornos(self, n):
        if n not in self._c:
            pen = DecomposingRecordingPen(self.gs)
            self.gs[n].draw(pen)
            self._c[n] = H.contours_of(pen.value)
        return self._c[n]

    def poligonos(self, n):
        if n not in self._p:
            self._p[n] = [[(round(x * 16), round(y * 16)) for x, y in _flatten(c, 10)] for c in self.contornos(n)]
        return self._p[n]

    def de(self, ch):
        return self.contornos(self.cmap[ord(ch)])

    def avance(self, n):
        return self.t["hmtx"][n][0]

    def componer(self, texto, rasgos=None, idioma=None):
        if not hasattr(self, "_hb"):
            self._hb = hb.Font(hb.Face(hb.Blob.from_file_path(str(self.ruta))))
        b = hb.Buffer()
        b.add_str(texto)
        b.guess_segment_properties()
        if idioma:
            b.language = idioma
        hb.shape(self._hb, b, rasgos or {})
        return [(self.orden[i.codepoint], p.x_advance, p.x_offset, p.y_offset) for i, p in zip(b.glyph_infos, b.glyph_positions)]


def cargar():
    fs = [Fuente(p) for p in sorted(FORMATOS["otf"].glob(f"{SLUG}-*.otf"))]
    if not fs:
        sys.exit("No hay fuentes en fonts/. Corre antes: mise run publicar (o mise run build)")
    return sorted(fs, key=lambda f: (f.wght, f.italica))


def _dibujo(fs):
    """El estilo que se dibuja a mano: con él se compara el brief."""
    return next((f for f in fs if f.nombre == C.ESTILO_DIBUJO), fs[0])


def lista(xs, n=12):
    xs = list(xs)
    return ", ".join(map(str, xs[:n])) + (f" y {len(xs) - n} más" if len(xs) > n else "")


class Informe:
    def __init__(self):
        self.filas = []

    def poner(self, bloque, prueba, estado, detalle=""):
        self.filas.append((bloque, prueba, estado, detalle))

    def juntar(self, bloque, prueba, malos, bien, estado=REVISAR):
        """malos: {estilo: [detalles]}."""
        malos = {k: v for k, v in malos.items() if v}
        txt = " · ".join(f"**{k}** {lista(v)}" for k, v in malos.items())
        self.poner(bloque, prueba, estado if malos else OK, txt or bien)


# --- 1. Glifos -------------------------------------------------------------------------------

def _nodos_de_mas(cs):
    """Nodos que se pueden quitar sin mover el dibujo: encimados o en medio de una recta."""
    k = 0
    for c in cs:
        pts, recta = [], []
        for op, a in c:
            if a:
                pts.append(a[-1])
                recta.append(op != "curveTo")
        if len(pts) > 1 and pts[0] == pts[-1]:
            pts.pop()
            recta[0] = recta.pop()
        n = len(pts)
        for i in range(n):
            p, q, r = pts[i - 1], pts[i], pts[(i + 1) % n]
            if recta[i] and max(abs(p[0] - q[0]), abs(p[1] - q[1])) <= 1:
                k += 1
            elif recta[i] and recta[(i + 1) % n] and pulir._lejos(q, p, r) < .5 and pulir._avanza(p, q, r):
                k += 1
    return k


def glifos(fs, inf):
    B = "Glifos"
    abiertos, vacios, astillas, cruzados, demas, forma = ({f.nombre: [] for f in fs} for _ in range(6))
    total = nodos = 0
    ref = {it: next((f for f in fs if f.italica == it and f.wght == 400), None) for it in (False, True)}
    areas = {}
    for f in fs:
        # las itálicas se comparan con la itálica dibujada, y esa con la recta
        base = ref[False] if f is ref[True] else ref[f.italica]
        for n in f.orden:
            pen = DecomposingRecordingPen(f.gs)
            f.gs[n].draw(pen)
            ini = sum(op == "moveTo" for op, _ in pen.value)
            if ini != sum(op == "closePath" for op, _ in pen.value):
                abiertos[f.nombre].append(n)
            cs = f.contornos(n)
            total += 1
            nodos += sum(len(c) - 2 for c in cs)
            uni = f.t["GDEF"].table.GlyphClassDef.classDefs.get(n) if "GDEF" in f.t and f.t["GDEF"].table.GlyphClassDef else None
            if not cs:
                u = [k for k, v in f.cmap.items() if v == n]
                if u and unicodedata.category(chr(u[0])) not in ("Zs", "Cf", "Cc") and uni != 3:
                    vacios[f.nombre].append(n)
                continue
            fm = pulir.forma(cs)
            areas[f.nombre, n] = pulir.ID.tinta(cs)
            if fm[2]:
                astillas[f.nombre].append(n)
            if fm[0] + fm[1] != len(cs):
                cruzados[f.nombre].append(n)
            if _nodos_de_mas(cs):
                demas[f.nombre].append(f"{n} ({_nodos_de_mas(cs)})")
            if base and n in base.orden and n not in FUNDIDAS and base.contornos(n):
                b = pulir.forma(base.contornos(n))
                if fm[:2] != b[:2]:
                    forma[f.nombre].append(n)
    inf.juntar(B, "Trazos cerrados", abiertos, f"{total} glifos en {len(fs)} estilos, todos los contornos cerrados", BLOQUEA)
    inf.juntar(B, "Sin glifos vacíos", vacios, "todo carácter con forma tiene dibujo", BLOQUEA)
    inf.juntar(B, "Sin nodos de más", demas, f"ninguno encimado ni en medio de una recta; media de {nodos / total:.0f} nodos por glifo")
    inf.juntar(B, "Contornos fundidos", cruzados, "ningún trazo se encima ni se cruza consigo mismo")
    inf.juntar(B, "Sin astillas ni huecos diminutos", astillas, "ninguno")
    inf.juntar(B, "Misma construcción en todos los pesos", forma, "mismas piezas y contraformas que el estilo de referencia")
    lig = {}
    for it in (False, True):
        serie = [f for f in fs if f.italica == it]
        for n in serie[0].orden if serie else ():
            v = [areas.get((f.nombre, n)) for f in serie]
            for a, b, f in zip(v, v[1:], serie[1:]):
                if a and b and b < a * .995 and unicodedata.category(chr(next((k for k, x in f.cmap.items() if x == n), 65)))[0] in "LNPS":
                    lig.setdefault(f.nombre, []).append(n)
    inf.juntar(B, "El peso siempre crece", lig, "ningún glifo es más ligero que el del estilo anterior")


# --- 2. Reproducibilidad -----------------------------------------------------------------------

def reproducibilidad(fs, inf):
    B = "Reproducibilidad"
    faltan, distintos, roto, nombres, tablas, ots_mal = {}, {}, {}, {}, {}, {}
    v0 = {k: fs[0].t["hhea"].__dict__[k] for k in ("ascent", "descent", "lineGap")}
    completos, tras_ot = {}, {}
    try:
        import ots
    except ImportError:
        ots = None
    for f in fs:
        o, h, nm = f.t["OS/2"], f.t["hhea"], f.t["name"]
        for fmt, carpeta in FORMATOS.items():
            p = carpeta / f"{f.ruta.stem}.{fmt}"
            if not p.exists():
                faltan.setdefault(f.nombre, []).append(fmt)
                continue
            t = TTFont(str(p))
            if t.getBestCmap().keys() != f.cmap.keys() or len(t.getGlyphOrder()) != len(f.orden):
                distintos.setdefault(f.nombre, []).append(f"{fmt}: otro juego de caracteres")
            mal = [n for n in f.orden if n in t["hmtx"].metrics and abs(t["hmtx"][n][0] - f.avance(n)) > 1]
            if mal:
                distintos.setdefault(f.nombre, []).append(f"{fmt}: avances de {lista(mal, 4)}")
            if ots:
                r = ots.sanitize(str(p), capture_output=True)
                if r.returncode:
                    ots_mal.setdefault(f.nombre, []).append(fmt)
        n = {i: (nm.getDebugName(i) or "") for i in (1, 2, 3, 4, 6, 16, 17)}
        e = roto.setdefault(f.nombre, [])
        if {k: h.__dict__[k] for k in v0} != v0:
            e.append("otra línea (hhea)")
        if (o.sTypoAscender, o.sTypoDescender, o.sTypoLineGap) != (h.ascent, h.descent, h.lineGap) or not o.fsSelection & 128:
            e.append("hhea ≠ typo o sin USE_TYPO_METRICS: el interlineado cambiaría entre Mac y Windows")
        if o.usWinAscent < f.t["head"].yMax or o.usWinDescent < -f.t["head"].yMin:
            e.append("win recorta acentos")
        q = nombres.setdefault(f.nombre, [])
        if n[2] not in ("Regular", "Italic", "Bold", "Bold Italic"):
            q.append(f"subfamilia de Windows «{n[2]}»")
        if any(len(n[i]) > 31 for i in (1, 4)) or len(n[6]) > 63:
            q.append("nombre de más de 31 caracteres")
        if (n[1], n[2]) in completos:
            q.append(f"mismo nombre de menú que {completos[n[1], n[2]]}")
        completos[n[1], n[2]] = f.nombre
        par = (n[16] or n[1], n[17] or n[2])
        if par in tras_ot or par[0] != C.FAMILY:
            q.append(f"en Mac: «{par[0]}» {par[1]}")
        tras_ot[par] = f.nombre
        it, neg = bool(o.fsSelection & 1), bool(o.fsSelection & 32)
        if it != f.italica or bool(f.t["head"].macStyle & 2) != it or neg != ("Bold" in n[2]) or bool(f.t["head"].macStyle & 1) != neg:
            q.append("marcas de negrita o itálica")
        if (f.t["post"].italicAngle != 0) != f.italica:
            q.append("ángulo de itálica")
        z = tablas.setdefault(f.nombre, [])
        if o.fsType != 0:
            z.append(f"fsType {o.fsType}: Office y PDF no la incrustan")
        if o.panose.bFamilyType == 0:
            z.append("sin PANOSE")
        if f.t["head"].unitsPerEm != 1000:
            z.append(f"UPM {f.t['head'].unitsPerEm}")
        for i, ch in (("griego", "Αα"), ("cirílico", "Аа")):
            bit = 7 if i == "griego" else 9
            if o.ulUnicodeRange1 >> bit & 1 and not all(ord(c) in f.cmap for c in ch):
                z.append(f"declara {i} sin tenerlo: cuadritos en Office")
        if "GPOS" not in f.t or "GSUB" not in f.t:
            z.append("sin GPOS o GSUB")
        tt = FORMATOS["ttf"] / f"{f.ruta.stem}.ttf"
        if tt.exists() and "fpgm" not in TTFont(str(tt)):
            z.append("TTF sin hinting (Windows)")
    inf.juntar(B, "Cada estilo en OTF, TTF y WOFF2", faltan, f"{len(fs)} estilos × 3 formatos", BLOQUEA)
    inf.juntar(B, "Mismo juego y avances en los tres formatos", distintos, f"{len(fs[0].cmap)} caracteres y {len(fs[0].orden)} glifos en todos", BLOQUEA)
    juegos = {f.nombre: [lista(set(fs[0].cmap) ^ set(f.cmap), 5)] for f in fs if set(f.cmap) != set(fs[0].cmap)}
    inf.juntar(B, "Mismo juego en todos los estilos", juegos, "sí", BLOQUEA)
    inf.juntar(B, "Navegadores: pasa el filtro OTS (Chrome y Firefox)", ots_mal, "los tres formatos de cada estilo", BLOQUEA) if ots \
        else inf.poner(B, "Navegadores: filtro OTS", REVISAR, "no se probó: pip install opentype-sanitizer")
    inf.juntar(B, "Misma línea en Mac, Windows y web", roto, f"hhea = typo = {v0['ascent']}/{v0['descent']}, sin recortes", BLOQUEA)
    inf.juntar(B, "Menú de fuentes: Office, Windows y Mac", nombres, "nombres únicos, negrita e itálica enlazadas", BLOQUEA)
    inf.juntar(B, "Tablas para instalar e incrustar", tablas, "incrustación libre, PANOSE, rangos ciertos, hinting en TTF", BLOQUEA)


# --- 3. Coherencia ---------------------------------------------------------------------------

def _medir(f, que, ch, arg=None):
    cs = f.de(ch)
    x0, y0, x1, y1 = bounds(cs)
    if que == "alto":
        return y1
    if que == "fondo":
        return y0
    if que == "ancho":
        return x1 - x0
    if que == "asta":
        a, b = tramos_y(cs, arg or y1 * .4)[0]
        return b - a
    if que == "asta-salida":
        a, b = tramos_y(cs, arg or y1 * .4)[-1]
        return b - a
    if que == "filete":                       # el trazo horizontal más fino en el eje de la letra
        m = (x0 + x1) / 2
        return min(b - a for k in range(-6, 7) for a, b in tramos_x(cs, m + k * 6))
    if que == "punto":
        return max(bounds([c])[2] - bounds([c])[0] for c in cs if bounds([c])[1] > C.X_HEIGHT * .8)
    if que == "contraste":
        return _medir(f, "asta", arg or "n") / _medir(f, "filete", ch)
    raise ValueError(que)


def coherencia(fs, inf):
    B = "Coherencia"
    ref = _dibujo(fs)
    if not C.BRIEF:
        inf.poner(B, "Medidas del brief", REVISAR, "faltan: define BRIEF en proyecto.py")
    for nombre, que, ch, lo, hi, *arg in C.BRIEF:
        if que == "angulo":
            v = {f.nombre: abs(f.t["post"].italicAngle) for f in fs if f.italica}
            mal = {k: [f"{x:g}°"] for k, x in v.items() if not lo <= x <= hi}
            inf.juntar(B, nombre, mal, f"{next(iter(v.values()), 0):g}° en todas las itálicas (brief: {lo}–{hi}°)")
            continue
        v = _medir(ref, que, ch, *arg)
        inf.poner(B, nombre, OK if lo <= v <= hi else REVISAR, f"{v:.1f} en «{ch}»; brief: {lo}–{hi}".replace(".0 ", " "))
    # alturas iguales en toda la familia
    for nombre, letras, meta, abajo in (("x", "xvz", C.X_HEIGHT, 0), ("mayúsculas", "HEIZ", C.CAP_HEIGHT, 0)):
        mal = {}
        for f in fs:
            for ch in letras:
                b = bounds(f.de(ch))
                if abs(b[3] - meta) > 6 or abs(b[1] - abajo) > 12:
                    mal.setdefault(f.nombre, []).append(f"{ch} {b[1]:.0f}–{b[3]:.0f}")
        inf.juntar(B, f"Altura de {nombre} estable en todos los estilos", mal, f"{meta} ± 6")
    serie = [f for f in fs if not f.italica]
    astas = [_medir(f, "asta", "n", 200) for f in serie]
    saltos = [b / a for a, b in zip(astas, astas[1:])]
    malos = {f.nombre: [f"×{s:.2f}"] for f, s in zip(serie[1:], saltos) if s < 1.08}
    inf.juntar(B, "Los pesos se distinguen", malos, "asta de la n: " + " · ".join(f"{f.nombre} {a:.0f}" for f, a in zip(serie, astas)))
    propias = {}
    for f in (x for x in fs if x.italica):
        recta = next((x for x in serie if x.wght == f.wght), None)
        t = math.tan(math.radians(-f.t["post"].italicAngle))
        for ch in "anf" if recta else "":                  # se endereza, se iguala el ancho y se compara con la recta
            cs = [[(op, tuple((x - t * y, y) for x, y in a)) for op, a in c] for c in f.de(ch)]
            b, r = bounds(cs), bounds(recta.de(ch))
            k = (r[2] - r[0]) / (b[2] - b[0])
            d = _dif(_normal([[(op, tuple((x * k, y) for x, y in a)) for op, a in c] for c in cs]), _normal(recta.de(ch)))
            if d < .15:
                propias.setdefault(f.nombre, []).append(f"{ch} {d:.0%}")
    if any(f.italica for f in fs):
        inf.juntar(B, "Itálica verdadera, no inclinada", propias, "a, n y f enderezadas difieren de la recta 15 % o más")


# --- 4. Accesibilidad --------------------------------------------------------------------------

def _normal(cs):
    x0, _, x1, _ = bounds(cs)
    return [[(round((x - (x0 + x1) / 2) * 16), round(y * 16)) for x, y in _flatten(c, 10)] for c in cs]


def _dif(a, b):
    """Parte del dibujo en que difieren dos letras centradas (0 iguales, 1 nada en común)."""
    def op(t):
        pc = pyclipper.Pyclipper()
        pc.AddPaths(a, pyclipper.PT_SUBJECT, True)
        pc.AddPaths(b, pyclipper.PT_CLIP, True)
        return sum(pyclipper.Area(p) for p in pc.Execute(t, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO))
    return op(pyclipper.CT_XOR) / max(1, op(pyclipper.CT_UNION))


def accesibilidad(fs, inf):
    B = "Accesibilidad"
    parecidas, fino, cerradas, cifras, rn = {}, {}, {}, {}, {}
    for f in fs:
        for p in CONFUSAS:
            if all(ord(c) in f.cmap for c in p):
                d = _dif(_normal(f.de(p[0])), _normal(f.de(p[1])))
                if d < .15:
                    parecidas.setdefault(f.nombre, []).append(f"{p[0]}/{p[1]} {d:.0%}")
        # «rn» no se lee «m»: el aire entre las dos letras es mayor que el que hay dentro de la m, o la r queda abierta
        q = f.componer("rn")
        r, n = f.contornos(q[0][0]), f.contornos(q[1][0])
        aire = q[0][1] + bounds(n)[0] - bounds(r)[2]
        if aire < 12:
            rn.setdefault(f.nombre, []).append(f"{aire:.0f} unidades")
        m = min((_medir(f, "filete", ch), ch) for ch in "eoc")
        if f.wght >= 300 and m[0] < 26:            # 26 unidades = 0,35 px a 13 px, el límite antes de perderse
            fino.setdefault(f.nombre, []).append(f"{m[1]} {m[0]:.0f}")
        for ch in "aegs3689":
            hoyos = [-x for x in pulir.ID.fundido(f.de(ch)) if x < -60]
            if hoyos and min(hoyos) < 2600:
                cerradas.setdefault(f.nombre, []).append(f"{ch} {min(hoyos):.0f} u²")
        if len({f.avance(f.cmap[ord(c)]) for c in "0123456789"}) > 1:
            cifras.setdefault(f.nombre, []).append("avances distintos")
    r = C.X_HEIGHT / C.CAP_HEIGHT
    inf.poner(B, "Altura de x para cuerpos chicos", OK if r >= .65 else REVISAR, f"{r:.2f} de la mayúscula (mínimo recomendado: 0,65)")
    inf.juntar(B, "Letras que se confunden", parecidas, "I l 1 · O 0 · S 5 · B 8 · Z 2 · c e · a o: todas difieren 15 % o más")
    inf.juntar(B, "«rn» no parece «m»", rn, "queda aire entre las dos letras")
    inf.juntar(B, "Trazo fino visible a 10 pt", fino, "26 unidades o más desde Light")
    inf.juntar(B, "Contraformas abiertas", cerradas, "ojos de a e g s 3 6 8 9 con 2 600 u² o más")
    inf.juntar(B, "Cifras alineables en tablas", cifras, "todas con el mismo avance")
    zero = "zero" in {x.FeatureTag for x in fs[0].t["GSUB"].table.FeatureList.FeatureRecord}
    inf.poner(B, "Cero distinguible de la O", OK if zero or not any(x.split()[0] in ("O/0", "o/0") for v in parecidas.values() for x in v) else REVISAR,
              "cero cortado con la función zero" if zero else "por ancho; no hay cero cortado (función zero)")
    # WCAG 2.2, 1.4.12: con letra +0,12 em, palabra +0,16 em y línea 1,5 el texto no pierde nada
    lig = [f.nombre for f in fs if len(f.componer("fi", {"liga": False})) != 2]
    alto = (fs[0].t["hhea"].ascent - fs[0].t["hhea"].descent) / 1000
    inf.poner(B, "Espaciado de texto WCAG 1.4.12", OK if not lig and alto <= 1.5 else REVISAR,
              f"línea natural {alto:.2f} ≤ 1,5 y las ligaduras se apagan con el espaciado" + (f"; no se apagan en {lista(lig)}" if lig else ""))


# --- 5. Idiomas y uso ----------------------------------------------------------------------------

def _choque(f, a, b, dx, dy=0):
    pa, pb = f.poligonos(a), f.poligonos(b)
    if not pa or not pb:
        return 0
    ca, cb = bounds(f.contornos(a)), bounds(f.contornos(b))
    if ca[2] <= cb[0] + dx or cb[2] + dx <= ca[0]:
        return 0
    pc = pyclipper.Pyclipper()
    pc.AddPaths(pa, pyclipper.PT_SUBJECT, True)
    pc.AddPaths([[(x + round(dx * 16), y + round(dy * 16)) for x, y in c] for c in pb], pyclipper.PT_CLIP, True)
    return sum(pyclipper.Area(p) for p in pc.Execute(pyclipper.CT_INTERSECTION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)) / 256


def _choques(f, linea):
    out, x, previo = [], 0, None
    for n, av, ox, oy in linea:
        if previo and previo[0] in f.gs and _choque(f, previo[0], n, x + ox - previo[1], oy - previo[2]) > 4 and av:
            out.append(f"{previo[0]}+{n}")
        if av:
            previo = (n, x + ox, oy)
        x += av
    return out


def idiomas(fs, inf, rapido):
    B = "Idiomas y uso"
    sin, choca, alto, nfd, versal = ({f.nombre: [] for f in fs} for _ in range(5))
    usos = [(f"uso: {k}", None, t) for k, t in USO.items()]
    for f in fs:
        up, down = f.t["hhea"].ascent, f.t["hhea"].descent
        for idioma, codigo, texto in [(i, c, t) for i, (c, t) in TEXTOS.items()] + usos:
            for rasgos, t in ((None, texto), (None, texto.upper().replace("ß", "ẞ")), ({"smcp": True}, texto)):
                linea = f.componer(t, rasgos, codigo)
                if any(n == ".notdef" for n, *_ in linea):
                    sin[f.nombre].append(idioma)
                    break
                choca[f.nombre] += [x for x in _choques(f, linea) if x not in choca[f.nombre]]
                for n, _, _, oy in linea:
                    if f.contornos(n):
                        b = bounds(f.contornos(n))
                        if (b[3] + oy > up or b[1] + oy < down) and n not in alto[f.nombre]:
                            alto[f.nombre].append(n)
            d = unicodedata.normalize("NFD", texto)
            if d != texto and [x[0] for x in f.componer(d, None, codigo)] != [x[0] for x in f.componer(texto, None, codigo)]:
                nfd[f.nombre].append(idioma)
        minus = [x[0] for x in f.componer("abñz", {"smcp": True})]
        if not all(".sc" in n for n in minus) and C.VERSALITAS:
            versal[f.nombre].append(lista(minus))
    inf.juntar(B, "Textos reales: ningún carácter sin dibujo", sin, f"{len(TEXTOS)} idiomas y {len(USO)} usos (precios, fechas, correo, código…), en minúsculas, mayúsculas y versalitas", BLOQUEA)
    inf.juntar(B, "Ninguna letra se encima en los textos", choca, f"{len(TEXTOS) + len(USO)} textos × 3 composiciones × {len(fs)} estilos")
    inf.juntar(B, "Acentos y colas dentro de la línea", alto, "no se recortan con interlineado natural")
    inf.juntar(B, "Acentos sueltos = letra con acento", nfd, "el texto copiado de Mac o de un PDF (NFD) se ve igual")
    if C.VERSALITAS:
        inf.juntar(B, "Versalitas en todos los estilos", versal, "smcp cambia letras, acentos y cifras")
    f = fs[0]
    loc = {"tr": ("fi", "i"), "ro": ("ş", "ț"), "ca": ("col·legi", "l")}
    act = [k for k, (t, _) in loc.items() if [x[:2] for x in f.componer(t, None, k)] != [x[:2] for x in f.componer(t, None, "es")]]
    inf.poner(B, "Formas locales (turco, rumano, catalán)", OK if len(act) == 3 else REVISAR, "activas: " + (", ".join(act) or "ninguna"))
    if rapido:
        return
    letras = "abcdefghijklmnopqrstuvwxyzáéíñóúüçàãâäößæøåłđşğıščřőęąćżþð" "ABCDEFGHIJKLMNOPQRSTUVWXYZÁÉÍÑÓÚÜÇÄÖÆØÅŁĐŞĞ" "0123456789.,;:!?()[]-–—’”“‘«»/"
    pares = [a + b for a, b in itertools.product((c for c in letras if ord(c) in fs[0].cmap), repeat=2)]
    mal = {}
    for f in fs:
        for p in pares:
            linea = f.componer(p)
            if len(linea) == 2 and _choques(f, linea):
                mal.setdefault(f.nombre, []).append(p)
    inf.juntar(B, "Ninguna pareja se encima", mal, f"{len(pares)} parejas × {len(fs)} estilos")


# --- 6. Entrega ------------------------------------------------------------------------------

def entrega(fs, inf):
    B = "Entrega"
    pesos = {f.nombre: (FORMATOS["woff2"] / f"{f.ruta.stem}.woff2").stat().st_size / 1024 for f in fs if (FORMATOS["woff2"] / f"{f.ruta.stem}.woff2").exists()}
    gordos = {k: [f"{v:.0f} KB"] for k, v in pesos.items() if v > 60}
    inf.juntar(B, "Peso en la web", gordos, f"{min(pesos.values(), default=0):.0f}–{max(pesos.values(), default=0):.0f} KB por estilo en WOFF2 (límite: 60)")
    v = {round(f.t["head"].fontRevision, 3) for f in fs} | {round(float(C.VERSION), 3)}
    inf.poner(B, "Misma versión en todo", OK if len(v) == 1 else BLOQUEA, ", ".join(f"{x:.3f}" for x in sorted(v)))
    inf.poner(B, "Versión de lanzamiento", OK if float(C.VERSION) >= 1 else REVISAR, f"{C.VERSION}: la 1.000 la pones cuando apruebes la familia")
    lic = fs[0].t["name"].getDebugName(13)
    inf.poner(B, "Licencia", OK if lic else REVISAR, lic or "sin decidir; hace falta antes de vender o publicar")
    import claves
    dib = [e for e in C.ESTILOS or () if e == C.ESTILO_DIBUJO or (C.ROOT / "hojas" / "familia" / e).is_dir() or claves.corregidas(e)]
    gen = [e for e in C.ESTILOS or () if e not in dib]
    inf.poner(B, "Estilos revisados a mano", OK if not gen else REVISAR, f"con hoja propia: {', '.join(dib) or fs[0].nombre}" + (f"; calculados, por revisar: {', '.join(gen)}" if gen else ""))


# --- Salida ----------------------------------------------------------------------------------

def escribir(inf, fs):
    INFORME.parent.mkdir(exist_ok=True)
    marca = {OK: "✅ OK", REVISAR: "🟡 REVISAR", BLOQUEA: "🔴 BLOQUEA"}
    cuenta = {e: sum(x[2] == e for x in inf.filas) for e in marca}
    fallo = "**No está lista**: hay algo que bloquea." if cuenta[BLOQUEA] else "**Se puede publicar como prueba.** Lo que dice REVISAR es decisión de la diseñadora." if cuenta[REVISAR] else "**Lista para lanzar.**"
    out = [f"# QA de lanzamiento — {C.FAMILY} {C.VERSION}", "", f"{len(fs)} estilos · {len(fs[0].cmap)} caracteres · {len(fs[0].orden)} glifos por estilo", "", fallo, "",
           f"{cuenta[OK]} OK · {cuenta[REVISAR]} por revisar · {cuenta[BLOQUEA]} que bloquean", ""]
    for b, filas in itertools.groupby(inf.filas, key=lambda x: x[0]):
        out += [f"## {b}", "", "| Prueba | Resultado | Detalle |", "| --- | --- | --- |"]
        out += [f"| {p} | {marca[e]} | {d.replace('|', '/')} |" for _, p, e, d in filas] + [""]
    INFORME.write_text("\n".join(out), encoding="utf-8")
    css = "".join(f"@font-face{{font-family:'{f.nombre}';src:url('{Path(os.path.relpath(FORMATOS['woff2'], INFORME.parent)).as_posix()}/{f.ruta.stem}.woff2')}}" for f in fs)
    ops = "".join(f"<option{' selected' if f is _dibujo(fs) else ''}>{f.nombre}</option>" for f in fs)
    filas = "".join(f"<section><h2>{html.escape(k)}</h2><p lang='{c or ''}'>{html.escape(t)}</p></section>"
                    for k, c, t in [(i, c, t) for i, (c, t) in TEXTOS.items()] + [(k, None, t) for k, t in USO.items()])
    MUESTRA.write_text(f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{C.FAMILY}: idiomas y uso</title>
<style>{css}body{{margin:0;padding:24px;color:#1b1420;background:#fff;font:15px system-ui}}main{{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:24px 40px;font-family:'{_dibujo(fs).nombre}'}}
h2{{font:600 13px system-ui;margin:0 0 4px;color:#5d5265}}p{{margin:0;overflow-wrap:anywhere;font-size:var(--t,20px);line-height:1.45}}.wcag p{{line-height:1.5;letter-spacing:.12em;word-spacing:.16em}}.may p{{text-transform:uppercase}}.sc p{{font-variant-caps:small-caps}}
form{{display:flex;flex-wrap:wrap;gap:16px;margin-bottom:28px}}</style>
<form><label>Estilo <select onchange="m.style.fontFamily=this.value">{ops}</select></label>
<label>Tamaño <input type="range" min="10" max="60" value="20" oninput="m.style.setProperty('--t',this.value+'px')"></label>
<label>Composición <select onchange="m.className=this.value"><option value="">Normal</option><option value="may">Mayúsculas</option><option value="sc">Versalitas</option><option value="wcag">Espaciado WCAG</option></select></label></form>
<main id="m">{filas}</main></html>""", encoding="utf-8")
    print("\n".join(f"{e:8} {b} · {p}: {d[:300]}" for b, p, e, d in inf.filas if e != OK))
    print(f"{cuenta[OK]} OK · {cuenta[REVISAR]} por revisar · {cuenta[BLOQUEA]} que bloquean → {INFORME.relative_to(C.ROOT).as_posix()}")
    return cuenta[BLOQUEA]


def main():
    fs, inf = cargar(), Informe()
    glifos(fs, inf)
    reproducibilidad(fs, inf)
    coherencia(fs, inf)
    accesibilidad(fs, inf)
    idiomas(fs, inf, "--rapido" in sys.argv)
    entrega(fs, inf)
    if escribir(inf, fs) and "--estricto" in sys.argv:
        sys.exit(1)


if __name__ == "__main__":
    main()
