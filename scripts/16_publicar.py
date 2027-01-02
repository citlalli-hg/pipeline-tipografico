"""Familia lista para publicar: todos los glifos, en todos los pesos, con el formato que piden
las librerías de fuentes (ver docs/publicar.md).

    python pipeline/scripts/16_publicar.py fuentes      → sources/familia/: un UFO por maestro y el designspace
    python pipeline/scripts/16_publicar.py hojas [--conservar n,m,…]
        → hojas/familia/<Estilo>/: pone al día las hojas de cada maestro extremo con todas las semillas
          (letras, cifras y signos). Conserva lo que se corrigió a mano y lo que diga --conservar.
    python pipeline/scripts/16_publicar.py versalitas   → hojas/versalitas/: las hojas de versalitas, si proyecto.py
        define VERSALITAS (docs/versalitas.md). Conserva lo corregido a mano.
    python pipeline/scripts/16_publicar.py recoger Regular Bold   → proyecto/recogidas.json: lo corregido a mano que ya
        se llevó a proyecto/pesos.py (docs/familia.md, «Un dibujo por peso»)
    python pipeline/scripts/16_publicar.py construir    → fonts/{ttf,otf,webfonts,variable}/ (corre antes «fuentes»)

De dónde sale cada glifo:
  - Letras: las semillas (dibujo) y las hojas corregidas de cada maestro, como en 15_familia.py.
  - Lo demás: la fuente compilada del maestro .sfd; en los otros pesos, la misma propuesta por grosor local.
  - Con acento: componentes (composicion.py), más anclas para marcas combinantes.

Los UFO son una salida: se regeneran. La fuente de verdad sigue siendo hojas/ y el .sfd.
Requiere: fontmake, ufoLib2, ttfautohint-py, brotli, axisregistry (requirements-publicar.txt).
"""
import importlib
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import composicion as CO  # noqa: E402
import config as C  # noqa: E402
import idiomas as ID  # noqa: E402
import italica as IT  # noqa: E402
import versalitas as V  # noqa: E402

F = importlib.import_module("15_familia")
H = F.H
DEST = C.SOURCES / "familia"

LICENCIAS = {
    "OFL": ("This Font Software is licensed under the SIL Open Font License, Version 1.1. This license is "
            "available with a FAQ at: https://openfontlicense.org", "https://openfontlicense.org"),
}


# --- Glifos ----------------------------------------------------------------------------------------

def _area(c):
    p = [a[-1] for _, a in c if a]
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(p, p[1:] + p[:1])) / 2


def _dentro(a, b):
    p, q = H.bounds([a]), H.bounds([b])
    return a is not b and q[0] <= p[0] and q[1] <= p[1] and q[2] >= p[2] and q[3] >= p[3]


def _tocan(a, b):
    p, q = H.bounds([a]), H.bounds([b])
    return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]


def grupos(cs):
    """Piezas sueltas de un glifo: [índices de un exterior y sus contraformas]. El sentido de los
    contornos no cuenta: en las hojas a mano varía."""
    fondo = [sum(i != j and _dentro(c, d) for j, d in enumerate(cs)) for i, c in enumerate(cs)]
    ext = [i for i in range(len(cs)) if fondo[i] % 2 == 0]
    out = {i: [i] for i in ext}
    for j in range(len(cs)):
        if j not in out:
            padres = [i for i in ext if _dentro(cs[j], cs[i])]
            if not padres:
                return [list(range(len(cs)))]
            out[min(padres, key=lambda i: abs(_area(cs[i])))].append(j)
    return list(out.values())


def _es_disco(cs, s0):
    x0, y0, x1, y1 = H.bounds(cs)
    a, b = x1 - x0, y1 - y0
    return len(cs) == 1 and max(a, b) < 2.5 * s0 and abs(a - b) < .12 * max(a, b) and abs(_area(cs[0])) / (a * b) > .45 \
        and any(op == "curveTo" for op, _ in cs[0])


def pesar(cs, s0, s1, ancho):
    """propuesta() de 15_familia.py, pieza por pieza cuando las piezas se enciman (barras, cruces)."""
    if not cs:
        return []
    limpio = F._normal(cs)                             # con nodos encimados, propuesta() devolvería menos nodos que cs
    if [len(c) for c in limpio] != [len(c) for c in cs]:
        cs = limpio
    gs = grupos(cs)
    if len(gs) > 1 and not any(_tocan(cs[a[0]], cs[b[0]]) for i, a in enumerate(gs) for b in gs[i + 1:]):
        # los puntos (i, j, ¡, :) van aparte para seguir siendo círculos; el resto, junto
        puntos = [g for g in gs if _es_disco([cs[i] for i in g], s0)]
        resto = [i for i in range(len(cs)) if not any(i in g for g in puntos)]
        gs = ([resto] if resto else []) + puntos
    x0 = H.bounds(cs)[0]
    discos = {}
    out = [None] * len(cs)
    for g in gs:
        pz = [cs[i] for i in g]
        if _es_disco(pz, s0):
            b = H.bounds(pz)
            d = b[2] - b[0]
            f = 1 + .75 * (F.grosor_nuevo(d, s0, s1) / d - 1)
            cx, cy = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2
            if abs(b[1]) <= 14:                       # punto apoyado en la línea base: sigue apoyado
                yy = lambda y: b[1] + (y - b[1]) * f  # noqa: B023, E731
            else:
                yy = lambda y: cy + (y - cy) * f      # noqa: B023, E731
            xx = lambda x: x0 + (cx - x0) * ancho + (x - cx) * f  # noqa: B023, E731
            nuevo = [[(op, tuple((xx(x), yy(y)) for x, y in a)) for op, a in c] for c in pz]
        else:
            dx = (H.bounds(pz)[0] - x0) * (ancho - 1)
            nuevo = [[(op, tuple((x + dx, y) for x, y in a)) for op, a in c] for c in F.propuesta(pz, s0, s1, ancho)]
        for i, c in zip(g, nuevo):
            out[i] = c
            if _es_disco(pz, s0):
                discos[i] = c
    return [discos.get(i, c) for i, c in enumerate(a_su_altura(cs, out))]


def a_su_altura(cs, nuevo):
    """Los nodos más altos y más bajos del dibujo conservan su altura exacta: el corte de un vértice
    (v, w, A, M) no se inclina al engrosar. Las asas acompañan a su nodo."""
    _, y0, _, y1 = H.bounds(cs)
    out = []
    for c, d in zip(cs, nuevo):
        dy = [a[-1][1] - e[-1][1] if a and min(abs(a[-1][1] - y0), abs(a[-1][1] - y1)) < 1.5 else 0
              for (_, a), (_, e) in zip(c, d)]
        r = []
        for i, (op, e) in enumerate(d):
            if op == "curveTo":
                ant = dy[i - 1]
                e = ((e[0][0], e[0][1] + ant), (e[1][0], e[1][1] + dy[i]), (e[2][0], e[2][1] + dy[i]))
            elif e:
                e = tuple((x, y + dy[i]) for x, y in e)
            r.append((op, e))
        out.append(r)
    return out


ONDAS = ("tilde", "tilde.case", "asciitilde")


def onda(cs, s0, s1, ancho):
    """La tilde es una onda sin astas: engrosa a lo alto, entera, para no perder la curva."""
    x0, y0, _, y1 = H.bounds(cs)
    k, cy = (s1 / s0) ** .6, (y0 + y1) / 2
    return [[(op, tuple((x0 + (x - x0) * ancho, cy + (y - cy) * k) for x, y in a)) for op, a in c] for c in cs]


def _mover(cs, dx=0, dy=0):
    return [[(op, tuple((x + dx, y + dy) for x, y in a)) for op, a in c] for c in cs]


PROPIA = [[-9999, -9999]]      # huella que nunca coincide: el glifo se dibujó o corrigió a mano
DOBLES = {}      # {glifo: otros caracteres que comparten su dibujo}


