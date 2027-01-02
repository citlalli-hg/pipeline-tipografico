"""Familia tipográfica: de un estilo dibujado a varios pesos (ver docs/familia.md).

    python pipeline/scripts/15_familia.py medir
        → en qué peso cae el dibujo, comparado con familias serif de texto publicadas

    python pipeline/scripts/15_familia.py maestros [Estilo ...] [--notas notas.json]
        → hojas/familia/<Estilo>/: propuesta de cada maestro extremo en hojas SVG, para
          corregirla a mano en Affinity. No reemplaza una hoja que ya existe (--forzar).
          --notas añade avisos en rojo por glifo (mismo formato que 14_correcciones.py; no se importan).

    python pipeline/scripts/15_familia.py construir [--salida CARPETA]
        → proofs/familia/: un OTF por estilo, la fuente variable y el informe familia.md

Cómo funciona:
  1. El dibujo es un maestro. Los estilos con el asta más fina y más gruesa son los otros dos.
  2. Cada maestro extremo nace de una propuesta automática que mueve cada borde según el
     grosor local del trazo (propuesta()). Conserva alturas, sobresaltos y esqueleto, y tiene
     los mismos nodos que el dibujo.
  3. Si existe hojas/familia/<Estilo>/, manda lo corregido a mano.
  4. Los estilos intermedios se interpolan entre maestros; no se dibujan.

Los estilos se definen en proyecto.py (ESTILOS y ESTILO_DIBUJO). Solo usa fontTools.
"""
import importlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

H = importlib.import_module("11_hojas")
K = importlib.import_module("14_correcciones")

HOJAS_FAMILIA = C.ROOT / "hojas" / "familia"

# Asta de la n / altura de x (%), medida en Crimson Pro, EB Garamond, Libre Baskerville, Literata,
# Lora, Merriweather, Newsreader, PT Serif y Source Serif 4 (Fontsource, diciembre de 2026).
REFERENCIA = {"serif": {"Regular": (17, 19), "Medium": (20, 22), "SemiBold": (22, 27), "Bold": (26, 33)},
              # nueve sans humanistas de texto, las de referencias_micro_sans.json (docs/familia.md)
              "sans": {"Regular": (15, 18), "Medium": (18, 21), "SemiBold": (21, 25), "Bold": (24, 30)}}[C.CLASE]


# --- Geometría -------------------------------------------------------------------------------

def _nodos(ctr, fundir=True):
    """Contorno → (puntos sobre la curva, segmentos). segmento i va del punto i al i+1:
    None si es recta, (h0, h1) si es curva."""
    pts, segs = [], []
    for op, a in ctr:
        if op == "moveTo":
            pts.append(a[0])
        elif op == "lineTo":
            segs.append(None)
            pts.append(a[0])
        elif op == "curveTo":
            segs.append((a[0], a[1]))
            pts.append(a[2])
        elif op == "qCurveTo":
            raise ValueError("contornos cuadráticos: parte de un OTF con curvas cúbicas")
    if math.dist(pts[0], pts[-1]) < 0.5 and len(pts) > 1:
        pts.pop()
    else:
        segs.append(None)
    # nodos encimados (menos de 1,5 unidades): se funden, porque no tienen dirección propia
    i = 0
    while fundir and len(pts) > 3 and i < len(pts):
        j = (i + 1) % len(pts)
        if math.dist(pts[i], pts[j]) < 1.5:
            del segs[i]
            del pts[j if j else i]                # al dar la vuelta se quita el último, no el primero
            i = 0
        else:
            i += 1
    return pts, segs


def _contorno(pts, segs):
    out = [("moveTo", (pts[0],))]
    n = len(pts)
    for i, s in enumerate(segs):
        q = pts[(i + 1) % n]
        if s is None:
            if i < n - 1:
                out.append(("lineTo", (q,)))
        else:
            out.append(("curveTo", (s[0], s[1], q)))
    out.append(("closePath", ()))
    return out


def _en(p0, s, p1, t):
    """Punto y tangente de un segmento en t."""
    if s is None:
        return ((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t), (p1[0] - p0[0], p1[1] - p0[1]))
    u = 1 - t
    c = [p0, s[0], s[1], p1]
    p = tuple(u**3 * c[0][k] + 3*u*u*t * c[1][k] + 3*u*t*t * c[2][k] + t**3 * c[3][k] for k in (0, 1))
    d = tuple(u*u * (c[1][k] - c[0][k]) + 2*u*t * (c[2][k] - c[1][k]) + t*t * (c[3][k] - c[2][k]) for k in (0, 1))
    if math.hypot(*d) < 1e-6:
        d = (c[3][0] - c[0][0], c[3][1] - c[0][1])
    return p, d


def _flecha(p0, s, p1):
    """Cuánto se separa un segmento de su cuerda (0 = recta)."""
    if s is None:
        return 0.0
    m = math.dist(p0, p1) or 1
    return max(abs((h[0] - p0[0]) * (p1[1] - p0[1]) - (h[1] - p0[1]) * (p1[0] - p0[0])) / m for h in s) * 0.75


