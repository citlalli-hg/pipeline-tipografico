"""Itálicas de la familia (ver docs/italica.md). Cada una es una fuente propia, con sus hojas en
hojas/familia/<Italic|BoldItalic>/ dibujadas ya inclinadas.

La primera propuesta sale de la recta del mismo peso: `proyecto/italica.py` da las formas propias
(a de un piso, f con cola, salidas en curva…) y este módulo estrecha, gira las redondas e inclina.
Por dentro se trabaja sin inclinar, para que acentos, anclas y espaciado se calculen igual que en la recta.
"""
import importlib.util
import math
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

GANCHO = C.ROOT / "proyecto" / "italica.py"


def nombre(recta):
    return "Italic" if recta == "Regular" else f"{recta} Italic"


def carpeta(recta):
    return nombre(recta).replace(" ", "")


def tan():
    return math.tan(math.radians(C.ITALICA["angulo"]))


def inclinar(cs, t=None, eje=None):
    t, eje = tan() if t is None else t, C.X_HEIGHT / 2 if eje is None else eje
    return [[(op, tuple((x + t * (y - eje), y) for x, y in a)) for op, a in c] for c in cs]


def enderezar(cs):
    return inclinar(cs, -tan())


def recto(n, uni):
    """Lo que no se inclina: matemáticos, flechas y figuras."""
    return n in uni and unicodedata.category(chr(uni[n])) in ("Sm", "So") and uni[n] != 0x2116


def _girar(P, cs, grados):
    """Las redondas se giran un poco y se inclinan menos: así no engordan en la diagonal."""
    a, t = math.radians(-grados), math.tan(math.radians(grados))
    x0, y0, x1, y1 = P.H.bounds(cs)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    out = [[(op, tuple((cx + (x - cx) * math.cos(a) - (y - cy) * math.sin(a), cy + (x - cx) * math.sin(a) + (y - cy) * math.cos(a))
                       for x, y in p)) for op, p in c] for c in cs]
    out = [[(op, tuple((x - t * (y - cy), y) for x, y in p)) for op, p in c] for c in out]
    _, b0, _, b1 = P.H.bounds(out)
    k = (y1 - y0) / (b1 - b0)
    return [[(op, tuple((x, y0 + (y - b0) * k) for x, y in p)) for op, p in c] for c in out]


def maestro(P, recta, g, adv, uni, solo=None):
    """(contornos sin inclinar, avances) de la itálica de `recta`. solo: glifos cuya hoja manda (None = todos)."""
    formas = {}
    if GANCHO.is_file():
        spec = importlib.util.spec_from_file_location("italica_proyecto", GANCHO)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        formas = mod.formas({n: cs for n, cs in g.items()}, dict(adv))
    op_ = C.ITALICA
    hechas = {n: enderezar(cs) if not recto(n, uni) else cs for n, cs in P.F.hojas_de(carpeta(recta)).items()}
    gi, ai = {}, {}
    for n, cs in g.items():
        cs, a = formas.get(n, (cs, adv[n]))
        if not cs:
            gi[n], ai[n] = cs, a * op_.get("ancho", .95)
            continue
        ch = chr(uni[n]) if n in uni else ""
        k = op_.get("ancho", .95) if ch.islower() else op_.get("ancho_mayusculas", .97) if ch.isupper() or n.endswith(".sc") else 1
        if n in op_.get("giradas", ("o", "e", "c")):
            cs = _girar(P, cs, op_.get("giro", 3))
        cs, a = [[(op, tuple((x * k, y) for x, y in p)) for op, p in c] for c in cs], a * k
        if n in hechas and (solo is None or n in solo):
            b, h = P.H.bounds(cs), P.H.bounds(hechas[n])
            ld = a - b[2]
            cs = P._mover(hechas[n], b[0] - h[0])
            a = b[0] + h[2] - h[0] + ld
        gi[n], ai[n] = cs, a
    return gi, ai


def inclinar_ufo(u, uni):
    """Inclina el UFO ya armado: contornos, anclas y el desplazamiento de los componentes."""
    t, eje = tan(), C.X_HEIGHT / 2
    r = lambda v: int(round(v))  # noqa: E731
    rectos = {n for n in uni if recto(n, uni)} | {".notdef"}
    for gl in u:
        if gl.name in rectos:
            continue
        for c in gl.contours:
            for p in c.points:
                p.x = r(p.x + t * (p.y - eje))
        for a in gl.anchors:
            a.x = r(a.x + t * (a.y - eje))
        for c in gl.components:
            m = list(c.transformation)
            m[4] = r(m[4] + t * m[5])
            c.transformation = m
    u.info.italicAngle = -C.ITALICA["angulo"]
    return u