def leer_dibujo(versalitas=True):
    """({glifo: contornos en su sitio}, {glifo: avance}, {glifo: unicode}) del estilo dibujado, sin acentuadas."""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    from fontTools.ttLib import TTFont
    if not C.FONT_OTF.exists():
        sys.exit(f"falta {C.rel(C.FONT_OTF)}: corre antes `mise run build`")
    t = TTFont(str(C.FONT_OTF))
    gs, cmap = t.getGlyphSet(), {}
    DOBLES.clear()
    for u, n in sorted(t.getBestCmap().items()):       # un glifo puede servir a dos caracteres (— y ―)
        if n in cmap:
            DOBLES.setdefault(n, []).append(u)
        cmap.setdefault(n, u)
    letras, _, _ = F.dibujo()
    comp = set(C.COMPOSITES)
    g, adv, uni = {}, {}, {}
    for n in t.getGlyphOrder():
        if n == ".notdef" or cmap.get(n) in comp or cmap.get(n) == 0xAD:   # el guion opcional no se publica
            continue
        pen = DecomposingRecordingPen(gs)
        gs[n].draw(pen)
        cs = F._normal(H.contours_of(pen.value))
        if n in letras:                                # las semillas, con los nodos que comparten las hojas
            b, a = H.bounds(cs), H.bounds(letras[n])
            cs = _mover(letras[n], b[0] - a[0])
        g[n], adv[n] = cs, t["hmtx"][n][0]
        if n in cmap:
            uni[n] = cmap[n]
    if C.VERSALITAS and versalitas:
        V.anadir(sys.modules[__name__], g, adv, uni)
        corregidas = V.corregidas() | _sc(tocados_a_mano(C.ESTILO_DIBUJO), uni)
        for n, cs in propuestas(C.ESTILO_DIBUJO).items():
            if n.endswith(".sc") and n in g and n not in corregidas:
                b, a = H.bounds(g[n]), H.bounds(cs)
                g[n], adv[n] = _mover(cs, b[0] - a[0]), b[0] + a[2] - a[0] + adv[n] - b[2]
    return g, adv, uni


# --- Dibujo por peso ------------------------------------------------------------------------------------
# Si el proyecto tiene proyecto/pesos.py, cada peso sin hoja sale de su propio dibujo y no de engrosar el de
# otro (docs/familia.md). Lo corregido a mano manda: un glifo corregido en el estilo dibujado, o en el maestro
# del que sale un peso, llega a los demás por el camino de siempre.

DIBUJADOS = {}                                         # {estilo: glifos que vienen de proyecto/pesos.py}
_PROPUESTAS = {}


def propuestas(estilo):
    """{glifo: contornos} que da proyecto/pesos.py para ese estilo; {} si el proyecto no lo tiene."""
    if not C.PESOS.is_file():
        return {}
    if estilo not in _PROPUESTAS:
        import importlib.util
        if "pesos_proyecto" not in sys.modules:
            spec = importlib.util.spec_from_file_location("pesos_proyecto", C.PESOS)
            mod = importlib.util.module_from_spec(spec)
            sys.modules["pesos_proyecto"] = mod
            spec.loader.exec_module(mod)
        _PROPUESTAS[estilo] = sys.modules["pesos_proyecto"].dibujo(estilo, C.ESTILOS[estilo])
    return _PROPUESTAS[estilo]


def _empatar(ref, cs):
    """`cs` con sus contornos y su nodo inicial como los de `ref`, o None si no tienen la misma construcción.
    Affinity y las uniones cambian por dónde empieza un contorno; al interpolar tienen que ir nodo con nodo."""
    if len(cs) != len(ref):
        return None
    out = []
    for a, b in zip(ref, _como(cs, ref)):
        def tramos(c):
            ps, x = [c[0][1][0]], []
            for op, v in c[1:]:
                if v:
                    x.append((op, ps[-1], v))
                    ps.append(v[-1])
            if ps[-1] != ps[0]:
                x.append(("lineTo", ps[-1], (ps[0],)))
            return x
        if (_area(a) > 0) != (_area(b) > 0):
            from contornos import reverse
            b = reverse(b)
        u, v = tramos(a), tramos(b)
        if len(u) != len(v):
            return None
        ka, kb = H.bounds([a]), H.bounds([b])          # se comparan dentro de su caja: los pesos tienen otro ancho
        en = lambda q, k: ((q[0] - k[0]) / max(1, k[2] - k[0]), (q[1] - k[1]) / max(1, k[3] - k[1]))  # noqa: E731
        mejor = None
        for g in range(len(v)):
            w = v[g:] + v[:g]
            if [x[0] for x in w] == [x[0] for x in u]:
                d = sum(abs(p - q) for x, y in zip(u, w) for p, q in zip(en(x[1], ka), en(y[1], kb)))
                if mejor is None or d < mejor[0]:
                    mejor = d, w
        if not mejor:
            return None
        # mismos tramos escritos, también en la recta de cierre
        cierra = len([1 for op, x in a[1:] if x]) == len(u)
        w = mejor[1] if cierra else mejor[1][:-1]
        out.append([("moveTo", (w[0][1],))] + [(op, x) for op, _, x in w] + [("closePath", ())])
    return out


def _como(cs, ref):
    """Los contornos de `cs` en el orden de los de `ref` (el más parecido en sitio y tamaño), para que las
    comparaciones pieza a pieza no confundan un punto con un trazo."""
    if not ref or len(cs) != len(ref) or len(cs) < 2:
        return cs
    quedan, out = list(cs), []
    for r in ref:
        b = H.bounds([r])
        c = min(quedan, key=lambda x: sum(abs(u - v) for u, v in zip(H.bounds([x]), b)))
        quedan.remove(c)
        out.append(c)
    return out


def _sc(nombres, uni):
    """Las versalitas de esos glifos: una mayúscula corregida a mano manda sobre la suya."""
    return {sc for n, sc in V.nombres(uni).items() if n in nombres} if C.VERSALITAS else set()


def tocados_a_mano(estilo):
    """Glifos de las hojas de un maestro que ya no son la propuesta de proyecto/pesos.py."""
    p = propuestas(estilo)
    if not p:
        return set()
    hojas_ = F.dibujo()[0] if estilo == C.ESTILO_DIBUJO else F.hojas_de(estilo)
    # las dos siluetas se comparan por área: Affinity puede cambiar nodos sin cambiar la forma
    import pulir
    en0 = lambda cs: _mover(cs, -H.bounds(cs)[0])  # noqa: E731
    ya = recogidas().get(estilo, {})
    igual = lambda n, cs: n in ya and pulir.cambio(en0(cs), en0(ya[n])) <= 400  # noqa: E731
    return {n for n, cs in hojas_.items() if p.get(n) and pulir.cambio(en0(cs), en0(p[n])) > 400 and not igual(n, cs)}


RECOGIDAS = C.ROOT / "proyecto" / "recogidas.json"


def recogidas():
    """{estilo: {glifo: contornos}}: correcciones a mano que ya se llevaron a proyecto/pesos.py. Mientras la hoja siga
    igual, los demás pesos salen del dibujo; si se vuelve a corregir, manda otra vez la hoja."""
    import json
    if not RECOGIDAS.is_file():
        return {}
    d = json.loads(RECOGIDAS.read_text(encoding="utf-8"))
    return {e: {n: [[(op, tuple(map(tuple, a))) for op, a in c] for c in cs] for n, cs in g.items()} for e, g in d.items()}