def _aristas(glifo):
    """Todos los bordes del glifo como segmentos rectos, para lanzar rayos."""
    out = []
    for pts, segs in glifo:
        n = len(pts)
        for i, s in enumerate(segs):
            p0, p1 = pts[i], pts[(i + 1) % n]
            pasos = 1 if s is None else 24
            prev = p0
            for j in range(1, pasos + 1):
                q = _en(p0, s, p1, j / pasos)[0]
                out.append((prev, q))
                prev = q
    return out


def _cortes(o, d, aristas):
    """Distancias ordenadas a las que el rayo o + t·d cruza el glifo."""
    ts = []
    for (ax, ay), (bx, by) in aristas:
        ex, ey = bx - ax, by - ay
        det = d[0] * ey - d[1] * ex
        if abs(det) < 1e-12:
            continue
        t = ((ax - o[0]) * ey - (ay - o[1]) * ex) / det
        v = ((ax - o[0]) * d[1] - (ay - o[1]) * d[0]) / det
        if t > 1e-6 and 0 <= v < 1:
            ts.append(t)
    return sorted(ts)


def _grosor(p, tan, aristas):
    """(grosor del trazo en p, normal hacia fuera, punto opuesto)."""
    m = math.hypot(*tan) or 1
    n = (-tan[1] / m, tan[0] / m)
    e = 0.6                                  # más que el error de aproximar la curva con rectas
    dentro = (p[0] + n[0] * e, p[1] + n[1] * e)
    ts = _cortes(dentro, n, aristas)
    if len(ts) % 2 == 0:                      # ese lado es blanco: la tinta está del otro
        n = (-n[0], -n[1])
        dentro = (p[0] + n[0] * e, p[1] + n[1] * e)
        ts = _cortes(dentro, n, aristas)
    t = (ts[0] + e) if ts else 1e4
    return t, (-n[0], -n[1]), (p[0] + n[0] * t, p[1] + n[1] * t)


# --- Propuesta automática de un maestro ----------------------------------------------------------

def grosor_nuevo(t, s0, s1):
    """Grosor que toca en el peso nuevo (asta s0 → s1) a un trazo que hoy mide t.
    El asta cambia entera; cuanto más fino es el trazo, menos cambia (así el contraste no se
    dispara). Al aligerar, ningún filete baja de FILETE_MIN."""
    k = s1 / s0
    f = min(1.0, max(0.0, (t - 0.30 * s0) / (0.65 * s0)))
    nuevo = t * k ** (0.45 + 0.55 * f)
    return max(nuevo, min(t, C.FILETE_MIN)) if k < 1 else nuevo


def _encierra(c, caja):
    """¿La caja cabe entera dentro del contorno? (una contraforma pequeña no es un punto)"""
    b = H.bounds([_contorno(*c)])
    return b[0] < caja[0] and b[1] < caja[1] and b[2] > caja[2] and b[3] > caja[3]


def _zonas(glifo_bounds):
    z = [0, C.X_HEIGHT, C.CAP_HEIGHT, C.ASCENDER, C.DESCENDER, glifo_bounds[1], glifo_bounds[3]]
    return lambda y: any(abs(y - v) <= 14 for v in z)


