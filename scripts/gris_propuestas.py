"""Propuestas automáticas de la QA del gris (20_gris.py): operaciones geométricas pequeñas sobre los
contornos de un glifo y su imagen antes/después para el documento de pruebas.

Una operación se describe en coordenadas de la fuente compilada y se aplica igual a la hoja de
origen, trasladada: por eso se eligen puntos y contornos por su posición, nunca por su orden.
  estirar  mueve el extremo de un contorno (arriba, abajo, izquierda o derecha) con caída suave:
           la parte más cercana al extremo se mueve `d`, y nada a más de `banda` unidades.
           Los contornos se eligen por `sonda` (el más cercano a un punto) o por `alcanza`
           (todos los que llegan a menos de `margen` del extremo del glifo).
  mover    traslada todos los puntos (con sus manejadores) que caen dentro de una caja.
  extremos añade nodos en los extremos horizontales y verticales de cada curva (no cambia la forma).
"""
import math

import numpy as np
from fontTools.misc.bezierTools import splitCubicAtT

from contornos import _flatten


# --- Contornos ----------------------------------------------------------------------------------

def _puntos(c):
    return [p for _, args in c for p in args]


def _map(c, f):
    return [(op, tuple(f(p) for p in args)) for op, args in c]


def caja(cs):
    pts = [p for c in cs for p in _flatten(c, 24)]
    if not pts:
        return None
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)


def trasladar(cs, dx, dy):
    return [_map(c, lambda p: (p[0] + dx, p[1] + dy)) for c in cs]


def _dist_contorno(c, x, y):
    pts = _flatten(c, 16)
    d = math.inf
    for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
        vx, vy = x1 - x0, y1 - y0
        L = vx * vx + vy * vy
        t = 0 if not L else max(0, min(1, ((x - x0) * vx + (y - y0) * vy) / L))
        d = min(d, math.hypot(x0 + t * vx - x, y0 + t * vy - y))
    return d


# --- Operaciones --------------------------------------------------------------------------------

def _estirar(cs, op):
    eje = 1 if op["eje"] == "y" else 0
    alto = op["lado"] == "max"
    if "sonda" in op:
        sx, sy = op["sonda"]
        elegidos = {min(range(len(cs)), key=lambda i: _dist_contorno(cs[i], sx, sy))}
    else:
        g = caja(cs)
        ext = g[eje + 2] if alto else g[eje]
        elegidos = set()
        for i, c in enumerate(cs):
            b = caja([c])
            e = b[eje + 2] if alto else b[eje]
            if abs(ext - e) <= op["margen"] and not (op.get("sin_puntos") and b[1] > op["sin_puntos"]):
                elegidos.add(i)
    out = []
    for i, c in enumerate(cs):
        if i not in elegidos:
            out.append(c)
            continue
        b = caja([c])
        e = b[eje + 2] if alto else b[eje]

        def f(p, e=e):
            w = max(0.0, 1 - abs(e - p[eje]) / op["banda"])
            q = list(p)
            q[eje] += op["d"] * w
            return tuple(q)
        out.append(_map(c, f))
    return out


def _mover(cs, op):
    x0, y0, x1, y1 = op["caja"]

    def f(p):
        return (p[0] + op.get("dx", 0), p[1] + op.get("dy", 0)) if x0 <= p[0] <= x1 and y0 <= p[1] <= y1 else p
    return [_map(c, f) for c in cs]


def _raices(a, b, c):
    """t en (0, 1) donde se anula la derivada a·t² + b·t + c."""
    if abs(a) < 1e-9:
        return [-c / b] if abs(b) > 1e-9 else []
    d = b * b - 4 * a * c
    if d < 0:
        return []
    r = math.sqrt(d)
    return [(-b + r) / (2 * a), (-b - r) / (2 * a)]


def _extremos(cs, op=None):
    out = []
    for c in cs:
        nuevo, actual = [], None
        for o, args in c:
            if o == "curveTo" and actual is not None:
                p0, p1, p2, p3 = actual, *args
                ts = set()
                for k in (0, 1):
                    a = -p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]
                    b = 2 * (p0[k] - 2 * p1[k] + p2[k])
                    cc = p1[k] - p0[k]
                    ts.update(round(t, 4) for t in _raices(3 * a, 3 * b, 3 * cc) if .02 < t < .98)
                if ts:
                    for seg in splitCubicAtT(p0, p1, p2, p3, *sorted(ts)):
                        nuevo.append(("curveTo", tuple((round(x, 2), round(y, 2)) for x, y in seg[1:])))
                else:
                    nuevo.append((o, args))
            else:
                nuevo.append((o, args))
            if args:
                actual = args[-1]
        out.append(nuevo)
    return out