def recoger(estilos):
    """Anota en proyecto/recogidas.json lo que hoy está corregido a mano en las hojas de esos maestros."""
    import json
    d = recogidas()
    for e in estilos:
        nuevas = tocados_a_mano(e)
        hojas_ = F.dibujo()[0] if e == C.ESTILO_DIBUJO else F.hojas_de(e)
        d.setdefault(e, {}).update({n: [[(op, [[round(x), round(y)] for x, y in a]) for op, a in c] for c in hojas_[n]] for n in nuevas})
        print(f"{e}: {' '.join(sorted(nuevas)) or 'nada nuevo'}")
    RECOGIDAS.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def maestros(solo=None, crudos=False):
    """{estilo: (contornos, avances)} de los maestros extremos, con todos los glifos.
    `solo`: {estilo: glifos cuya hoja manda}; None = manda la hoja en todos.
    `crudos`: con los contornos en el sentido en que se dibujaron, como los esperan las hojas."""
    e = F.estilos()
    g0, adv0, uni = leer_dibujo()
    s_dib = F.medida_n(g0["n"])[0]
    out, avisos, bases = {}, [], {}
    for m in F.nombres_maestros(e):
        if m == C.ESTILO_DIBUJO:
            out[m] = bases[m] = (g0, adv0)
            continue
        s1, ancho = e[m]["asta"], e[m].get("ancho", 1.0)
        de = F.origen(e, m) if C.SEPARADAS else (C.ESTILO_DIBUJO,)
        g, adv = bases[de[-1]]                         # de qué fuente sale: la dibujada, u otra ya corregida
        s0 = s_dib if de[-1] == C.ESTILO_DIBUJO else F.medida_n(g["n"])[0]
        nuevo = {n: onda(cs, s0, s1, ancho) if n in ONDAS else pesar(cs, s0, s1, ancho) for n, cs in g.items()}
        entre = None
        if len(de) == 2:                               # entre dos fuentes, o más allá de la segunda
            entre, sa = bases[de[0]], F.medida_n(bases[de[0]][0]["n"])[0]
            t = (s1 - s0) / (s0 - sa)
            nuevo.update(prolongar(entre[0], g, t, ancho))
            if t > 0 and C.SEPARADAS:
                import claves
                claves.equilibrar(nuevo, g0, s_dib, s1)
        propias_m = F.hojas_de(m)
        prop = propuestas(m)
        if C.SEPARADAS and not propias_m:              # una fuente sin dibujar
            retocar(nuevo, g, s0, s1)
        if C.SEPARADAS:
            barras(nuevo)
        if prop:
            mano = set().union(*(tocados_a_mano(x) for x in {C.ESTILO_DIBUJO, *de} if x == C.ESTILO_DIBUJO or F.hojas_de(x)))
            mano |= _sc(mano, uni) | (V.corregidas() if C.VERSALITAS else set())
            DIBUJADOS[m] = {n for n in prop if n in g and n not in mano}
            nuevo.update({n: _como(prop[n], g0.get(n)) for n in DIBUJADOS[m]})
            if entre:                                  # lo corregido, entre las dos fuentes: nodo con nodo, empiece donde empiece
                par = {n: (entre[0][n], _empatar(entre[0][n], g[n])) for n in mano if entre[0].get(n) and g.get(n)}
                nuevo.update(prolongar({n: a for n, (a, b) in par.items() if b}, {n: b for n, (a, b) in par.items() if b}, t, ancho))
        for n, cs in propias_m.items():
            if solo is not None and n not in solo.get(m, ()):
                continue
            if n in g and (C.SEPARADAS or F.compatible(cs, g[n])):
                nuevo[n] = _como(cs, g0.get(n)) if prop else cs
            elif n in g:
                avisos.append(f"{m} · {n}: la hoja corregida tiene otros nodos que el dibujo; se usa la propuesta")
        if C.VERSALITAS:
            V.de_maestro(sys.modules[__name__], nuevo, g0, uni, s1)
            nuevo.update({n: _como(prop[n], g0.get(n)) for n in DIBUJADOS.get(m, ()) if n.endswith(".sc")})
        if C.SEPARADAS:                                # ¡ y ¿ son ! y ? de este mismo peso, con medio giro
            for n, b in (("exclamdown", "exclam"), ("questiondown", "question")):
                if nuevo.get(b) and nuevo.get(n):
                    x0, _, x1, _ = H.bounds(nuevo[b])
                    nuevo[n] = [[(op, tuple((x0 + x1 - x, C.X_HEIGHT - y) for x, y in a)) for op, a in c] for c in nuevo[b]]
        # más negra → más junta: los lados siguen a la contraforma, o al valor «lados» del estilo
        f = e[m].get("lados") or (F.medida_n(nuevo["n"])[1] / F.medida_n(g["n"])[1]) ** .8
        na, ng = {}, {}
        for n, cs in nuevo.items():
            if not cs:
                ng[n], na[n] = cs, adv[n]
                continue
            b, a = H.bounds(g[n]), H.bounds(cs)
            li, ld = b[0], adv[n] - b[2]
            li, ld = (v * f if v > 0 else v for v in (li, ld))
            if entre and t < 0 and entre[0].get(n):    # entre dos fuentes, los lados también se interpolan
                h = H.bounds(entre[0][n])
                li, ld = b[0] + t * (b[0] - h[0]), adv[n] - b[2] + t * (adv[n] - b[2] - entre[1][n] + h[2])
            ng[n], na[n] = _mover(cs, li - a[0]), li + a[2] - a[0] + ld
        cifras = [n for n in H_CIFRAS if n in ng]
        if C.AVANCE_CIFRAS and cifras:                 # el mismo avance en todas, con la tinta centrada
            avance = e[m].get("cifras", C.AVANCE_CIFRAS)
            for n in cifras:
                b = H.bounds(ng[n])
                ng[n] = _mover(ng[n], (avance - (b[2] - b[0])) / 2 - b[0])
                na[n] = avance
        out[m] = bases[m] = (ng, na)
    g = g0
    from contornos import reverse
    girar = {}
    if C.SEPARADAS:
        sentido = lambda cs: [c if (_area(c) > 0) == (sum(_dentro(c, d) for d in cs) % 2 == 0) else reverse(c) for c in cs]  # noqa: E731
        out = {m: ({n: sentido(cs) for n, cs in x.items()}, av) for m, (x, av) in out.items()} if not crudos else out
        crudos = True
    for n, cs in g.items():                            # exteriores antihorarios y contraformas horarias
        girar[n] = [(_area(c) > 0) != (sum(_dentro(c, d) for d in cs) % 2 == 0) for c in cs]
    out = {m: ({n: [reverse(c) if r else c for c, r in zip(cs, girar[n])] for n, cs in x.items()}, av)
           for m, (x, av) in out.items()} if not crudos else out
    for m, (cs, av) in out.items():                    # los signos matemáticos comparten avance
        cs, av = dict(cs), dict(av)
        for n in SIGNOS:
            if cs.get(n) and "plus" in av:
                cs[n], av[n] = _mover(cs[n], (av["plus"] - av[n]) / 2), av["plus"]
        out[m] = (cs, av)
    return e, out, uni, avisos


AGUDOS = ("acute", "grave", "hungarumlaut", "commaaccent", "commaturned", "caron.alt")


def retocar(nuevo, g, s0, s1):
    """Lo que engrosar nodo a nodo no resuelve: nada pasa de la altura que tenía, los agudos y las
    comas se ensanchan a través de su eje."""
    import math
    for n, cs in nuevo.items():
        if cs and g.get(n):
            _, y0, _, y1 = H.bounds(g[n])
            nuevo[n] = [[(op, (*a[:-1], (a[-1][0], min(max(a[-1][1], y0), y1))) if a else a) for op, a in c] for c in cs]      # los nodos, no las asas
    k = (s1 / s0) ** .7
    for n in (x + v for x in AGUDOS for v in ("", ".case")):
        if not g.get(n):
            continue
        piezas = []
        for c in g[n]:
            ps = [a[-1] for _, a in c if a]
            cx, cy = (sum(v) / len(ps) for v in zip(*ps))
            sxx, syy, sxy = (sum(v) for v in zip(*(((x - cx) ** 2, (y - cy) ** 2, (x - cx) * (y - cy)) for x, y in ps)))
            ang = .5 * math.atan2(2 * sxy, sxx - syy)  # eje largo del trazo
            co, se = math.cos(ang), math.sin(ang)
            def f(p):  # noqa: E306
                u, v = (p[0] - cx) * co + (p[1] - cy) * se, k * (-(p[0] - cx) * se + (p[1] - cy) * co)
                return cx + u * co - v * se, cy + u * se + v * co
            piezas.append([(op, tuple(f(p) for p in a)) for op, a in c])
        if len(piezas) == 2 and k > 1:                 # los dos agudos, sin tocarse
            piezas[1] = _mover([piezas[1]], (k - 1) * .8 * (H.bounds([g[n][0]])[2] - H.bounds([g[n][0]])[0]))[0]
        nuevo[n] = piezas


def barras(nuevo):
    """La barra del − y del ÷ mide lo que la del + de la misma fuente."""
    if nuevo.get("plus"):
        x0, y0, x1, y1 = H.bounds(nuevo["plus"])
        from contornos import tramos_x
        a, b = tramos_x(nuevo["plus"], x0 + 20)[0]
        for n in ("minus", "divide"):
            for i, c in enumerate(nuevo.get(n) or []):
                q = H.bounds([c])
                if q[2] - q[0] > 250:
                    m, z = (q[1] + q[3]) / 2, (b - a) / (q[3] - q[1])
                    nuevo[n][i] = [(op, tuple((x, m + (y - m) * z) for x, y in p)) for op, p in c]