def propuesta(contornos, s0, s1, ancho=1.0, mapa=None):
    """Glifo en otro peso, con los mismos nodos. `ancho` lo ensancha sin engordar las astas.
    mapa: grosor de hoy → grosor nuevo, si no es el de grosor_nuevo (claves.py)."""
    mapa = mapa or (lambda t: grosor_nuevo(t, s0, s1))
    base = [_nodos(c) for c in contornos]
    if not base:
        return []
    b = H.bounds(contornos)
    zona = _zonas(b)
    esc = lambda p: (b[0] + (p[0] - b[0]) * ancho, p[1])  # noqa: E731
    glifo = [([esc(p) for p in pts], [s and (esc(s[0]), esc(s[1])) for s in segs]) for pts, segs in base]
    ar0, ar1 = _aristas(base), _aristas(glifo)
    asta = (s1 - s0) / 2                       # lo que se mueve cada borde de un asta
    limite = 1.45 * s0

    def mover(ci, i, t):
        """Desplazamiento (escalar, hacia fuera) y normal del borde i del contorno ci en t."""
        (p0s, s0s), (p1s, s1s) = base[ci], glifo[ci]
        n = len(p0s)
        p, d = _en(p0s[i], s0s[i], p0s[(i + 1) % n], t)
        q, e = _en(p1s[i], s1s[i], p1s[(i + 1) % n], t)
        g0, _, _ = _grosor(p, d, ar0)
        g1, nor, op = _grosor(q, e, ar1)
        vert = nor[1] ** 2                     # 1 = borde horizontal, 0 = borde vertical
        if g0 > limite:                        # no es un trazo: punta de remate, corte de vértice…
            return asta * C.ARRASTRE_REMATE * (1 - vert), nor, g0
        dif = mapa(g0) - g1
        if zona(q[1]):
            h = 0.0                            # el borde sobre la línea no se mueve…
        elif zona(op[1]):
            h = dif                            # …y el de enfrente absorbe todo el cambio
        else:
            h = dif / 2
        return (1 - vert) * dif / 2 + vert * h, nor, g0

    out = []
    for ci, (pts, segs) in enumerate(glifo):
        n = len(pts)
        x0, y0, x1, y1 = H.bounds([_contorno(*base[ci])])
        hueco = any(cj != ci and _encierra(base[cj], (x0, y0, x1, y1)) for cj in range(len(base)))
        if len(base) > 1 and not hueco and max(x1 - x0, y1 - y0) < 1.5 * s0:     # punto: crece parejo desde su centro
            d0 = max(x1 - x0, y1 - y0)
            f = 1 + 0.75 * (grosor_nuevo(d0, s0, s1) / d0 - 1)
            cx, cy = b[0] + ((x0 + x1) / 2 - b[0]) * ancho, (y0 + y1) / 2
            m0 = (x0 + x1) / 2
            punto = lambda p: (cx + (p[0] - m0) * f, cy + (p[1] - cy) * f)  # noqa: B023, E731
            out.append(_contorno([punto(p) for p in base[ci][0]],
                                 [q and (punto(q[0]), punto(q[1])) for q in base[ci][1]]))
            continue
        # desplazamiento de cada borde: rectas, uno solo (mediana); curvas, uno en cada extremo
        ini, fin, canto, costado = [], [], [], set()
        for i, s in enumerate(segs):
            corto = math.dist(pts[i], pts[(i + 1) % n]) < 0.4 * s0
            canto.append(False)
            if s is None or corto or _flecha(pts[i], s, pts[(i + 1) % n]) < 4:
                ms = [mover(ci, i, t) for t in (0.12, 0.3, 0.5, 0.7, 0.88)]
                m = sorted(ms, key=lambda r: r[0])[2]
                fino = min(ms, key=lambda r: r[2])
                if fino[2] < 0.6 * s0 and any(r[2] > limite for r in ms):   # costado de un remate vertical (E, T, z)
                    m = fino
                    if not corto:
                        costado.add(i)
                if corto and abs(m[1][0]) > 0.8:           # canto de un remate: va con el asta
                    m = (asta * C.ARRASTRE_REMATE, (math.copysign(1, m[1][0]), 0.0), m[2])
                    canto[i] = True
                elif corto and 0.2 * s0 < math.dist(pts[i], pts[(i + 1) % n]) < m[2] / 1.5:
                    m = (0.0, m[1], m[2])                  # extremo de un terminal: conserva su largo
                ini.append(m)
                fin.append(m)
            else:
                ini.append(mover(ci, i, 0.04))
                fin.append(mover(ci, i, 0.96))
        for i in costado:                          # el costado entero se mueve junto, hasta la esquina
            for j in ((i - 1) % n, (i + 1) % n):
                if canto[j] and ini[j][1][0] * ini[i][1][0] > 0.8:
                    ini[j] = fin[j] = ini[i]
        nuevos, liso = [], []
        for i in range(n):
            j = (i - 1) % n
            _, ta = _en(pts[j], segs[j], pts[i], 1)
            _, tb = _en(pts[i], segs[i], pts[(i + 1) % n], 0)
            ang = math.degrees(math.atan2(ta[0] * tb[1] - ta[1] * tb[0], ta[0] * tb[0] + ta[1] * tb[1]))
            (da, na), (db, nb) = fin[j][:2], ini[i][:2]
            p = pts[i]
            if abs(ang) < 14:                  # nodo liso: manda la recta, si la hay
                if canto[j]:
                    d, nn = da, na
                elif canto[i]:
                    d, nn = db, nb
                elif segs[j] is None and segs[i] is not None:
                    d, nn = da, na
                elif segs[i] is None and segs[j] is not None:
                    d, nn = db, nb
                else:
                    d, nn = (da + db) / 2, (na[0] + nb[0], na[1] + nb[1])
                m = math.hypot(*nn) or 1
                q = (p[0] + d * nn[0] / m, p[1] + d * nn[1] / m)
            else:                              # esquina: cruce de los dos bordes desplazados
                det = na[0] * nb[1] - na[1] * nb[0]
                if abs(det) < 0.2:
                    q = (p[0] + (da * na[0] + db * nb[0]) / 2, p[1] + (da * na[1] + db * nb[1]) / 2)
                else:
                    dx, dy = (da * nb[1] - db * na[1]) / det, (db * na[0] - da * nb[0]) / det
                    tope = 3.2 * max(abs(da), abs(db), 0.01)
                    m = math.hypot(dx, dy)
                    if m > tope:
                        dx, dy = dx * tope / m, dy * tope / m
                    q = (p[0] + dx, p[1] + dy)
            nuevos.append(q)
            liso.append(abs(ang) < 9)
        # cortes cortos sobre una línea (vértices de v, w, A…): ni desaparecen ni se vuelven planos
        for i in range(n):
            k = (i + 1) % n
            a, c = pts[i], pts[k]
            largo = c[0] - a[0]
            if abs(largo) < 0.6 * s0 and abs(c[1] - a[1]) < 0.5 * abs(largo) and zona(a[1]) and zona(c[1]) and abs(largo) > 8:
                q0, q1 = nuevos[i], nuevos[k]
                ahora = (q1[0] - q0[0]) / largo
                debe = min(1.5, max(0.6, ahora))
                aj = (debe - ahora) * largo / 2
                nuevos[i], nuevos[k] = (q0[0] - aj, q0[1]), (q1[0] + aj, q1[1])
        # asas: siguen a sus nodos, eje por eje (las asas H/V siguen siendo H/V)
        sn = []
        for i, s in enumerate(segs):
            if s is None:
                sn.append(None)
                continue
            p0, p1, q0, q1 = pts[i], pts[(i + 1) % n], nuevos[i], nuevos[(i + 1) % n]
            f = []
            for k in (0, 1):
                v = p1[k] - p0[k]
                f.append(min(1.7, max(0.4, (q1[k] - q0[k]) / v)) if abs(v) > 12 else 1.0)
            sn.append((tuple(q0[k] + (s[0][k] - p0[k]) * f[k] for k in (0, 1)),
                       tuple(q1[k] + (s[1][k] - p1[k]) * f[k] for k in (0, 1))))
        # los nodos lisos siguen lisos
        for i in range(n):
            j = (i - 1) % n
            if not liso[i] or (sn[i] is None and sn[j] is None):
                continue
            q = nuevos[i]
            va = (q[0] - sn[j][1][0], q[1] - sn[j][1][1]) if sn[j] else (q[0] - nuevos[j][0], q[1] - nuevos[j][1])
            r = nuevos[(i + 1) % n]
            vb = (sn[i][0][0] - q[0], sn[i][0][1] - q[1]) if sn[i] else (r[0] - q[0], r[1] - q[1])
            la, lb = math.hypot(*va), math.hypot(*vb)
            if la < 1 or lb < 1:
                continue
            if sn[j] is None:
                u = (va[0] / la, va[1] / la)
            elif sn[i] is None:
                u = (vb[0] / lb, vb[1] / lb)
            else:
                u = (va[0] / la + vb[0] / lb, va[1] / la + vb[1] / lb)
                m = math.hypot(*u) or 1
                u = (u[0] / m, u[1] / m)
            if sn[j]:
                sn[j] = (sn[j][0], (q[0] - u[0] * la, q[1] - u[1] * la))
            if sn[i]:
                sn[i] = ((q[0] + u[0] * lb, q[1] + u[1] * lb), sn[i][1])
        out.append(_contorno(nuevos, sn))
    return _repasar(base, out, s0, mapa)