OPS = {"estirar": _estirar, "mover": _mover, "extremos": _extremos}


def aplicar(cs, ops, dx=0, dy=0):
    """Aplica `ops` (escritas en coordenadas de la fuente) a contornos desplazados (dx, dy) respecto a ella."""
    cs = trasladar(cs, -dx, -dy) if (dx or dy) else cs
    for op in ops:
        cs = OPS[op["op"]](cs, op)
    return trasladar(cs, dx, dy) if (dx or dy) else cs


def ajuste(cs_fuente, cs_hoja):
    """Desplazamiento de la hoja a la fuente compilada, y si el dibujo es el mismo (misma caja)."""
    a, b = caja(cs_fuente), caja(cs_hoja)
    dx, dy = b[0] - a[0], b[1] - a[1]
    igual = abs((a[2] - a[0]) - (b[2] - b[0])) <= 2 and abs((a[3] - a[1]) - (b[3] - b[1])) <= 2
    return dx, dy, igual


# --- Imagen -------------------------------------------------------------------------------------

def rasterizar(cs, s, ox, base, w, h):
    """Máscara booleana (h × w) con regla de giro distinto de cero; s = píxeles por unidad."""
    ar = np.zeros((h, w), bool)
    aristas = []
    for c in cs:
        pts = [(ox + x * s, base - y * s) for x, y in _flatten(c, 16)]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1]):
            if y0 != y1:
                aristas.append((x0, y0, x1, y1, 1 if y1 > y0 else -1))
    if not aristas:
        return ar
    A = np.array(aristas)
    ymin, ymax = np.minimum(A[:, 1], A[:, 3]), np.maximum(A[:, 1], A[:, 3])
    xs_col = np.arange(w) + .5
    for r in range(h):
        y = r + .5
        sel = (ymin <= y) & (ymax > y)
        if not sel.any():
            continue
        e = A[sel]
        x = e[:, 0] + (y - e[:, 1]) * (e[:, 2] - e[:, 0]) / (e[:, 3] - e[:, 1])
        orden = np.argsort(x)
        x, giro = x[orden], e[orden, 4]
        acum = np.cumsum(giro)
        for i in range(len(x) - 1):
            if acum[i] != 0:
                ar[r, (xs_col >= x[i]) & (xs_col < x[i + 1])] = True
    return ar


def renglon(glifos, s, margen=10):
    """glifos: [(contornos, avance)]. Devuelve la máscara de un renglón con altura de em."""
    total = sum(a for _, a in glifos)
    w, h = int(total * s) + 2 * margen, int(1250 * s) + 2 * margen
    base = margen + int(950 * s)
    m = np.zeros((h, w), bool)
    x = margen
    for cs, a in glifos:
        m |= rasterizar(cs, s, x, base, w, h)
        x += a * s
    return m


def comparacion(antes, despues, contexto, s=.09, s_grande=.32):
    """Imagen RGB: el glifo grande superpuesto (negro = igual, rojo = se añade, azul claro = se quita)
    y dos renglones de contexto, antes y después. `contexto`: (izquierda, derecha) como [(cs, avance)]."""
    (ca, aa), (cd, ad) = antes, despues
    izq, der = contexto
    fa = renglon(izq + [(ca, aa)] + der, s)
    fd = renglon(izq + [(cd, ad)] + der, s)
    a = max(aa, ad)
    ga = renglon([(ca, a)], s_grande)
    gd = renglon([(cd, a)], s_grande)
    grande = np.full(ga.shape + (3,), 255, np.uint8)
    grande[ga & gd] = (30, 30, 30)
    grande[gd & ~ga] = (226, 35, 26)
    grande[ga & ~gd] = (120, 170, 230)
    filas = [grande] + [np.where(m[..., None], np.uint8(30), np.uint8(255)).repeat(3, 2) for m in (fa, fd)]
    W = max(f.shape[1] for f in filas)
    filas = [np.pad(f, ((0, 0), (0, W - f.shape[1]), (0, 0)), constant_values=255) for f in filas]
    sep = np.full((6, W, 3), 225, np.uint8)
    return np.concatenate([filas[0], sep, filas[1], sep, filas[2]])