def prolongar(ga, gb, t, ancho):
    """El cambio de `ga` a `gb`, nodo a nodo: t = 0 es gb, negativo queda entre las dos y positivo lo sigue más
    allá. No mide grosores, así que conserva lo corregido a mano y las uniones no se rompen."""
    out = {}
    for n, b in gb.items():
        a = ga.get(n)
        if not a or not b or not F.compatible(a, b):
            continue
        xa, xb = H.bounds(a)[0], H.bounds(b)[0]        # sin contar los lados
        out[n] = [[(op, tuple((xb + ((x - xb) + t * ((x - xb) - (u - xa))) * ancho, y + t * (y - v)) for (u, v), (x, y) in zip(p, q)))
                   for (_, p), (op, q) in zip(c, d)] for c, d in zip(a, b)]
    return out


def abrir(g, adv, uni, aire):
    """Letra más abierta: `aire` unidades a cada lado de letras, versalitas, ligaduras y puntuación, sin tocar el
    dibujo ni el kerning. Quedan igual las cifras (avance tabular), las rayas, los signos y los acentos sueltos."""
    def si(n):
        if n not in uni:
            return n not in AGUDOS and not n.endswith(".case")
        return unicodedata.category(chr(uni[n])) in ("Lu", "Ll", "Lt", "Lo", "Po", "Ps", "Pe", "Pi", "Pf")
    abre = {n for n in g if g[n] and si(n)}
    return ({n: _mover(cs, aire) if n in abre else cs for n, cs in g.items()},
            {n: a + 2 * aire if n in abre else a for n, a in adv.items()})


H_CIFRAS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
SIGNOS = ("minus", "equal", "plusminus", "multiply", "divide", "less", "greater", "logicalnot")