def _repasar(base, contornos, s0, mapa, vueltas=8):
    """Uniones de arcos con astas (n, h, m, u, b, d, p, q): si el arco quedó más fino de lo que
    le toca, la unión se desliza sobre el borde del asta, con su asa. La forma no cambia."""
    ar0 = _aristas(base)
    metas = []
    for ci, (pts, segs) in enumerate(base):
        n = len(pts)
        recta = [_flecha(pts[i], segs[i], pts[(i + 1) % n]) < 4 for i in range(n)]
        for i in range(n):
            if recta[i] or math.dist(pts[i], pts[(i + 1) % n]) < 1.1 * s0:
                continue
            for k, vecino, ts in ((0, (i - 1) % n, (0.12, 0.22, 0.32)), (1, (i + 1) % n, (0.88, 0.78, 0.68))):
                a, b = pts[vecino], pts[(vecino + 1) % n]
                if not recta[vecino] or math.dist(a, b) < 0.25 * s0:
                    continue
                _, d = _en(pts[i], segs[i], pts[(i + 1) % n], k)
                m = math.hypot(*d) * math.dist(a, b) or 1
                if abs((d[0] * (b[0] - a[0]) + d[1] * (b[1] - a[1])) / m) > 0.97:
                    continue                                       # nodo liso: no es una unión
                g = [_grosor(*_en(pts[i], segs[i], pts[(i + 1) % n], t), ar0)[0] for t in ts]
                if min(g) < 0.62 * s0:
                    q = g.index(min(g))
                    metas.append((ci, i, k, vecino, ts[q], mapa(g[q])))
    gl = [_nodos(c, False) for c in contornos]
    for _ in range(vueltas):
        ar = _aristas(gl)
        for ci, i, k, vecino, t, meta in metas:
            pts, segs = gl[ci]
            n = len(pts)
            g, nor, _ = _grosor(*_en(pts[i], segs[i], pts[(i + 1) % n], t), ar)
            falta = meta - g
            if not 0.5 < falta < 0.5 * s0:
                continue
            a, b = pts[vecino], pts[(vecino + 1) % n]
            m = math.dist(a, b)
            u = ((b[0] - a[0]) / m, (b[1] - a[1]) / m)
            c = u[0] * nor[0] + u[1] * nor[1]
            if abs(c) < 0.25:
                continue
            e = max(-0.12 * s0, min(0.12 * s0, falta / 2 / c)) * 0.7
            dx, dy = u[0] * e, u[1] * e
            nodo = i if k == 0 else (i + 1) % n
            pts[nodo] = (pts[nodo][0] + dx, pts[nodo][1] + dy)
            par = list(segs[i])
            par[k] = (par[k][0] + dx, par[k][1] + dy)
            segs[i] = tuple(par)
    return [_contorno(*c) for c in gl]


# --- Lectura del dibujo --------------------------------------------------------------------------------

