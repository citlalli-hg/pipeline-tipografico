"""Autocorrecciones de los estilos que no están dibujados (ver docs/qa.md).

Lo usa 16_publicar.py con fuentes separadas. Compara cada glifo con el mismo del estilo dibujado: debe
tener las mismas piezas y las mismas contraformas. Si no, corrige lo que tiene arreglo seguro:

  - huecos y astillas diminutas en las uniones → se funden;
  - piezas que se pegaron al engrosar (“ ő ij ™ ≤) → se separan;
  - remates que se tocan y cierran una contraforma (m h n) → la letra se ensancha sin engordar.

Además, `limpiar` deja todos los estilos sin nodos de más. Las hojas dibujadas no se tocan. Lo que no se puede resolver queda para 19_qa.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import idiomas as ID  # noqa: E402

AIRE = 30             # separación mínima entre dos remates vecinos
ASTA_NEGRA = 165      # desde este grueso los remates se alcanzan
MINI = 260            # área por debajo de la cual un contorno es un defecto, no una forma
FUNDIDAS = {"AE", "ae.sc", "oslash.sc", "asterisk", "numbersign", "Euro", "yen", "uni20A6", "uni20A9", "uni20B1", "uni20BD", "colonmonetary"}      # se cruzan a propósito


def _ruta(cs):
    import pathops
    p = pathops.Path()
    pen = p.getPen()
    for c in cs:
        for op, a in c:
            getattr(pen, op)(*a)
    return p


def forma(cs):
    """(piezas, contraformas, defectos diminutos) de la silueta."""
    a = [x for x in ID.fundido(cs) if abs(x) > 12]          # menos de 12 unidades² es ruido de aplanar las curvas
    grandes = [x for x in a if abs(x) >= MINI]
    return sum(x > 0 for x in grandes), sum(x < 0 for x in grandes), len(a) - len(grandes)


def cruces(c):
    """Cajas de los lazos que hace un contorno al cruzarse a sí mismo (remates que se dieron vuelta al adelgazar)."""
    import pyclipper
    from contornos import _flatten
    pc = pyclipper.Pyclipper()
    try:
        pc.AddPath([(round(x * 64), round(y * 64)) for x, y in _flatten(c)], pyclipper.PT_SUBJECT, True)
    except pyclipper.ClipperException:
        return []
    s = sorted(pc.Execute(pyclipper.CT_UNION, pyclipper.PFT_EVENODD, pyclipper.PFT_EVENODD), key=lambda x: -abs(pyclipper.Area(x)))
    return [(min(x for x, _ in q) / 64, min(y for _, y in q) / 64, max(x for x, _ in q) / 64, max(y for _, y in q) / 64)
            for q in s[1:] if abs(pyclipper.Area(q)) / 4096 > 3]


def reparar(cs, ref):
    """Donde un trazo se cruza consigo mismo, acerca esos nodos al dibujo de referencia, solo lo necesario."""
    if len(cs) != len(ref) or [[op for op, _ in c] for c in cs] != [[op for op, _ in c] for c in ref]:
        return cs, False
    out, hubo = [], False
    for c, r in zip(cs, ref):
        lazos = cruces(c)
        if not lazos:
            out.append(c)
            continue
        mejor, faltan = c, len(lazos)
        for radio in (12, 30, 50):
            for t in (.25, .5, .75, 1):
                cerca = lambda p: any(x0 - radio <= p[0] <= x1 + radio and y0 - radio <= p[1] <= y1 + radio for x0, y0, x1, y1 in lazos)  # noqa: B023, E731
                x = [(op, tuple((u[0] + t * (v[0] - u[0]), u[1] + t * (v[1] - u[1])) if cerca(a[-1]) else u for u, v in zip(a, b)))  # noqa: B023
                     for (op, a), (_, b) in zip(c, r)]
                n = len(cruces(x))
                if n < faltan:
                    mejor, faltan = x, n
            if not faltan:
                break
        hubo = hubo or mejor is not c
        out.append(mejor)
    return out, hubo


def _area(c):
    from contornos import _flatten
    p = _flatten(c)
    return abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2


def puntos_redondos(P, cs, ref):
    """Los puntos (i, j, ¿, ;) que son círculos en el dibujo siguen siendo círculos."""
    if len(cs) != len(ref):
        return cs, False
    out, hubo = [], False
    for c, r in zip(cs, ref):
        x0, y0, x1, y1 = P.H.bounds([r])
        w, h = x1 - x0, y1 - y0
        cajas = [P.H.bounds([o]) for o in ref if o is not r]
        dentro = lambda a, b: b[0] < a[0] and b[1] < a[1] and a[2] < b[2] and a[3] < b[3]  # noqa: E731
        solo = not any(dentro(b, (x0, y0, x1, y1)) or dentro((x0, y0, x1, y1), b) for b in cajas)      # ni anillo ni contraforma
        if solo and 0 < w < 200 and .94 < w / h < 1.06 and abs(_area(r) / (w * h) - .785) < .02:
            x0, y0, x1, y1 = P.H.bounds([c])
            d = (x1 - x0 + y1 - y0) / 2
            if abs(_area(c) / (d * d) - .785) > .008 or not .985 < (x1 - x0) / (y1 - y0) < 1.015:
                a, k = d / 2, .5523 * d / 2
                cx, cy = (x0 + x1) / 2, y0 + a
                c, hubo = [("moveTo", ((cx + a, cy),)), ("curveTo", ((cx + a, cy + k), (cx + k, cy + a), (cx, cy + a))),
                           ("curveTo", ((cx - k, cy + a), (cx - a, cy + k), (cx - a, cy))), ("curveTo", ((cx - a, cy - k), (cx - k, cy - a), (cx, cy - a))),
                           ("curveTo", ((cx + k, cy - a), (cx + a, cy - k), (cx + a, cy))), ("closePath", ())], True
        out.append(c)
    return out, hubo


def remates_enteros(cs, ref):
    """Un remate que perdió su grueso (dos nodos que se encimaron) lo recupera, en proporción."""
    if len(cs) != len(ref) or [[op for op, _ in c] for c in cs] != [[op for op, _ in c] for c in ref]:
        return cs, False
    out, hubo = [], False
    for c, r in zip(cs, ref):
        c = list(c)
        for i in range(1, len(c) - 2):
            if not c[i][1] or not c[i - 1][1]:
                continue
            p, q, a, b = c[i - 1][1][-1], c[i][1][-1], r[i - 1][1][-1], r[i][1][-1]
            antes = ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** .5
            if not 18 < antes < 60 or ((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2) ** .5 > .4 * antes:
                continue
            nuevo = (p[0] + .75 * (b[0] - a[0]), p[1] + .75 * (b[1] - a[1]))
            dx, dy = nuevo[0] - q[0], nuevo[1] - q[1]
            c[i] = ("lineTo", (nuevo,))                    # el canto del remate, recto
            if c[i + 1][0] == "curveTo":
                h1, h2, z = c[i + 1][1]
                c[i + 1] = ("curveTo", ((h1[0] + dx, h1[1] + dy), h2, z))
            hubo = True
        out.append(c)
    return out, hubo


def pies(P, cs, ref):
    """Dos remates vecinos que se tocaron (o casi) al engrosar vuelven a dejar aire entre ellos."""
    from contornos import bounds, rect, reverse, tramos_y
    b, q = bounds(cs), bounds(ref)
    out, hubo = cs, False
    for y in {round(q[1] + 7), round(q[3] - 7)}:
        r = tramos_y(ref, y)
        if len(r) < 2:
            continue
        t = tramos_y(out, y)
        for (_, a), (z, _) in zip(r, r[1:]):
            if z - a < 40:
                continue
            medio = b[0] + ((a + z) / 2 - q[0]) * (b[2] - b[0]) / (q[2] - q[0])
            hueco = [(t[i][1], t[i + 1][0]) for i in range(len(t) - 1) if abs((t[i][1] + t[i + 1][0]) / 2 - medio) < 45]
            if hueco and hueco[0][1] - hueco[0][0] >= AIRE:
                continue
            x = sum(hueco[0]) / 2 if hueco else medio
            abajo = y < (q[1] + q[3]) / 2
            # solo un remate: por encima (o por debajo) tiene que haber hueco entre las astas
            lejos = y + 78 if abajo else y - 78
            if any(i - 4 < x + s < j + 4 for i, j in tramos_y(out, lejos) for s in (-AIRE / 2, AIRE / 2)):
                continue
            corte = rect(x - AIRE / 2, y - 30 if abajo else lejos, x + AIRE / 2, lejos if abajo else y + 30)
            nuevo = restar(P, out, corte)
            if nuevo:
                out, hubo = nuevo, True
    return out, hubo


def restar(P, cs, corte):
    from booleanOperations.booleanOperationManager import BooleanOperationManager
    from fontTools.pens.recordingPen import RecordingPen
    from ufoLib2.objects import Glyph
    a, b, sal = Glyph("a"), Glyph("b"), Glyph("c")
    for gl, ks in ((a, ID.unir(cs)), (b, [corte])):
        pen = gl.getPen()
        for c in ks:
            for op, x in c:
                getattr(pen, op)(*[(round(u), round(v)) for u, v in x])
    BooleanOperationManager.difference(list(a.contours), list(b.contours), sal.getPointPen())
    rec = RecordingPen()
    sal.draw(rec)
    return ID._normal(P, P.H.contours_of(rec.value))


def cambio(a, b):
    """Área en que difieren dos dibujos."""
    import pyclipper
    from contornos import _flatten
    pc = pyclipper.Pyclipper()
    for cs, papel in ((a, pyclipper.PT_SUBJECT), (b, pyclipper.PT_CLIP)):
        for c in cs:
            try:
                pc.AddPath([(round(x * 64), round(y * 64)) for x, y in _flatten(c)], papel, True)
            except pyclipper.ClipperException:
                pass
    try:
        r = pc.Execute(pyclipper.CT_XOR, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    except pyclipper.ClipperException:                 # sin medida: que no pase por un retoque
        return float("inf")
    return abs(sum(pyclipper.Area(x) for x in r)) / 4096


def _se_tocan(a, b, aire=0):
    import pathops
    x = _ruta([[(op, tuple((u + aire, v) for u, v in p)) for op, p in c] for c in a])
    try:
        return abs(pathops.op(x, _ruta(b), pathops.PathOp.INTERSECTION).area) > 1
    except pathops.PathOpsError:
        return False


def separar(P, cs, piezas):
    """Aparta las piezas que se pegaron, de izquierda a derecha o de arriba abajo. None si no basta."""
    gs = [[cs[i] for i in g] for g in P.grupos(cs)]
    if len(gs) < piezas or len(gs) > 6:
        return None
    caja = P.H.bounds
    a, b = caja(gs[0]), caja(gs[1])
    vertical = min(a[2], b[2]) - max(a[0], b[0]) > .7 * min(a[2] - a[0], b[2] - b[0])
    gs.sort(key=lambda g: -caja(g)[3] if vertical else caja(g)[0])
    hechas = [gs[0]]
    for g in gs[1:]:
        for _ in range(40):
            if not any(_se_tocan(h, g, 0 if vertical else 14) or _se_tocan(h, g) for h in hechas):
                break
            g = P._mover(g, 0, -6) if vertical else P._mover(g, 6)
        else:
            return None
        hechas.append(g)
    return [c for g in hechas for c in g]


def limpiar(P, cs):
    """limpiar en dos pasadas: al quitar un nodo puede quedar otro de más o un lazo de una unidad."""
    for _ in range(2):
        cs = [c for c in _limpiar(P, cs) if ID.tinta([c]) > 40]
    return cs


def _limpiar(P, cs):
    """Contornos fundidos, sin defectos y sin nodos de más: ni encimados, ni en medio de una recta, ni curvas
    planas. El dibujo no se mueve más de una unidad."""
    if not cs:
        return cs
    f = forma(cs)
    if f[0] + f[1] != len(cs) or f[2] or any(cruces(c) for c in cs):
        cs = ID._normal(P, ID.unir(cs, MINI)) or cs
    out = []
    for c in cs:
        pts, segs = [], []                             # nodos y, para cada uno, el tramo que sale de él
        for op, a in c:
            a = [(round(x), round(y)) for x, y in a]
            if op == "moveTo":
                pts.append(a[0])
            elif op == "lineTo":
                segs.append(None)
                pts.append(a[0])
            elif op == "curveTo":
                segs.append((a[0], a[1]))
                pts.append(a[2])
        if pts[0] == pts[-1] and len(pts) > 1:
            pts.pop()
        else:
            segs.append(None)
        cambio = True
        while cambio and len(pts) > 3:
            cambio = False
            n = len(pts)
            for i in range(n):
                p, q, s = pts[i], pts[(i + 1) % n], segs[i]
                d = max(abs(p[0] - q[0]), abs(p[1] - q[1]))
                if s and (all(_lejos(h, p, q) < .7 for h in s) if d else all(_lejos(h, p, q) < 2 for h in s)):
                    segs[i] = s = None
                    cambio = True
                if d <= 1 and s is None:                   # nodo encimado
                    j = (i + 1) % n
                    segs[i] = segs[j]                      # del nodo que queda sale el tramo del que se quita
                    pts.pop(j)
                    segs.pop(j)
                    cambio = True
                    break
                r = pts[(i + 2) % n]
                recto = s is None and segs[(i + 1) % n] is None
                pua = recto and not _avanza(p, q, r) and min(_lejos(r, p, q), _lejos(p, q, r)) < 1.3      # va y vuelve sobre sí mismo
                if pua or recto and _lejos(q, p, r) < .6 and _avanza(p, q, r):
                    pts.pop((i + 1) % n)                   # nodo en medio de una recta o en una púa
                    segs.pop((i + 1) % n)
                    cambio = True
                    break
        r = [("moveTo", (pts[0],))]
        for i, s in enumerate(segs):
            q = pts[(i + 1) % len(pts)]
            if s:
                r.append(("curveTo", (*s, q)))
            elif i < len(segs) - 1:
                r.append(("lineTo", (q,)))
        out.append(r + [("closePath", ())])
    return out


def _lejos(p, a, b):
    """Distancia de p a la recta a–b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    largo = (dx * dx + dy * dy) ** .5
    if not largo:
        return ((p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2) ** .5
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / largo
    fuera = max(0, -t, t - largo)
    return max(abs((p[0] - a[0]) * dy - (p[1] - a[1]) * dx) / largo, fuera)


def _avanza(a, b, c):
    return (b[0] - a[0]) * (c[0] - b[0]) + (b[1] - a[1]) * (c[1] - b[1]) > 0


JUNTAS = {"fi": ("f", "i"), "fl": ("f", "l"), "ij": ("i", "j"), "IJ": ("I", "J"), "ij.sc": ("i.sc", "j.sc")}


def juntar(P, n, g, adv, ref, ref_adv):
    """Dos letras en un glifo, con las letras de este estilo y la distancia que llevan en el dibujado."""
    a, b = JUNTAS[n]
    caja = P.H.bounds
    dx = caja(ref[n])[2] - caja(ref[b])[2] - (caja(ref[n])[0] - caja(ref[a])[0]) - ref_adv[a] + adv[a]
    piezas = max(forma(ref[n])[0], forma(ref[a])[0] + forma(ref[b])[0] if a[0] in "iI" else 0)      # fi y fl pueden tocarse; ij no
    for _ in range(30):
        cs = g[a] + P._mover(g[b], dx)
        f = forma(cs)
        if f[0] >= piezas:
            break
        dx += 6
    return cs, dx + adv[b]


def aligerar(cs, ref, r):
    """Último recurso: el mayor peso con el que el glifo conserva todas sus partes (® ß en los pesos altos)."""
    if [[op for op, _ in c] for c in cs] != [[op for op, _ in c] for c in ref]:
        return None
    hallado = None
    for t in (.97, .94, .9, .85, .8, .75, .7, .65, .6, .55, .5, .45, .4):
        x = [[(op, tuple((v[0] + t * (u[0] - v[0]), v[1] + t * (u[1] - v[1])) for u, v in zip(a, b))) for (op, a), (_, b) in zip(c, d)]
             for c, d in zip(cs, ref)]
        if forma(x)[:2] == r[:2]:
            if hallado:                                    # un paso más: que el hueco se vea, no que apenas exista
                return x
            hallado = x
    return hallado


def pulir(P, g, adv, ref, ref_adv, asta, propias=()):
    """(contornos, avances, {glifo: qué se corrigió}). ref: contornos del estilo dibujado; None = solo defectos."""
    g, adv, notas = dict(g), dict(adv), {}
    H = P.H
    for n, cs in list(g.items()):
        if not cs or n in propias:
            continue
        if ref and ref.get(n):
            hecho = []
            for que, f in (("punto redondo", lambda c, r: puntos_redondos(P, c, r)), ("remate", remates_enteros), ("trazo cruzado", reparar),
                           ("aire entre remates", lambda c, r: pies(P, c, r) if asta > ASTA_NEGRA else (c, False))):
                nuevo, si = f(cs, ref[n])
                if si and (que in ("aire entre remates", "punto redondo") or cambio(cs, nuevo) < 1200):      # una reparación es un retoque, no otro dibujo
                    cs = nuevo
                    hecho.append(que)
            if hecho:
                g[n], notas[n] = cs, "; ".join(hecho)
        f = forma(cs)
        r = forma(ref[n]) if ref and ref.get(n) else None
        nuevo, que = None, None
        if n in JUNTAS and r and all(g.get(x) and ref.get(x) for x in JUNTAS[n]):
            g[n], adv[n] = juntar(P, n, g, adv, ref, ref_adv)
            f = forma(g[n])
        elif r and f[0] < r[0] and n not in FUNDIDAS:
            nuevo, que = separar(P, cs, r[0]), "piezas separadas"
        elif r and f[1] > r[1] and f[0] == r[0]:
            for w in (1.02, 1.04, 1.06, 1.08, 1.1, 1.13, 1.16):
                x = P.F.propuesta(P.F._normal(cs), asta, asta, w)
                y = forma(x)
                if y[1] <= r[1] and y[0] == r[0]:
                    nuevo, que = x, f"ensanchada {round(w * 100 - 100)} %"
                    break
        if nuevo:
            a, b = H.bounds(cs), H.bounds(nuevo)
            nuevo = P._mover(nuevo, a[0] - b[0])
            adv[n] += (b[2] - b[0]) - (a[2] - a[0])
            g[n], notas[n] = nuevo, "; ".join(x for x in (notas.get(n), que) if x)
            f = forma(nuevo)
        if r and f[:2] != r[:2] and n not in FUNDIDAS and n not in JUNTAS:
            claro = aligerar(cs, ref[n], r)
            if claro:
                g[n], notas[n] = claro, "; ".join(x for x in (notas.get(n), "menos peso para no cerrarse") if x)
                f = forma(claro)
        if f[2]:
            limpio = ID._normal(P, ID.unir(g[n], MINI))
            if limpio:
                g[n] = limpio
                notas[n] = "; ".join(x for x in (notas.get(n), "unión limpia") if x)
    return g, adv, notas