def hojas(conservar=()):
    """Pone al día las hojas de los maestros extremos sin perder lo corregido a mano."""
    import json
    e, solo = F.estilos(), {}
    H.FAMILIAS.update(H.FAMILIAS_SEMILLA)
    for m in F.nombres_maestros(e):
        man = F.K._manifiesto(F.HOJAS_FAMILIA / m) if m != C.ESTILO_DIBUJO else None
        firmas = {n: s for f in (man or {}).get("familias", {}).values() for n, s in f.items()}
        solo[m] = set(conservar) | {n for n, cs in F.hojas_de(m).items()
                                    if firmas.get(n) and not H.same(cs, firmas[n])} if man else set()
    _, ms, uni, avisos = maestros(solo, crudos=True)
    semillas = {n for f in H.FAMILIAS_SEMILLA.values() for n in f["glifos"]}
    for m in ms:
        if m == C.ESTILO_DIBUJO:
            continue
        carpeta = F.HOJAS_FAMILIA / m
        carpeta.mkdir(parents=True, exist_ok=True)
        g = {n: cs for n, cs in ms[m][0].items() if cs and n in semillas}
        adv = {n: round(max(ms[m][1][n], H.bounds(cs)[2] + 60)) for n, cs in g.items()}
        man = {"semilla": True, "maestro": m, "asta": e[m]["asta"], "familias": {}, "anchos": adv, "familias_extra": {}}
        for fam, spec in H.FAMILIAS_SEMILLA.items():
            if any(n in g for n in spec["glifos"]):
                hu = H.escribir_hoja(fam, g, adv, uni, H.guias_de(g), carpeta / f"{fam}.svg", titulo=f"{m} · {fam}")
                # lo corregido a mano queda marcado para siempre: si se firmara con su dibujo actual, la
                # siguiente vez pasaría por generado y se perdería
                man["familias"][fam] = {n: (PROPIA if n in solo[m] else h) for n, h in hu.items()}
        (carpeta / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{C.rel(carpeta)}: {len(man['familias'])} hojas · conservadas: {' '.join(sorted(solo[m])) or 'ninguna'}")
    if C.ITALICA:
        _hojas_italicas(ms if not C.SEPARADAS else maestros()[1], uni, semillas)
    for a in avisos:
        print("AVISO:", a)


def _hojas_italicas(ms, uni, semillas):
    """Hojas de las itálicas, dibujadas ya inclinadas; lo corregido a mano se conserva."""
    import json
    for m in ms:
        dir_ = F.HOJAS_FAMILIA / IT.carpeta(m)
        man = F.K._manifiesto(dir_)
        firmas = {n: s for f in (man or {}).get("familias", {}).values() for n, s in f.items()}
        propias = {n for n, cs in F.hojas_de(IT.carpeta(m)).items() if firmas.get(n) and not H.same(cs, firmas[n])}
        gi, ai = IT.maestro(sys.modules[__name__], m, *ms[m], uni, solo=propias)
        g = {n: (cs if IT.recto(n, uni) else IT.inclinar(cs)) for n, cs in gi.items() if cs and n in semillas}
        g = {n: _mover(cs, max(0, 10 - H.bounds(cs)[0])) for n, cs in g.items()}
        adv = {n: round(max(ai[n], H.bounds(cs)[2] + 60)) for n, cs in g.items()}
        dir_.mkdir(parents=True, exist_ok=True)
        man = {"semilla": True, "maestro": IT.carpeta(m), "familias": {}, "anchos": adv, "familias_extra": {}}
        for fam, spec in H.FAMILIAS_SEMILLA.items():
            if any(n in g for n in spec["glifos"]):
                hu = H.escribir_hoja(fam, g, adv, uni, H.guias_de(gi), dir_ / f"{fam}.svg", titulo=f"{IT.nombre(m)} · {fam}")
                man["familias"][fam] = {n: (PROPIA if n in propias else h) for n, h in hu.items()}
        (dir_ / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        for p in dir_.glob("*.svg"):                   # en puntos: Affinity no reescala
            t = p.read_text(encoding="utf-8")
            p.write_text(re.sub(r'width="([\d.]+)px" height="([\d.]+)px"', r'width="\1pt" height="\2pt"', t, count=1), encoding="utf-8")
        print(f"{C.rel(dir_)}: {len(man['familias'])} hojas · conservadas: {' '.join(sorted(propias)) or 'ninguna'}")


# --- UFO ------------------------------------------------------------------------------------------------

def _nombre(u):
    from fontTools.agl import UV2AGL
    return UV2AGL.get(u) or f"uni{u:04X}"


def _borde_alto(cs):
    ar = F._aristas([F._nodos(c) for c in cs])
    xs = [max(p[0], q[0]) for p, q in ar if max(p[1], q[1]) >= C.X_HEIGHT * .9]
    return max(xs) if xs else 0


def _ufo(estilo, wght, g, adv, uni):
    import ufoLib2
    from ufoLib2.objects import Anchor, Component
    u = ufoLib2.Font()
    r = lambda v: int(round(v))  # noqa: E731

    def dibujar(n, cs, ancho, code=None):
        gl = u.newGlyph(n)
        gl.width = max(0, r(ancho))
        if code:
            gl.unicodes = [code] if isinstance(code, int) else list(code)
        pen = gl.getPen()
        for c in cs:
            for op, a in c:
                getattr(pen, op)(*[(r(x), r(y)) for x, y in a])
        return gl

    dibujar(".notdef", [[("moveTo", ((60, 0),)), ("lineTo", ((440, 0),)), ("lineTo", ((440, 700),)), ("lineTo", ((60, 700),)), ("closePath", ())],
                        [("moveTo", ((110, 50),)), ("lineTo", ((110, 650),)), ("lineTo", ((390, 650),)), ("lineTo", ((390, 50),)), ("closePath", ())]], 500)
    if C.SEPARADAS:
        import pulir
        g = {n: pulir.limpiar(sys.modules[__name__], cs) for n, cs in g.items()}
    for n in g:
        dibujar(n, g[n], adv[n], [uni[n]] + DOBLES.get(n, []) if n in uni else None)
    if "uni00A0" not in u and "space" in u:
        dibujar("uni00A0", [], adv["space"], 0xA0)
    tinta = lambda n: H.bounds(g[n])  # noqa: E731
    hay = lambda n: bool(g.get(n))  # noqa: E731
    de = {v: k for k, v in uni.items()}

    # letras con acento
    hechas = {}
    for code in C.COMPOSITES:
        pz = CO.piezas(chr(code))
        if not pz:
            continue
        ch, acento, clase = pz
        acento = CO.variante(ch, acento, clase, hay)
        base = CO.SIN_PUNTO[ch] if clase == "arriba" and hay(CO.SIN_PUNTO.get(ch, "")) else de.get(ord(ch))
        if not hay(base) or not hay(acento):
            print("sin piezas:", chr(code))
            continue
        dx = r(CO.desplazar(ch, clase, tinta(base), tinta(acento), _borde_alto(g[base]) if clase == "lateral" else 0))
        dy = C.CAP_HEIGHT - C.X_HEIGHT if ch.isupper() and clase == "arriba" and not acento.endswith(".case") else 0
        gl = u.newGlyph(_nombre(code))
        gl.unicodes, gl.width = [code], u[base].width
        if clase == "lateral":
            gl.width = max(gl.width, r(tinta(acento)[2] + dx + 24))
        gl.components.append(Component(base))
        gl.components.append(Component(acento, (1, 0, 0, 1, dx, dy)))
        hechas[gl.name] = (ch, clase)

    # marcas combinantes y anclas
    alto_may = C.X_HEIGHT + (tinta("acute.case")[1] - tinta("acute")[1] if hay("acute.case") else C.CAP_HEIGHT - C.X_HEIGHT)
    marcas = []
    for code, acento in CO.MARCA.items():
        if not hay(acento):
            continue
        b, n = tinta(acento), f"uni{code:04X}"
        clase = "ogonek" if acento == "ogonek" else "bottom" if b[3] < 60 else "top"
        gl = u.newGlyph(n)
        gl.unicodes, gl.width = [code], 0
        x = {"ogonek": b[0] + .78 * (b[2] - b[0])}.get(clase, (b[0] + b[2]) / 2)
        gl.components.append(Component(acento, (1, 0, 0, 1, -r(x), 0)))
        y = C.X_HEIGHT if clase == "top" else 0
        gl.anchors.append(Anchor(0, y, "_" + clase))
        if clase == "top":
            gl.anchors.append(Anchor(0, y + r(b[3]) - 560, "top"))
        elif clase == "bottom":
            gl.anchors.append(Anchor(0, r(b[1]) + 20, "bottom"))
        marcas.append(n)
    if hay("caron.alt"):
        b = tinta("caron.alt")
        gl = u.newGlyph("uni030C.alt")
        gl.width = 0
        gl.components.append(Component("caron.alt", (1, 0, 0, 1, -r(b[0]), 0)))
        gl.anchors.append(Anchor(0, C.X_HEIGHT, "_topright"))
        marcas.append(gl.name)

    def anclar(n, ch, contornos, sobre=None, alto=None):
        x0, _, x1, _ = H.bounds(contornos)
        alto = alto or (alto_may if ch.isupper() or ch in CO.ASCENDENTE else C.X_HEIGHT)
        a = u[n].anchors
        if sobre != "arriba":
            a.append(Anchor(r((x0 + x1) / 2), r(alto), "top"))
        else:
            a.append(Anchor(r((x0 + x1) / 2), r(alto + 210), "top"))
        if sobre not in ("abajo", "ogonek"):
            desc = min(0, H.bounds(contornos)[1] + 20) if ch in "gjpqy" else 0
            a.append(Anchor(r((x0 + x1) / 2), r(desc), "bottom"))
            if ch in CO.OGONEK or ch in "oOyY":
                a.append(Anchor(r(x0 + (x1 - x0) * CO.OGONEK.get(ch, .5)), 0, "ogonek"))
        if ch in CO.CARON_LATERAL and not sobre:
            a.append(Anchor(r(_borde_alto(contornos) + 26), C.X_HEIGHT, "topright"))

    for n in list(g):
        ch = chr(uni[n]) if n in uni else ""
        if ch.isalpha() and g[n] and n not in ID.NUEVAS and ch not in "ªºµ" and unicodedata.category(ch) in ("Lu", "Ll"):
            anclar(n, {"ı": "i", "ȷ": "j"}.get(ch, ch), g[n])
    for n, (ch, clase) in hechas.items():
        base = CO.SIN_PUNTO.get(ch) if clase == "arriba" and hay(CO.SIN_PUNTO.get(ch, "")) else de[ord(ch)]
        if clase != "lateral":
            anclar(n, ch, g[base], clase)

    if C.VERSALITAS:
        for n, sc in V.nombres(uni).items():
            if hay(sc) and chr(uni[n]).isalpha() and sc not in ID.NUEVAS:
                anclar(sc, chr(uni[n]), g[sc], alto=C.VERSALITAS["alto"])
        for sc, ch, base, clase in V.acentuadas(u, g, uni, tinta, hay, _borde_alto):
            if clase != "lateral":
                anclar(sc, ch, g[base], clase, alto=C.VERSALITAS["alto"])

    # letras y marcas del resto de los idiomas
    ID.HECHAS.clear()
    if ID.activo():
        ID.anclas(sys.modules[__name__], u, g, uni, hay)
        marcas += ID.marcas_ufo(u, tinta, hay)
        ID.HECHAS.update(ID.componer(sys.modules[__name__], u, g, uni, tinta, hay))
        ID.costados(sys.modules[__name__], u, g, uni, hay)

    # variantes para idiomas (locl)
    if "Idotaccent" in u and "i" in u:
        gl = u.newGlyph("i.loclTRK")
        gl.width = u["i"].width
        gl.components.append(Component("i"))
    if hay("periodcentered"):
        b = tinta("periodcentered")
        d = b[2] - b[0]
        for n, dy in (("periodcentered.loclCAT", 0), ("periodcentered.loclCAT.case", 60)):
            gl = u.newGlyph(n)
            gl.width = r(d + 24)
            gl.components.append(Component("periodcentered", (1, 0, 0, 1, r(12 - b[0]), dy)))

    # cifras proporcionales o tabulares, según cuál sea la de por defecto
    if C.AVANCE_CIFRAS:
        f = C.LADOS_MAY
        lados = {"one": ("abierto", "abierto"), "four": ("abierto", "abierto"), "seven": ("abierto", "abierto")}
        for n in H_CIFRAS:
            if hay(n):
                x0, _, x1, _ = tinta(n)
                li, ld = (f[v] * .8 + 6 for v in lados.get(n, ("redondo", "redondo")))
                gl = u.newGlyph(n + ".pnum")
                gl.width = r(x1 - x0 + li + ld)
                gl.components.append(Component(n, (1, 0, 0, 1, r(li - x0), 0)))

    # círculo punteado, para mostrar marcas sueltas
    gl = u.newGlyph("uni25CC")
    gl.unicodes, gl.width = [0x25CC], 560
    import math
    pen = gl.getPen()
    for k in range(12):
        cx, cy, q, h = 280 + 200 * math.cos(k * math.pi / 6), 250 + 200 * math.sin(k * math.pi / 6), 24, 13
        pen.moveTo((r(cx + q), r(cy)))
        for p in (((cx + q, cy + h), (cx + h, cy + q), (cx, cy + q)), ((cx - h, cy + q), (cx - q, cy + h), (cx - q, cy)),
                  ((cx - q, cy - h), (cx - h, cy - q), (cx, cy - q)), ((cx + h, cy - q), (cx + q, cy - h), (cx + q, cy))):
            pen.curveTo(*[(r(x), r(y)) for x, y in p])
        pen.closePath()
    for x, y, n in ((280, C.X_HEIGHT, "top"), (280, 0, "bottom"), (280, 0, "ogonek"), (480, C.X_HEIGHT, "topright")):
        gl.anchors.append(Anchor(x, y, n))

    _datos(u, estilo, wght)
    u.lib["public.openTypeCategories"] = {**{n: "mark" for n in marcas}, **{x.name: "base" for x in u if x.anchors and x.name not in marcas}}
    u.lib["public.glyphOrder"] = [".notdef", "space"] + sorted(x.name for x in u if x.name not in (".notdef", "space"))
    u.features.text = _funciones(u, marcas)
    return u


def _datos(u, estilo, wght):
    i = u.info
    asc, desc = C.METRICAS_LINEA or (C.ASCENT, -C.DESCENT)
    mayor, menor = (C.VERSION.split(".") + ["000"])[:2]
    i.familyName, i.styleName = C.FAMILY, estilo
    if C.SEPARADAS:                                    # Office agrupa de cuatro en cuatro: cada peso con su itálica
        peso = estilo.replace("Italic", "").strip() or "Regular"
        ital = "Italic" in estilo
        i.styleMapFamilyName = C.FAMILY if peso in ("Regular", "Bold") else f"{C.FAMILY} {peso}"
        i.styleMapStyleName = (("bold italic" if ital else "bold") if peso == "Bold" else "italic" if ital else "regular")
    i.versionMajor, i.versionMinor = int(mayor), int(menor)
    i.unitsPerEm, i.xHeight, i.capHeight, i.ascender, i.descender = C.UPM, C.X_HEIGHT, C.CAP_HEIGHT, C.ASCENDER, C.DESCENDER
    i.copyright = C.COPYRIGHT
    i.openTypeNameDesigner = C.DESIGNER
    i.openTypeNameManufacturer = C.FUNDICION or C.DESIGNER
    if C.URL:
        i.openTypeNameManufacturerURL = i.openTypeNameDesignerURL = C.URL
    if C.LICENCIA:
        txt, url = LICENCIAS.get(C.LICENCIA, (C.LICENCIA, C.LICENCIA_URL))
        i.openTypeNameLicense, i.openTypeNameLicenseURL = txt, url
    if C.DESCRIPCION:
        i.openTypeNameDescription = C.DESCRIPCION
    i.openTypeOS2VendorID = C.VENDOR
    i.openTypeOS2Type = []                             # fsType 0: se puede instalar e incrustar
    i.openTypeOS2WeightClass = wght
    i.openTypeOS2Selection = [7]                       # usar las métricas typo
    i.openTypeHheaAscender = i.openTypeOS2TypoAscender = asc
    i.openTypeHheaDescender = i.openTypeOS2TypoDescender = desc
    i.openTypeHheaLineGap = i.openTypeOS2TypoLineGap = 0
    i.postscriptUnderlinePosition, i.postscriptUnderlineThickness = -110, 50


def _funciones(u, marcas):
    hay = lambda *n: all(x in u for x in n)  # noqa: E731
    t = ["# Generado por pipeline/scripts/16_publicar.py", "languagesystem DFLT dflt;", "languagesystem latn dflt;"]
    idiomas = []
    ccmp, locl, sueltas = [], [], []    # sueltas: fuera de `locl`, o valdrían para todos los idiomas
    arriba = [m for m in marcas if any(a.name == "_top" for a in u[m].anchors)]
    if hay("dotlessi", "dotlessj"):
        abajo = [m for m in marcas if any(a.name == "_bottom" for a in u[m].anchors)] if ID.activo() else []
        con = f"\n    sub [i j]' [{' '.join(abajo)}] [{' '.join(arriba)}] by [dotlessi dotlessj];" if abajo else ""
        ccmp.append(f"  lookup sin_punto {{\n    sub [i j]' [{' '.join(arriba)}] by [dotlessi dotlessj];{con}\n  }} sin_punto;")
    if hay("uni030C.alt"):
        ccmp.append("  lookup caron_lateral {\n    sub [d l L t] uni030C' by uni030C.alt;\n  } caron_lateral;")
    if hay("i.loclTRK"):
        idiomas += ["TRK ", "AZE ", "CRT ", "KAZ ", "TAT "]
        sueltas.append("lookup turco { sub i by i.loclTRK; } turco;")
        locl += [f"  script latn; language {x.strip()} exclude_dflt; lookup turco;" for x in ("TRK", "AZE", "CRT", "KAZ", "TAT")]
    if hay("Scedilla", "scedilla", "uni0218", "uni0219"):
        idiomas += ["ROM ", "MOL "]
        sueltas.append("lookup rumano { sub Scedilla by uni0218; sub scedilla by uni0219; } rumano;")
        locl += [f"  script latn; language {x} exclude_dflt; lookup rumano;" for x in ("ROM", "MOL")]
    if hay("periodcentered.loclCAT", "l", "L"):
        idiomas.append("CAT ")
        sueltas.append("lookup catalan {\n    sub l periodcentered' l by periodcentered.loclCAT;\n"
                    "    sub L periodcentered' L by periodcentered.loclCAT.case;\n} catalan;")
        locl.append("  script latn; language CAT exclude_dflt; lookup catalan;")
    t += [f"languagesystem latn {x.strip()};" for x in idiomas]
    t += sueltas
    if ccmp:
        t.append("feature ccmp {\n" + "\n".join(ccmp) + "\n} ccmp;")
    if locl:
        t.append("feature locl {\n" + "\n".join(locl) + "\n} locl;")
    if C.VERSALITAS:
        t += V.funciones(u)
    cif = [n for n in H_CIFRAS if n + ".pnum" in u]
    if cif:
        a, b = " ".join(cif), " ".join(n + ".pnum" for n in cif)
        t.append(f"feature pnum {{\n  sub [{a}] by [{b}];\n}} pnum;")
        t.append(f"feature tnum {{\n  sub [{b}] by [{a}];\n}} tnum;")
    if hay("ordfeminine", "ordmasculine"):
        c = "[" + " ".join(H_CIFRAS) + "]"
        t.append(f"feature ordn {{\n  sub {c} [a A]' by ordfeminine;\n  sub {c} [o O]' by ordmasculine;\n}} ordn;")
    vol = ("uni2070", "onesuperior", "twosuperior", "threesuperior", *(f"uni{0x2070 + i:04X}" for i in range(4, 10)))
    baj = [f"uni{0x2080 + i:04X}" for i in range(10)]
    for tag, ns in (("sups", vol), ("sinf", baj), ("subs", baj)):
        ps = [(c, n) for c, n in zip(H_CIFRAS, ns) if n in u]
        if ps:
            t.append(f"feature {tag} {{\n  sub [{' '.join(c for c, _ in ps)}] by [{' '.join(n for _, n in ps)}];\n}} {tag};")
    fr = [(a, b, n) for a, b, n in (("one", "two", "onehalf"), ("one", "four", "onequarter"), ("three", "four", "threequarters"),
                                    ("one", "three", "onethird"), ("two", "three", "twothirds"), ("one", "eight", "oneeighth"),
                                    ("three", "eight", "threeeighths"), ("five", "eight", "fiveeighths"), ("seven", "eight", "seveneighths")) if n in u]
    if fr and hay("slash"):
        t.append("feature frac {\n" + "\n".join(f"  sub {a} [slash{' fraction' if hay('fraction') else ''}] {b} by {n};" for a, b, n in fr) + "\n} frac;")
    lig = [(a, b, n) for a, b, n in (("f", "i", "fi"), ("f", "l", "fl")) if n in u]
    if lig:                                            # después de c2sc/smcp: en versalitas ya no hay f
        t.append("feature liga {\n" + "\n".join(f"  sub {a} {b} by {n};" for a, b, n in lig) + "\n} liga;")
    if C.KERN_FEA.exists():
        t.append(_kern(u, u.info.styleName))
    return "\n\n".join(t) + "\n"


def _kern_de(estilo):
    """kern.fea con los valores del maestro: los de sources/kern-<maestro>.fea mandan en ese peso. Todos
    los maestros llevan los mismos pares, en el mismo orden, para que la variable pueda interpolarlos."""
    linea = re.compile(r"^([ \t]*(?:enum )?pos (\S+) (\S+) )(-?\d+);", re.M)
    fea = C.KERN_FEA.read_text(encoding="utf-8")
    propios = {f.stem.split("-", 1)[1]: {(m[2], m[3]): int(m[4]) for m in linea.finditer(f.read_text(encoding="utf-8"))}
               for f in sorted(C.KERN_FEA.parent.glob(C.KERN_FEA.stem + "-*.fea"))}
    if not propios:
        return fea
    # la itálica, si no tiene kerning propio, usa el de su recta
    recta, e = estilo.replace("Italic", "").strip() or "Regular", C.ESTILOS or {}
    mio = propios.get(estilo.replace(" ", ""), propios.get(recta))
    while mio is None and recta != C.ESTILO_DIBUJO and recta in e:      # el de la fuente de la que sale
        de = F.origen(e, recta)
        if len(de) == 2 and de[0] == C.ESTILO_DIBUJO and de[1] in propios:      # entre dos: el kerning, también
            u = min(1, (e[recta]["asta"] - e[de[0]]["asta"]) / (e[de[1]]["asta"] - e[de[0]]["asta"]))
            base = {(m[2], m[3]): int(m[4]) for m in linea.finditer(fea)}
            mio = {p: round(base.get(p, 0) + u * (propios[de[1]].get(p, base.get(p, 0)) - base.get(p, 0))) for p in {*base, *propios[de[1]]}}
            break
        recta = de[-1]
        mio = propios.get(recta)
    mio = mio or {}
    hay = {(m[2], m[3]) for m in linea.finditer(fea)}
    fea = linea.sub(lambda m: f"{m[1]}{mio.get((m[2], m[3]), int(m[4]))};", fea)
    nuevos = sorted({p for d in propios.values() for p in d} - hay)
    cierre = fea.index("} kern_pares;") if "} kern_pares;" in fea else fea.rindex("} kern;")
    return fea[:cierre] + "".join(f"    pos {a} {b} {mio.get((a, b), 0)};\n" for a, b in nuevos) + fea[cierre:]


def _kern(u, estilo=""):
    """kern.fea con las letras acentuadas nuevas en la clase de su base."""
    fea = _kern_de(estilo)
    igual = {"Dcroat": "D", "Eth": "D", "Lslash": "L", **ID.CLASE}
    extra = {}
    for gl in u:
        if gl.unicodes and gl.unicodes[0] in C.COMPOSITES:
            pz = CO.piezas(chr(gl.unicodes[0]))
            if pz and pz[2] != "lateral":              # ď ľ ť acaban en el carón: no heredan el kerning
                extra.setdefault(pz[0], []).append(gl.name)
    for n, b in igual.items():
        if n in u:
            extra.setdefault(b, []).append(n)
    for n, ch in ID.HECHAS.items():                    # ấ con la a, ớ con la o…
        b = ch if ch.isascii() else igual.get(_nombre(ord(ch)))
        if b and n in u:
            extra.setdefault(b, []).append(n)

    def completar(m):
        ns = m.group(2).split()
        for x in list(ns):
            for y in extra.get(x, []):
                if y not in ns:
                    ns.append(y)
        return f"@{m.group(1)} = [{' '.join(x for x in ns if x in u)}];"

    fea = re.sub(r"@(\w+) = \[([^\]]*)\];", completar, fea)
    fea = "\n".join(ln for ln in fea.splitlines() if not ln.startswith("languagesystem"))
    extra_it = dict((C.ITALICA or {}).get("kern", {})) if "Italic" in estilo else {}      # la f con cola choca donde la recta no
    ls = [f"  pos {x} {y} {v};" for (x, y), v in extra_it.items() if x in u and y in u]
    if ls:
        fea = "feature kern {\n" + "\n".join(ls) + "\n} kern;\n\n" + fea
    return fea + "\n\n" + V.kern(fea, u) if C.VERSALITAS else fea


def _corregidas(estilo):
    """¿Hay algo corregido a mano en las hojas de ese estilo?"""
    man = F.K._manifiesto(F.HOJAS_FAMILIA / estilo)
    return bool(man) and any(h == PROPIA for f in man["familias"].values() for h in f.values())


def _fundir(u):
    """Funde solo los glifos cuyas piezas se enciman (ogonek, cedilla, barras). fontmake ya no une contornos: al
    repetir la unión dejaba astillas de una unidad."""
    import pulir
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    for gl in u:
        pen = DecomposingRecordingPen(u)
        gl.draw(pen)
        cs = H.contours_of(pen.value)
        f = pulir.forma(cs) if cs else (0, 0, 0)
        if not cs or gl.components and f[0] + f[1] == len(cs) and not f[2]:
            continue
        cs = pulir.limpiar(sys.modules[__name__], cs)
        gl.clearContours()
        gl.clearComponents()
        pen = gl.getPen()
        for c in cs:
            for op, a in c:
                getattr(pen, op)(*[(int(round(x)), int(round(y))) for x, y in a])
    return u


def estilos_finales(e=None, ms=None, uni=None, avisos=()):
    """({estilo: propuesta}, {estilo: con las hojas clave aplicadas}, unicodes, notas de cada clave), con itálicas y
    sin inclinar. Cada itálica sale de su recta ya corregida."""
    import claves
    import pulir
    if ms is None:
        e, ms, uni, avisos = maestros()
    yo, base, final, notas, informe = sys.modules[__name__], {}, {}, {}, {}
    recta = ms[C.ESTILO_DIBUJO]
    inclinada = IT.maestro(yo, C.ESTILO_DIBUJO, *recta, uni) if C.ITALICA else None
    for m in ms:
        asta, propias = F.medida_n(ms[m][0]["n"])[0], F.hojas_de(m) if m != C.ESTILO_DIBUJO else ms[m][0]
        g, adv = ms[m]
        if m != C.ESTILO_DIBUJO:
            g, adv, informe[m] = pulir.pulir(yo, g, adv, *recta, asta, {*propias, *DIBUJADOS.get(m, ())})
        base[m] = g, adv
        g, adv, notas[m] = claves.aplicar(yo, m, g, adv, uni, propias, recta[0])
        final[m] = g, adv
        if C.ITALICA:
            it = IT.nombre(m)
            propias = F.hojas_de(IT.carpeta(m)) if _corregidas(IT.carpeta(m)) else ()
            gi, ai, informe[it] = pulir.pulir(yo, *IT.maestro(yo, m, g, adv, uni), *inclinada, F.medida_n(g["n"])[0], {*propias, *DIBUJADOS.get(m, ())})
            base[it] = gi, ai
            gi, ai, notas[it] = claves.aplicar(yo, it, gi, ai, uni, propias, recta[0])
            final[it] = gi, ai
        aire = (e or C.ESTILOS)[m].get("aire", 0)
        if aire:                                       # al final y parejo: la itálica estrecha algunos lados
            for x in [m] + ([IT.nombre(m)] if C.ITALICA else []):
                final[x] = abrir(*final[x], uni, aire)
    for a in avisos:
        print("AVISO:", a)
    for m, x in informe.items():
        if x:
            print(f"pulido {m}: " + " · ".join(f"{n} ({q})" for n, q in sorted(x.items())))
    return base, final, uni, notas


def fuentes():
    from fontTools.designspaceLib import AxisDescriptor, DesignSpaceDocument, InstanceDescriptor, SourceDescriptor
    e, ms, uni, avisos = maestros()
    if DEST.exists():
        shutil.rmtree(DEST)
    DEST.mkdir(parents=True)
    slug = C.FAMILY.replace(" ", "")
    if C.SEPARADAS:
        rutas, yo = [], sys.modules[__name__]
        import claves
        base, final, uni, claves_ = estilos_finales(e, ms, uni, avisos)
        claves.hojas(base, uni, base[C.ESTILO_DIBUJO][0])      # lo corregido se conserva
        claves.lamina(final)
        for m, (g, adv) in final.items():
            recto = m.replace("Italic", "").strip() or "Regular"      # «Italic» a secas es la de la Regular
            gi, ai, ui = ID.anadir(yo, m, g, adv, uni)
            u = _ufo(m, e[recto]["wght"], gi, ai, ui)
            if "Italic" in m:
                u = IT.inclinar_ufo(u, ui)
            rutas.append(DEST / f"{slug}-{m.replace(' ', '')}.ufo")
            _fundir(u).save(rutas[-1], overwrite=True)
        for m, x in claves_.items():
            for n, t in x.items():
                print(f"clave {m} · {n}: {t}")
        return rutas
    ds = DesignSpaceDocument()
    orden = sorted(ms, key=lambda m: e[m]["wght"])
    eje = AxisDescriptor(tag="wght", name="Weight")
    eje.map = [(v["wght"], v["asta"]) for v in sorted(e.values(), key=lambda v: v["wght"])]
    pesos = [v["wght"] for v in e.values()]
    eje.minimum, eje.maximum = min(pesos), max(pesos)
    eje.default = 400 if 400 in [e[m]["wght"] for m in orden] else e[orden[0]]["wght"]
    ds.addAxis(eje)
    for m in orden:
        u = _ufo(m, e[m]["wght"], *ms[m], uni)
        nom = f"{slug}-{m.replace(' ', '')}.ufo"
        u.save(DEST / nom, overwrite=True)
        s = SourceDescriptor(filename=nom, path=str(DEST / nom), name=m, familyName=C.FAMILY, styleName=m)
        s.location = {"Weight": e[m]["asta"]}
        ds.addSource(s)
        print(f"{C.rel(DEST / nom)}: {len(u)} glifos")
    for n, v in e.items():
        ds.addInstance(InstanceDescriptor(familyName=C.FAMILY, styleName=n, name=f"{C.FAMILY} {n}",
                                          postScriptFontName=f"{slug}-{n.replace(' ', '')}", location={"Weight": v["asta"]}))
    ruta = DEST / f"{slug}.designspace"
    ds.write(str(ruta))
    for a in avisos:
        print("AVISO:", a)
    return ruta


# --- Compilar -----------------------------------------------------------------------------------------------

# Alfabetos que Office da por completos si la fuente los declara: bit de ulUnicodeRange -> letras base mínimas.
# Con Δ, Ω y π sueltas la herramienta declara griego, y Word pinta una muestra □□□ junto al nombre.
ALFABETOS = {7: (range(0x391, 0x3CA), 48), 9: (range(0x410, 0x450), 60)}


def _declarar(f):
    """OS/2: solo los alfabetos que la fuente cubre de verdad, y PANOSE de texto con su peso e inclinación."""
    o, c = f["OS/2"], f.getBestCmap()
    bits = o.getUnicodeRanges()
    o.setUnicodeRanges({b for b in bits if b not in ALFABETOS or sum(x in c for x in ALFABETOS[b][0]) >= ALFABETOS[b][1]})
    if not any(vars(o.panose).values()):
        o.panose.bFamilyType = 2                                                    # texto latino
        if C.CLASE == "sans":
            o.panose.bSerifStyle = 11                                               # sin remates
        o.panose.bWeight = max(2, min(11, round(o.usWeightClass / 100) + 1))        # 400 -> 5, 700 -> 8
        o.panose.bLetterForm = 9 if f["head"].macStyle & 2 else 2                   # inclinada o recta


def _rematar(rutas):
    """Lo que tiene que ser idéntico en toda la familia: win, gasp y nombres."""
    from fontTools.ttLib import TTFont
    fs = {p: TTFont(str(p)) for p in rutas}
    arriba = max(f["head"].yMax for f in fs.values())
    abajo = max(-f["head"].yMin for f in fs.values())
    for p, f in fs.items():
        f["OS/2"].usWinAscent, f["OS/2"].usWinDescent = arriba, abajo
        _declarar(f)
        f["name"].removeNames(platformID=1)
        if "glyf" in f and "fpgm" not in f:            # sin instrucciones: que el sistema suavice siempre
            from fontTools import ttLib
            from fontTools.ttLib.tables import ttProgram
            f["gasp"] = ttLib.newTable("gasp")
            f["gasp"].gaspRange, f["gasp"].version = {0xFFFF: 15}, 1
            f["prep"] = ttLib.newTable("prep")
            f["prep"].program = ttProgram.Program()
            f["prep"].program.fromAssembly(["PUSHW[]", "511", "SCANCTRL[]", "PUSHB[]", "4", "SCANTYPE[]"])
        f.save(str(p))


PESOS = {300: "Light", 400: "Regular", 500: "Medium", 600: "SemiBold", 700: "Bold", 800: "ExtraBold", 900: "Black"}


def _pesos_variable(e):
    """La variable nombra todos los pesos estándar que caben en su eje, no solo los estáticos."""
    a, b = min(v["wght"] for v in e.values()), max(v["wght"] for v in e.values())
    return {n: w for w, n in PESOS.items() if a <= w <= b}


def _stat(ruta, e):
    from fontTools.otlLib.builder import buildStatTable
    from fontTools.ttLib import TTFont
    f = TTFont(str(ruta))
    vals = []
    from fontTools.ttLib.tables._f_v_a_r import NamedInstance
    f["fvar"].instances = []
    for n, w in _pesos_variable(e).items():
        ins = NamedInstance()
        ins.coordinates = {"wght": w}
        ins.subfamilyNameID = f["name"].addMultilingualName({"en": n}, ttFont=f, windows=True, mac=False)
        f["fvar"].instances.append(ins)
        d = {"name": n, "value": w}
        if w == 400:
            d.update(flags=2, linkedValue=700)         # Regular ↔ Bold; se omite en el nombre
        vals.append(d)
    buildStatTable(f, [{"tag": "wght", "name": "Weight", "ordering": 0, "values": vals}], elidedFallbackName=2, macNames=False)
    f.save(str(ruta))


def construir():
    if C.SEPARADAS:
        return separadas()
    ds = fuentes()
    e = F.estilos()
    slug = C.FAMILY.replace(" ", "")
    dirs = {k: C.FONTS / k for k in ("ttf", "otf", "webfonts", "variable")}
    for d in dirs.values():
        shutil.rmtree(d, ignore_errors=True)
        d.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = [sys.executable, "-m", "fontmake", "-m", str(ds), "--verbose", "ERROR"]
        subprocess.run([*base, "-i", "-o", "ttf", "--output-dir", str(dirs["ttf"])], check=True, cwd=tmp)
        subprocess.run([*base, "-i", "-o", "otf", "--output-dir", str(dirs["otf"])], check=True, cwd=tmp)
        var = dirs["variable"] / f"{slug}[wght].ttf"
        subprocess.run([*base, "-o", "variable", "--output-path", str(var)], check=True, cwd=tmp)
    shutil.rmtree(DEST / "instance_ufos", ignore_errors=True)
    _stat(var, e)
    ttfs = sorted(dirs["ttf"].glob("*.ttf"))
    if C.AUTOHINT:
        import ttfautohint
        for p in ttfs:
            p.write_bytes(ttfautohint.ttfautohint(in_buffer=p.read_bytes(), no_info=True))
            _gasp(p)
    _rematar([*ttfs, *sorted(dirs["otf"].glob("*.otf")), var])
    from fontTools.ttLib import TTFont
    for p in [*ttfs, var]:
        f = TTFont(str(p))
        f.flavor = "woff2"
        f.save(str(dirs["webfonts"] / (p.stem + ".woff2")))
    for d in dirs.values():
        for p in sorted(d.iterdir()):
            print(f"{C.rel(p)}  {p.stat().st_size / 1024:.0f} KB")


def separadas():
    """Una fuente por estilo: TTF, OTF y WOFF2, sin variable."""
    from fontTools.ttLib import TTFont
    ufos = fuentes()
    dirs = {k: C.FONTS / k for k in ("ttf", "otf", "webfonts", "variable")}
    for d in dirs.values():
        shutil.rmtree(d, ignore_errors=True)
    del dirs["variable"]
    for d in dirs.values():
        d.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        for ext in ("ttf", "otf"):
            for u in ufos:
                subprocess.run([sys.executable, "-m", "fontmake", "-u", str(u), "--verbose", "ERROR", "--keep-overlaps", "-o", ext,
                                "--output-dir", str(dirs[ext])], check=True, cwd=tmp)
    ttfs = sorted(dirs["ttf"].glob("*.ttf"))
    if C.AUTOHINT:
        import ttfautohint
        for p in ttfs:
            p.write_bytes(ttfautohint.ttfautohint(in_buffer=p.read_bytes(), no_info=True))
            _gasp(p)
    _rematar([*ttfs, *sorted(dirs["otf"].glob("*.otf"))])
    for p in ttfs:
        f = TTFont(str(p))
        f.flavor = "woff2"
        f.save(str(dirs["webfonts"] / (p.stem + ".woff2")))
    for d in dirs.values():
        for p in sorted(d.iterdir()):
            print(f"{C.rel(p)}  {p.stat().st_size / 1024:.0f} KB")


def _gasp(p):
    """Con ttfautohint: el bit 3 de head (tamaños enteros) y gasp para todos los tamaños."""
    from fontTools import ttLib
    f = ttLib.TTFont(str(p))
    f["head"].flags |= 1 << 3
    f["gasp"] = ttLib.newTable("gasp")
    f["gasp"].gaspRange, f["gasp"].version = {0xFFFF: 15}, 1
    f.save(str(p))


def main():
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if orden == "hojas":
        extra = sys.argv[sys.argv.index("--conservar") + 1].split(",") if "--conservar" in sys.argv else []
        hojas([x for x in extra if x])
    elif orden == "versalitas":
        if not C.VERSALITAS:
            sys.exit("define VERSALITAS en proyecto.py (docs/versalitas.md)")
        V.hojas(sys.modules[__name__])
    elif orden == "recoger":
        recoger(sys.argv[2:] or [C.ESTILO_DIBUJO])
    elif orden == "fuentes":
        fuentes()
    elif orden == "construir":
        construir()
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