def _normal(contornos, fundir=True):
    """Mismo formato en todos los maestros: nodos sin repetir y cierre explícito."""
    return [_contorno(*_nodos(c, fundir)) for c in contornos]


def _con_extremos(cs):
    """Contraformas con un nodo en cada extremo que les falte: sin él, una curva muy larga no se
    puede adelgazar por el medio. La forma no cambia; los exteriores no se tocan."""
    from fontTools.misc.bezierTools import splitCubicAtT
    base = [_nodos(c) for c in cs]
    out = []
    for i, (pts, segs) in enumerate(base):
        x0, y0, x1, y1 = H.bounds([cs[i]])
        if not any(j != i and _encierra(base[j], (x0, y0, x1, y1)) for j in range(len(base))):
            out.append(cs[i])
            continue
        np, ns, n = [], [], len(pts)
        for k, s in enumerate(segs):
            np.append(pts[k])
            if s is None:
                ns.append(None)
                continue
            q, ts = [pts[k], *s, pts[(k + 1) % n]], set()
            for e in (0, 1):
                a, b, c, d = (p[e] for p in q)
                A, B, D = -a + 3 * b - 3 * c + d, 2 * (a - 2 * b + c), b - a
                if abs(A) < 1e-9:
                    r = [-D / B] if abs(B) > 1e-9 else []
                else:
                    disc = B * B - 4 * A * D
                    r = [(-B + z * math.sqrt(disc)) / (2 * A) for z in (1, -1)] if disc >= 0 else []
                ts |= {round(t, 4) for t in r if 0.12 < t < 0.88}
            trozos = splitCubicAtT(*q, *sorted(ts)) if ts else [q]
            for z, w in enumerate(trozos):
                if z:
                    np.append(tuple(w[0]))
                ns.append((tuple(w[1]), tuple(w[2])))
        out.append(_contorno(np, ns))
    return out


def dibujo():
    """({glifo: contornos}, {glifo: (lado izq., lado der.)}, {glifo: unicode}) del estilo dibujado.
    Sale de hojas/semilla/ si hay ESPACIADO para sus glifos; si no, de la fuente compilada."""
    man = K._manifiesto(K.SEMILLA)
    if man and C.ESPACIADO:
        H.FAMILIAS.update(H.FAMILIAS_SEMILLA)
        g = {}
        for fam in H.FAMILIAS_SEMILLA:
            ruta = K.SEMILLA / f"{fam}.svg"
            if ruta.exists():
                g.update({n: cs for n, cs in H.leer_hoja(ruta, man["anchos"])[0].items() if cs and n in C.ESPACIADO})
        if g:
            lados = {}
            for n in g:
                L = C.LADOS_MAY if n[:1].isupper() else C.LADOS_MIN
                lados[n] = tuple(L.get(v, v) for v in C.ESPACIADO[n])
            from fontTools.agl import toUnicode
            return {n: _con_extremos(_normal(c)) for n, c in g.items()}, lados, {n: ord(toUnicode(n)) for n in g if "." not in n and len(toUnicode(n)) == 1}
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    src = C.FONT_OTF if C.FONT_OTF.exists() else C.ESTABLE_OTF
    t = TTFont(str(src))
    gs, cmap = t.getGlyphSet(), {n: u for u, n in t.getBestCmap().items()}
    g, lados = {}, {}
    for n in t.getGlyphOrder():
        pen = DecomposingRecordingPen(gs)
        gs[n].draw(pen)
        cs = H.contours_of(pen.value)
        if cs and n != ".notdef":
            g[n] = _normal(cs)
            b = H.bounds(cs)
            lados[n] = (b[0], t["hmtx"][n][0] - b[2])
    return g, lados, {n: cmap[n] for n in g if n in cmap}


def medida_n(contornos):
    """(asta, contraforma) de la n a 0,4 de la altura de x."""
    ar = _aristas([_nodos(c) for c in contornos])
    ts = _cortes((-5000, C.X_HEIGHT * 0.4 + 0.013), (1, 0), ar)
    return ts[1] - ts[0], ts[2] - ts[1]


# --- Maestros y estilos -------------------------------------------------------------------------------

def estilos():
    if not C.ESTILOS or C.ESTILO_DIBUJO not in C.ESTILOS:
        sys.exit("Define ESTILOS y ESTILO_DIBUJO en proyecto.py (ver pipeline/docs/familia.md)")
    e = {n: dict(v) for n, v in C.ESTILOS.items()}
    return dict(sorted(e.items(), key=lambda kv: kv[1]["asta"]))


def nombres_maestros(e):
    n = list(e)
    if C.SEPARADAS:                            # cada estilo es una fuente: todos, y cada uno después de aquellos de los que sale
        orden, faltan = [C.ESTILO_DIBUJO], [x for x in n if x != C.ESTILO_DIBUJO]
        while faltan:
            listos = [x for x in faltan if all(d in orden for d in origen(e, x))]
            if not listos:
                sys.exit(f"«desde» de {', '.join(faltan)} no lleva a {C.ESTILO_DIBUJO}")
            orden += listos
            faltan = [x for x in faltan if x not in listos]
        return orden
    return [x for x in dict.fromkeys([n[0], C.ESTILO_DIBUJO, n[-1]])]