# --- Siluetas sugeridas (recomendaciones a mano) ------------------------------------------------
# Solo orientan: van en rojo, sin relleno, en la hoja a mano, y la diseñadora dibuja encima.

def _geom(cs):
    from shapely.geometry import Polygon
    g = Polygon()
    for c in cs:
        pts = _flatten(c, 16)
        if len(pts) >= 3:
            g = g.symmetric_difference(Polygon(pts).buffer(0))
    return g


def _a_contornos(g, tol=.6):
    out = []
    for poly in getattr(g.simplify(tol), "geoms", [g.simplify(tol)]):
        if poly.is_empty:
            continue
        for ring in [poly.exterior, *poly.interiors]:
            pts = [(round(x, 1), round(y, 1)) for x, y in list(ring.coords)[:-1]]
            if len(pts) >= 3:
                out.append([("moveTo", (pts[0],))] + [("lineTo", (p,)) for p in pts[1:]] + [("closePath", ())])
    return out


def _limitar(v, m):
    return max(-m, min(m, v))


def silueta(cs, sugerencias, asta):
    """Silueta sugerida para un glifo: aplica en orden cada sugerencia {"tipo", …} y devuelve contornos."""
    from shapely import affinity
    from shapely.geometry import Point, Polygon
    g = _geom(cs)
    for s in sugerencias:
        t = s["tipo"]
        if t == "tinta":                      # engrosar o adelgazar todo el trazo para mover la tinta
            d = _limitar(s["rel"] * g.area / max(g.length, 1), .12 * asta)
            g = g.buffer(d, join_style="round")
        elif t == "union":                    # adelgazar los trazos alrededor del punto más negro
            disco = Point(*s["punto"]).buffer(s["radio"])
            g = g.difference(disco).union(g.buffer(-_limitar(.12 * asta, 15), join_style="round").intersection(disco))
        elif t == "filete":                   # engrosar o adelgazar un filete en su sitio
            disco = Point(*s["punto"]).buffer(s["radio"])
            d = s["d"] / 2
            g = g.union(g.buffer(d).intersection(disco)) if d > 0 else g.difference(disco).union(g.buffer(d).intersection(disco))
        elif t == "contra":                   # abrir o cerrar el blanco interior sin tocar el contorno de fuera
            polys = []
            for p in getattr(g, "geoms", [g]):
                huecos = []
                for h in p.interiors:
                    hp = Polygon(h)
                    d = _limitar(s["rel"] * hp.area / max(hp.length, 1), .12 * asta)
                    nuevo = hp.buffer(d)
                    if not nuevo.is_empty:
                        huecos.append(list(getattr(nuevo, "exterior", nuevo).coords))
                polys.append(Polygon(p.exterior.coords, huecos))
            from shapely.ops import unary_union
            g = unary_union(polys)
        elif t == "ancho":                    # llevar al ancho de su grupo, desde el centro
            x0, _, x1, _ = g.bounds
            g = affinity.scale(g, xfact=s["meta"] / max(x1 - x0, 1), yfact=1, origin=((x0 + x1) / 2, 0))
    return _a_contornos(g)


def punto_mas_negro(cs, asta, s=.2):
    """Centro de la mancha: el máximo de la imagen del glifo desenfocada (en unidades de la fuente)."""
    x0, y0, x1, y1 = caja(cs)
    pad = 20
    w, h = int((x1 - x0) * s) + 2 * pad, int((y1 - y0) * s) + 2 * pad
    m = rasterizar(cs, s, pad - x0 * s, pad + y1 * s, w, h).astype(float)
    sig = max(1.0, .6 * asta * s)
    r = int(3 * sig)
    k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * sig * sig))
    k /= k.sum()
    m = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, m)
    m = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, m)
    fy, fx = np.unravel_index(np.argmax(m), m.shape)
    return (fx - pad) / s + x0, y1 - (fy - pad) / s