def origen(e, estilo):
    """De qué estilo sale otro: («Bold»,) o, para prolongar un cambio, («Regular», «Light»)."""
    d = e[estilo].get("desde", C.ESTILO_DIBUJO)
    return (d,) if isinstance(d, str) else tuple(d)


def hojas_de(estilo):
    """Glifos corregidos a mano de un maestro: {glifo: contornos}."""
    carpeta = HOJAS_FAMILIA / estilo
    man = K._manifiesto(carpeta)
    if not man:
        return {}
    H.FAMILIAS.update(H.FAMILIAS_SEMILLA)
    H._cargar_extras(man)
    out = {}
    for fam in man["familias"]:
        ruta = carpeta / f"{fam}.svg"
        if ruta.exists():
            # sin fundir nodos: en un maestro corregido dos nodos pueden quedar juntos a propósito
            out.update({n: _normal(cs, False) for n, cs in H.leer_hoja(ruta, man["anchos"])[0].items() if cs})
    return out


def compatible(a, b):
    """¿Mismos contornos, nodos y tipo de segmento? (condición para interpolar)"""
    return [[(op, len(x)) for op, x in c] for c in a] == [[(op, len(x)) for op, x in c] for c in b]


def maestros(e, g, solo_propuesta=False):
    """({estilo: {glifo: contornos}}, avisos)."""
    if "n" not in g:
        sys.exit("falta la n: es la letra con que se mide el asta")
    asta0 = medida_n(g["n"])[0]
    if abs(asta0 - e[C.ESTILO_DIBUJO]["asta"]) > 3:
        print(f"AVISO: el asta de la n mide {asta0:.0f}, no {e[C.ESTILO_DIBUJO]['asta']} como dice ESTILOS "
              f"para {C.ESTILO_DIBUJO}: actualízalo en proyecto.py")
    out, avisos = {}, []
    for m in nombres_maestros(e):
        if m == C.ESTILO_DIBUJO:
            out[m] = g
            continue
        prop = {n: propuesta(cs, asta0, e[m]["asta"], e[m].get("ancho", 1.0)) for n, cs in g.items()}
        if not solo_propuesta:
            for n, cs in hojas_de(m).items():
                if n not in g:
                    continue
                if compatible(cs, g[n]):
                    prop[n] = cs
                else:
                    avisos.append(f"{m} · {n}: la corrección tiene otros nodos que el dibujo y no se puede "
                                  "interpolar; se usa la propuesta. Mueve nodos, no los agregues ni los quites.")
        out[m] = prop
    return out, avisos


def _mezcla(a, b, t):
    return [[(op, tuple((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(x, y)))
             for (op, x), (_, y) in zip(c, d)] for c, d in zip(a, b)]


def _lados(glifos, g, lados, f=None):
    """Lados del maestro: siguen a la contraforma de la n (más negra → más junta), o a `f`."""
    f = f or (medida_n(glifos["n"])[1] / medida_n(g["n"])[1]) ** 0.8
    return {n: (l * f if l > 0 else l, r * f if r > 0 else r) for n, (l, r) in lados.items()}


def estilo(nombre, e, ms, lm):
    """(contornos, lados) de un estilo: el maestro o la interpolación entre los dos vecinos."""
    if nombre in ms:
        return ms[nombre], lm[nombre]
    orden = nombres_maestros(e)
    s = e[nombre]["asta"]
    a = [m for m in orden if e[m]["asta"] <= s][-1]
    b = [m for m in orden if e[m]["asta"] >= s][0]
    t = (s - e[a]["asta"]) / (e[b]["asta"] - e[a]["asta"])
    return ({n: _mezcla(ms[a][n], ms[b][n], t) for n in ms[a]},
            {n: tuple(x + (y - x) * t for x, y in zip(lm[a][n], lm[b][n])) for n in lm[a]})


# --- Fuentes ---------------------------------------------------------------------------------------------

def _fuente(nombre, wght, glifos, lados, uni, espacio, kern, ttf=False):
    from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
    from fontTools.fontBuilder import FontBuilder
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.pens.ttGlyphPen import TTGlyphPen
    orden = [".notdef", "space"] + sorted(glifos)
    cs, mt = {}, {}
    for n in orden:
        if n in glifos:
            b, (l, r) = H.bounds(glifos[n]), lados[n]
            dx, ancho = l - b[0], round(l + b[2] - b[0] + r)
        else:
            b, dx, ancho = None, 0, round(espacio) if n == "space" else 500
        pen = TTGlyphPen(None) if ttf else T2CharStringPen(ancho, None)
        for c in glifos.get(n, []):
            for op, a in c:
                getattr(pen, op)(*[(x + dx, y) for x, y in a])
        cs[n] = pen.glyph(dropImpliedOnCurves=False) if ttf else pen.getCharString()
        mt[n] = (ancho, round(b[0] + dx) if b else 0)
    fb = FontBuilder(C.UPM, isTTF=ttf)
    fb.setupGlyphOrder(orden)
    fb.setupCharacterMap({32: "space", **{u: n for n, u in uni.items()}})
    ps = f"{C.FAMILY.replace(' ', '')}-{nombre.replace(' ', '')}"
    if ttf:
        fb.setupGlyf(cs)
    else:
        fb.setupCFF(ps, {"FullName": f"{C.FAMILY} {nombre}", "FamilyName": C.FAMILY, "Weight": nombre}, cs, {})
    fb.setupHorizontalMetrics(mt)
    fb.setupHorizontalHeader(ascent=C.ASCENT, descent=-C.DESCENT)
    ribbi = nombre in ("Regular", "Bold")
    nt = {"familyName": C.FAMILY if ribbi else f"{C.FAMILY} {nombre}", "styleName": nombre if ribbi else "Regular",
          "uniqueFontIdentifier": f"{C.VERSION};{ps}", "fullName": f"{C.FAMILY} {nombre}", "psName": ps,
          "version": f"Version {C.VERSION}", "copyright": C.COPYRIGHT, "designer": C.DESIGNER}
    if not ribbi:
        nt.update(typographicFamily=C.FAMILY, typographicSubfamily=nombre)
    fb.setupNameTable(nt)
    fb.setupOS2(version=4, sTypoAscender=C.ASCENT, sTypoDescender=-C.DESCENT, sTypoLineGap=200, usWinAscent=C.ASCENT + 150,
                usWinDescent=C.DESCENT + 50, sxHeight=C.X_HEIGHT, sCapHeight=C.CAP_HEIGHT, usWeightClass=wght,
                achVendID=C.VENDOR, fsSelection=0x80 | (0x20 if nombre == "Bold" else 0x40 if nombre == "Regular" else 0))
    fb.setupPost()
    fb.font["head"].macStyle = 1 if nombre == "Bold" else 0
    if kern:
        addOpenTypeFeaturesFromString(fb.font, kern)
    return fb.font


def _kern(glifos):
    """kern.fea si todos sus glifos existen; las clases con glifos que faltan se omiten con aviso."""
    if not C.KERN_FEA.exists():
        return None
    import re
    fea = C.KERN_FEA.read_text(encoding="utf-8")
    clases = {n: v.split() for n, v in re.findall(r"@(\w+) = \[([^\]]*)\];", fea)}
    faltan = {n for n, v in clases.items() if any(x not in glifos for x in v)}
    lineas = [ln for ln in fea.splitlines() if not any(f"@{n} " in ln or f"@{n};" in ln for n in faltan)]
    return "\n".join(lineas)


def _cuadraticas(ms):
    """Curvas cúbicas → cuadráticas con el mismo número de puntos en todos los maestros."""
    from fontTools.cu2qu import curves_to_quadratic
    nombres = list(ms)
    out = {m: {} for m in nombres}
    for n in ms[nombres[0]]:
        nuevos = {m: [] for m in nombres}
        for ctrs in zip(*(ms[m][n] for m in nombres)):
            res = {m: [] for m in nombres}
            pos = [None] * len(nombres)
            for ops in zip(*ctrs):
                if ops[0][0] == "curveTo":
                    q = curves_to_quadratic([(pos[i], *ops[i][1]) for i in range(len(nombres))], [0.6] * len(nombres))
                    for m, c in zip(nombres, q):
                        res[m].append(("qCurveTo", tuple(c[1:])))
                else:
                    for m, o in zip(nombres, ops):
                        res[m].append(o)
                pos = [o[1][-1] if o[1] else pos[i] for i, o in enumerate(ops)]
            for m in nombres:
                nuevos[m].append(res[m])
        for m in nombres:
            out[m][n] = nuevos[m]
    return out


def variable(e, ms, lm, uni, kern, carpeta):
    """Fuente variable (eje wght) con los maestros, si son compatibles."""
    from fontTools import varLib
    from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
    ds = DesignSpaceDocument()
    eje = AxisDescriptor()
    eje.tag, eje.name = "wght", "Weight"
    ps = nombres_maestros(e)
    qs = _cuadraticas({m: ms[m] for m in ps})
    # el eje interno es el asta; el externo, wght. Así cada estilo cae donde dice su asta.
    eje.map = [(v["wght"], v["asta"]) for v in e.values()]
    eje.minimum, eje.default, eje.maximum = e[ps[0]]["wght"], e[C.ESTILO_DIBUJO]["wght"], e[ps[-1]]["wght"]
    ds.addAxis(eje)
    for m in ps:
        s = SourceDescriptor()
        s.name, s.location = m, {"Weight": e[m]["asta"]}
        s.font = _fuente(m, e[m]["wght"], qs[m], lm[m], uni, C.ESPACIO_PALABRA, kern, ttf=True)
        s.path = str(carpeta / f"{m}.ttf")
        ds.addSource(s)
    for n, v in e.items():
        i = InstanceDescriptor()
        i.familyName, i.styleName, i.location = C.FAMILY, n, {"Weight": v["asta"]}
        ds.addInstance(i)
    vf, *_ = varLib.build(ds)
    ruta = carpeta / f"{C.FAMILY.replace(' ', '')}[wght].ttf"
    vf.save(str(ruta))
    return ruta


# --- Órdenes ------------------------------------------------------------------------------------------------

def _escala(asta):
    r = 100 * asta / C.X_HEIGHT
    cae = [n for n, (a, b) in REFERENCIA.items() if a <= round(r) <= b]
    return r, " / ".join(cae) or ("más fina que Regular" if r < REFERENCIA["Regular"][0] else "más gruesa que Bold")


def medir():
    g, _, _ = dibujo()
    asta, hueco = medida_n(g["n"])
    r, cae = _escala(asta)
    print(f"n: asta {asta:.0f}, contraforma {hueco:.0f} · {r:.1f} % de la altura de x → {cae}")
    for n, (a, b) in REFERENCIA.items():
        print(f"  {n:9} {a}–{b} %  → asta {a * C.X_HEIGHT / 100:.0f}–{b * C.X_HEIGHT / 100:.0f}")


def exportar_maestros(cuales, forzar=False, notas=None):
    e = estilos()
    g, lados, uni = dibujo()
    ms, _ = maestros(e, g, solo_propuesta=True)
    rev = dict(uni)
    for m in nombres_maestros(e):
        if m == C.ESTILO_DIBUJO or (cuales and m not in cuales):
            continue
        carpeta = HOJAS_FAMILIA / m
        if carpeta.exists() and not forzar:
            print(f"{C.rel(carpeta)} ya existe: no la toco (--forzar para regenerarla y perder sus correcciones)")
            continue
        carpeta.mkdir(parents=True, exist_ok=True)
        H.FAMILIAS.update(H.FAMILIAS_SEMILLA)
        adv = {n: round(H.bounds(cs)[2] + max(0, lados[n][1]) + 60) for n, cs in ms[m].items()}
        man = {"semilla": True, "maestro": m, "asta": e[m]["asta"], "familias": {}, "anchos": adv, "familias_extra": {}}
        fams = dict(H.FAMILIAS_SEMILLA)
        resto = [n for n in ms[m] if not any(n in f["glifos"] for f in fams.values())]
        if resto:
            fams[H.OTROS] = {"glifos": resto, "ref": []}
            H.FAMILIAS[H.OTROS] = man["familias_extra"][H.OTROS] = fams[H.OTROS]
        for fam, spec in fams.items():
            if not any(n in ms[m] for n in spec["glifos"]):
                continue
            man["familias"][fam] = H.escribir_hoja(fam, ms[m], adv, rev, H.guias_de(ms[m]), carpeta / f"{fam}.svg",
                                                   titulo=f"{m} · {fam}")
            if notas:
                K._capa_notas(carpeta / f"{fam}.svg", H.layout(fam, adv)[0], notas)
        (carpeta / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{C.rel(carpeta)}: {len(man['familias'])} hojas (asta {e[m]['asta']})")


def construir(salida=None):
    e = estilos()
    g, lados, uni = dibujo()
    ms, avisos = maestros(e, g)
    lm = {m: _lados(x, g, lados, 1.0 if m == C.ESTILO_DIBUJO else e[m].get("lados")) for m, x in ms.items()}
    kern = _kern(set(g))
    carpeta = Path(salida) if salida else C.PROOFS / "familia"
    carpeta.mkdir(parents=True, exist_ok=True)
    filas = []
    for n, v in e.items():
        cs, ld = estilo(n, e, ms, lm)
        _fuente(n, v["wght"], cs, ld, uni, C.ESPACIO_PALABRA, kern).save(str(carpeta / f"{C.FAMILY.replace(' ', '')}-{n}.otf"))
        asta, hueco = medida_n(cs["n"])
        r, cae = _escala(asta)
        origen = "dibujo" if n == C.ESTILO_DIBUJO else "maestro" if n in ms else "interpolado"
        filas.append(f"| {n} | {v['wght']} | {origen} | {asta:.0f} | {hueco:.0f} | {r:.1f} % | {cae} |")
        print(f"{n}: asta {asta:.0f} ({r:.1f} %) · {origen}")
    try:
        print("variable:", C.rel(variable(e, ms, lm, uni, kern, carpeta)))
    except Exception as err:  # noqa: BLE001 — la variable es opcional; los estilos ya están escritos
        avisos.append(f"No se pudo armar la fuente variable: {err}")
    txt = [f"# {C.FAMILY} · familia", "", "| Estilo | wght | Origen | Asta n | Contraforma n | Asta / altura de x | Equivale a |",
           "| --- | --- | --- | --- | --- | --- | --- |", *filas, ""] + [f"- AVISO: {a}" for a in avisos]
    (carpeta / "familia.md").write_text("\n".join(txt) + "\n", encoding="utf-8")
    for a in avisos:
        print("AVISO:", a)


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("medir", "maestros", "construir"):
        sys.exit(__doc__)
    args = sys.argv[2:]
    if sys.argv[1] == "medir":
        medir()
    elif sys.argv[1] == "maestros":
        notas = None
        if "--notas" in args:
            i = args.index("--notas")
            notas = json.loads(Path(args[i + 1]).read_text(encoding="utf-8"))
            del args[i:i + 2]
        exportar_maestros([a for a in args if not a.startswith("--")], "--forzar" in args, notas)
    else:
        construir(args[args.index("--salida") + 1] if "--salida" in args else None)


if __name__ == "__main__":
    main()
