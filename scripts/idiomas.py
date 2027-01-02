"""Letras y marcas para todos los idiomas latinos (ver docs/idiomas.md).

Lo usa 16_publicar.py cuando proyecto.py define IDIOMAS = True y existe proyecto/idiomas.py, que da
las letras base nuevas (`formas`) a partir de las de cada fuente. Este módulo suma las versalitas de
las mayúsculas nuevas, respeta lo corregido en hojas/idiomas/<fuente>/ y arma, con componentes, toda
letra latina precompuesta de Unicode cuya base y marcas estén en la fuente (ấ, ṹ, ḗ, ǭ…).

    python pipeline/scripts/idiomas.py hojas    → hojas/idiomas/<fuente>/ para corregir a mano; conserva lo corregido
"""
import importlib
import importlib.util
import json
import re
import sys
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import composicion as CO  # noqa: E402
import config as C  # noqa: E402
import italica as IT  # noqa: E402

GANCHO = C.ROOT / "proyecto" / "idiomas.py"
HOJAS = C.ROOT / "hojas" / "idiomas"
RANGOS = (range(0xC0, 0x250), range(0x1E00, 0x1F00))      # letras precompuestas
JUNTO = {"acute", "grave", "hookabove"}                    # vietnamita: al lado del circunflejo, no encima
NUEVAS = set()      # letras y versalitas que añadió este módulo en la fuente en curso
MARCAS = {}         # {glifo de la fuente en curso: (código, clase)}
HECHAS = {}         # {letra con marcas: su letra base}, en la fuente en curso
CLASE = {}          # {letra nueva: letra de la que hereda el kerning}
AIRE = 26           # entre dos marcas apiladas


def activo():
    return bool(C.IDIOMAS) and GANCHO.is_file()


def pedido(code):
    """¿Entra este carácter? IDIOMAS = True los admite todos; con una cadena, solo los que nombra."""
    return C.IDIOMAS is True or chr(code) in C.IDIOMAS


def _proyecto():
    spec = importlib.util.spec_from_file_location("idiomas_proyecto", GANCHO)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def fundido(cs):
    """Áreas de la silueta que forman las piezas, con los contornos aplanados: positivas las piezas y negativas las
    contraformas. Sirve para comprobar una unión: con trazos casi tangentes, el motor de curvas puede devolver un
    dibujo roto sin avisar."""
    import pyclipper
    from contornos import _flatten
    pc, hay = pyclipper.Pyclipper(), False
    for c in cs:
        try:
            pc.AddPath([(round(x * 64), round(y * 64)) for x, y in _flatten(c)], pyclipper.PT_SUBJECT, True)
            hay = True
        except pyclipper.ClipperException:             # contorno sin área
            pass
    if not hay:
        return []
    return [pyclipper.Area(x) / 4096 for x in pc.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)]


def tinta(cs):
    """Área que cubren las piezas."""
    return sum(fundido(cs))


def unir(cs, mini=0):
    """Funde las piezas en un solo dibujo. Si el resultado no cubre lo mismo que las piezas, usa otro motor."""
    debe = tinta(cs)
    try:
        r = _unir(cs, mini)
        if abs(tinta(r) - debe) <= 150 + mini + .002 * debe:
            return r
    except Exception:  # noqa: BLE001 - el motor falla de varias formas; el otro decide
        r = None
    otra = _unir_alt(cs, mini)
    if r is None or abs(tinta(otra) - debe) < abs(tinta(r) - debe):
        return otra
    return r


def _unir_alt(cs, mini=0):
    """La misma unión con booleanOperations, que trabaja con polígonos y recupera las curvas."""
    from booleanOperations.booleanOperationManager import BooleanOperationManager
    from fontTools.pens.recordingPen import RecordingPen
    from ufoLib2.objects import Glyph
    H = importlib.import_module("11_hojas")
    gl = Glyph("x")
    pen = gl.getPen()
    for c in cs:
        for op, a in c:
            getattr(pen, op)(*[(round(x), round(y)) for x, y in a])
    sal = Glyph("y")
    BooleanOperationManager.union(list(gl.contours), sal.getPointPen())
    rec = RecordingPen()
    sal.draw(rec)
    out = []
    for c in H.contours_of(rec.value):
        x0, y0, x1, y1 = H.bounds([c])
        if min(x1 - x0, y1 - y0) > 9 and (x1 - x0) * (y1 - y0) > 700 and tinta([c]) >= mini:
            out.append(c)
    return out


def _unir(cs, mini=0):
    """Funde las piezas en un solo dibujo y quita astillas (y, si se pide, contornos de menos área que `mini`)."""
    import pathops
    from fontTools.pens.basePen import decomposeQuadraticSegment
    from fontTools.pens.recordingPen import RecordingPen
    H = importlib.import_module("11_hojas")
    for paso in (0, 1, 2, 3, 4):                       # con piezas casi coincidentes puede fallar: se redondea y se separa un pelo
        p = pathops.Path()
        pen = p.getPen()
        for i, c in enumerate(cs):
            for op, a in c:
                getattr(pen, op)(*(a if not paso else [(round(x) + .13 * paso * (i % 3), round(y) + .07 * paso * (i % 2)) for x, y in a]))
        try:
            p.simplify(fix_winding=True, keep_starting_points=False)
            break
        except pathops.PathOpsError:
            if paso == 4:
                raise
    rec = RecordingPen()
    chicos = [abs(c.area) < mini for c in p.contours]
    p.draw(rec)
    ops, ult = [], (0, 0)
    for op, x in rec.value:                            # al fundir puede devolver curvas cuadráticas: se pasan a cúbicas
        if op == "qCurveTo":
            for c, q in decomposeQuadraticSegment(x):
                ops.append(("curveTo", (tuple(u + 2 / 3 * (v - u) for u, v in zip(ult, c)), tuple(u + 2 / 3 * (v - u) for u, v in zip(q, c)), q)))
                ult = q
            continue
        ops.append((op, x))
        ult = x[-1] if x else ult
    out = []
    for i, c in enumerate(H.contours_of(ops)):
        x0, y0, x1, y1 = H.bounds([c])
        if mini and i < len(chicos) and chicos[i]:
            continue
        if min(x1 - x0, y1 - y0) > 9 and (x1 - x0) * (y1 - y0) > 700:
            out.append(c)
    return out


def _normal(P, cs):
    """Exteriores antihorarios y contraformas horarias, sin arcos cuadráticos."""
    from contornos import reverse
    area, dentro = P._area, P._dentro
    return [c if (area(c) > 0) == (sum(dentro(c, d) for d in cs) % 2 == 0) else reverse(c) for c in cs]


def _hojas(fuente):
    """({glifo: contornos}, {glifo: huella}) de las hojas de esa fuente; las itálicas se devuelven sin inclinar."""
    H = importlib.import_module("11_hojas")
    m = HOJAS / fuente.replace(" ", "") / "manifiesto.json"
    if not m.exists():
        return {}, {}
    man = json.loads(m.read_text(encoding="utf-8"))
    H.FAMILIAS.update(man["familias_extra"])
    out, firmas = {}, {}
    for fam, huellas in man["familias"].items():
        ruta = m.parent / f"{fam}.svg"
        if ruta.exists():
            out.update({n: cs for n, cs in H.leer_hoja(ruta, man["anchos"])[0].items() if cs})
            firmas.update(huellas)
    return {n: cs for n, cs in out.items() if n in firmas}, firmas


def letras(P, fuente, g, adv, crudas=False):
    """{letra nueva: (contornos, avance, código)}, {marca: (contornos, código, clase, contornos altos)}."""
    pesar = lambda cs, *r: P.pesar(P.F._normal(unir(cs)), *r)  # noqa: E731
    mod = _proyecto()
    L, K = mod.formas(g, adv, pesar)
    L = {n: v for n, v in L.items() if pedido(v[2])}
    K = {n: v for n, v in K.items() if pedido(v[1])}
    CLASE.clear()
    CLASE.update(getattr(mod, "COMO", {}))
    L = {n: (_normal(P, unir(cs)), a, u) for n, (cs, a, u) in L.items()}
    if not crudas:
        dib, firmas = _hojas(fuente)
        for n, cs in dib.items():
            if n in L and not P.H.same(cs, firmas[n]):                      # corregida a mano: manda, con sus mismos lados
                cs = _normal(P, IT.enderezar(cs) if "Italic" in fuente else cs)
                v, a, u = L[n]
                b, h = P.H.bounds(v), P.H.bounds(cs)
                L[n] = (P._mover(cs, b[0] - h[0]), a - b[2] + b[0] + h[2] - h[0], u)
    return L, K


def anadir(P, fuente, g, adv, uni):
    """(contornos, avances, códigos) con las letras, versalitas y marcas nuevas. Lo que ya había no se toca."""
    MARCAS.clear()
    NUEVAS.clear()
    CLASE.clear()
    if not activo():
        return g, adv, uni
    g, adv, uni0 = dict(g), dict(adv), uni
    uni = dict(uni)
    L, K = letras(P, fuente, g, adv)
    hechos = set(uni.values()) | {u for v in P.DOBLES.values() for u in v}
    asta = P.F.medida_n(g["n"])[0]
    for n, (cs, a, u) in L.items():
        nueva = n in getattr(_proyecto(), "SUSTITUYE", ())
        if (u in hechos or n in g) and not nueva:
            continue
        g[n], adv[n], uni[n] = cs, a, u
        NUEVAS.add(n)
        sc = P.V.nombre(u) if C.VERSALITAS and chr(u).isupper() else None
        if sc and (nueva or sc not in g):
            v = P.V.propuesta(P, P.F._normal(cs), asta, n)
            b, k = P.H.bounds(cs), P.H.bounds(v)
            f = C.VERSALITAS.get("lados", .95)
            li, ld = b[0] * f, (a - b[2]) * f
            NUEVAS.add(sc)
            g[sc], adv[sc] = P._mover(v, li - k[0]), li + k[2] - k[0] + ld
    for n, (cs, u, clase, alta) in K.items():
        for nn, dib in ((n, cs), (n + ".case", alta)):
            if dib and nn not in g:
                dib = _normal(P, unir(dib))
                b = P.H.bounds(dib)
                x = 0 if clase == "fija" else 30 - b[0]
                g[nn], adv[nn] = P._mover(dib, x), b[2] - b[0] + 60
        MARCAS[n] = (u, clase)
    assert all(uni[n] == u for n, u in uni0.items())
    return g, adv, uni


# --- Armado en el UFO ----------------------------------------------------------------------------------

def _cadena(ch, de):
    """(letra base dibujada, [marcas]) deshaciendo la descomposición canónica paso a paso."""
    marcas = []
    while ord(ch) not in de:
        d = unicodedata.decomposition(ch)
        if not d or "<" in d or len(d.split()) != 2:
            return None
        a, m = d.split()
        marcas.insert(0, int(m, 16))
        ch = chr(int(a, 16))
    return ch, marcas


def marcas_ufo(u, tinta, hay):
    """Marcas combinantes nuevas, con sus anclas. Devuelve sus nombres."""
    from ufoLib2.objects import Anchor, Component
    out = []
    r = lambda v: int(round(v))  # noqa: E731
    for n, (code, clase) in MARCAS.items():
        gn = f"uni{code:04X}"
        if gn in u or not hay(n):
            continue
        b = tinta(n)
        gl = u.newGlyph(gn)
        gl.unicodes, gl.width = [code], 0
        x = 0 if clase == "fija" else (b[0] + b[2]) / 2 if clase in ("arriba", "abajo") else b[0]
        gl.components.append(Component(n, (1, 0, 0, 1, -r(x), 0)))
        if clase == "arriba":
            gl.anchors.extend([Anchor(0, C.X_HEIGHT, "_top"), Anchor(0, r(C.X_HEIGHT + b[3] - 560), "top")])
        elif clase == "abajo":
            gl.anchors.extend([Anchor(0, 0, "_bottom"), Anchor(0, r(b[1]) + 20, "bottom")])
        elif clase == "costado":
            gl.anchors.append(Anchor(0, C.X_HEIGHT, "_topright"))
        out.append(gn)
    return out


def anclas(P, u, g, uni, hay):
    """Anclas de las letras nuevas, por su tinta: las altas llevan el acento arriba y las que bajan, abajo."""
    from ufoLib2.objects import Anchor
    r = lambda v: int(round(v))  # noqa: E731
    alto = C.X_HEIGHT + (P.H.bounds(g["acute.case"])[1] - P.H.bounds(g["acute"])[1] if hay("acute.case") else C.CAP_HEIGHT - C.X_HEIGHT)
    for n, code in uni.items():
        ch = chr(code)
        if n not in NUEVAS or not g.get(n) or unicodedata.category(ch) not in ("Lu", "Ll", "Lt"):
            continue
        base = {"ohorn": "o", "uhorn": "u", "Ohorn": "O", "Uhorn": "U"}.get(n)
        for nn, y in ((n, alto), (P.V.nombre(code) if C.VERSALITAS and ch.isupper() else None, C.VERSALITAS["alto"] if C.VERSALITAS else 0)):
            if not nn or not g.get(nn):
                continue
            x0, y0, x1, y1 = P.H.bounds(g[nn])
            if base:                                              # el cuerno no cuenta para centrar
                k = P.H.bounds(g[base if nn == n else base.lower() + ".sc"])
                x1 = x0 + k[2] - k[0]
            alta = y1 > C.X_HEIGHT + 60 and not base or ch.isupper()
            u[nn].anchors.extend([Anchor(r((x0 + x1) / 2), r(y if alta else C.X_HEIGHT), "top"), Anchor(r((x0 + x1) / 2), r(min(0, y0 + 20)), "bottom"),
                                  Anchor(r((x0 + x1) / 2), 0, "ogonek"), Anchor(r(x1 + 20), r(y if alta else C.X_HEIGHT), "topright")])


def costados(P, u, g, uni, hay):
    """Ancla del costado superior derecho en las letras de siempre (punto y coma al costado)."""
    from ufoLib2.objects import Anchor
    if not any(clase == "costado" for _, clase in MARCAS.values()):
        return
    for n, code in uni.items():
        if g.get(n) and n in u and unicodedata.category(chr(code)) in ("Lu", "Ll") and not any(a.name == "topright" for a in u[n].anchors):
            x1, y1 = P.H.bounds(g[n])[2:]
            u[n].anchors.append(Anchor(int(round(x1 + 20)), C.X_HEIGHT if y1 < C.X_HEIGHT + 60 else C.CAP_HEIGHT, "topright"))


def componer(P, u, g, uni, tinta, hay):
    """Todas las letras latinas precompuestas que falten. Devuelve {glifo: letra base sin acento}."""
    from ufoLib2.objects import Anchor, Component
    de = {v: k for k, v in uni.items()}
    de.update({c: n for n, cs in P.DOBLES.items() for c in cs})
    r = lambda v: int(round(v))  # noqa: E731
    nombre_marca = {**{c: n for c, n in CO.MARCA.items()}, **{c: n for n, (c, _) in MARCAS.items()}}
    clase_marca = {n: cl for n, (_, cl) in MARCAS.items()}
    clase_marca.update({"cedilla": "abajo", "commaaccent": "abajo", "ogonek": "ogonek"})
    ya = {c for gl in u for c in gl.unicodes}
    hechas = {}

    def armar(nuevo, code, ch, marcas, base, alta, alto, dy_alta):
        """base: glifo; alto: altura de la letra; dy_alta: cuánto baja un acento .case (versalitas)."""
        b = tinta(base)
        anc = {a.name: a for a in u[base].anchors}
        cx = anc["top"].x if "top" in anc else (b[0] + b[2]) / 2
        piezas, arriba, abajo, cedilla = [], None, None, False
        for m in marcas:
            n = nombre_marca.get(m)
            if n == "cedilla" and ch in CO.CON_COMA and ch not in "gG":
                n = "commaaccent"
            if not n or not hay(n):
                return None
            cl = clase_marca.get(n, "arriba")
            if cl == "arriba":
                v = n + ".case" if alta and hay(n + ".case") else n
                k = tinta(v)
                dx = cx - (k[0] + k[2]) / 2
                dy = dy_alta if v.endswith(".case") else (alto - C.X_HEIGHT if alta else 0)
                if arriba:
                    p, pd, (q0, q1, q2, q3) = arriba
                    if p.split(".")[0] == "circumflex" and n in JUNTO:      # ấ ầ ẩ: a la derecha, a media altura
                        dx, dy = q2 - k[0] - {"acute": 30, "grave": 94}.get(n, 14), q1 + (.62 if n == "grave" else .46) * (q3 - q1) - k[1]
                    elif p.split(".")[0] == "breve" and n != "dotaccent":   # ắ: casi dentro del cuenco
                        dy = q3 - .30 * (q3 - q1) + AIRE * .8 - k[1]
                    else:
                        dy = q3 + AIRE - k[1]
                arriba = (v, dy, (k[0] + dx, k[1] + dy, k[2] + dx, k[3] + dy))
                piezas.append((v, dx, dy))
            elif cl == "abajo":
                k = tinta(n)
                x = anc["bottom"].x if "bottom" in anc else (b[0] + b[2]) / 2
                y = abajo - 20 - k[3] if abajo is not None else min(0, b[1] + 20) if b[1] < -60 else 0
                piezas.append((n, x - (k[0] + k[2]) / 2, y))
                abajo = k[1] + y
            elif cl == "ogonek":
                k = tinta(n)
                piezas.append((n, b[0] + (b[2] - b[0]) * CO.OGONEK.get(ch, .5) - (k[0] + .78 * (k[2] - k[0])), 0))
            elif cl == "costado":
                k = tinta(n)
                piezas.append((n, b[2] + 20 - k[0], 0))
            else:
                return None
        gl = u.newGlyph(nuevo)
        gl.unicodes = [code] if code else []
        gl.width = u[base].width
        # dos acentos de lado a lado: si el segundo se sale, la letra se ensancha lo justo
        sale = max([0] + [tinta(n)[2] + dx - gl.width - 40 for n, dx, _ in piezas])
        gl.width += r(sale)
        gl.components.append(Component(base))
        gl.components.extend([Component(n, (1, 0, 0, 1, r(dx), r(dy))) for n, dx, dy in piezas])
        top = arriba[2][3] + 60 if arriba else None
        for a in u[base].anchors:
            if a.name == "top":
                gl.anchors.append(Anchor(a.x, r(top - 120 if top else a.y), "top"))
            elif a.name == "bottom":
                gl.anchors.append(Anchor(a.x, r(abajo + 20 if abajo is not None else a.y), "bottom"))
            elif a.name == "topright":
                gl.anchors.append(Anchor(a.x, a.y, a.name))
        return gl

    for code in (c for rr in RANGOS for c in rr):
        ch = chr(code)
        if code in ya or not pedido(code) or unicodedata.category(ch) not in ("Lu", "Ll", "Lt"):
            continue
        pz = _cadena(ch, de)
        if not pz or not pz[1]:
            continue
        b0, ms = pz
        con_punto = b0 in CO.SIN_PUNTO and any(clase_marca.get(nombre_marca.get(m), "arriba") == "arriba" for m in ms)
        base = CO.SIN_PUNTO[b0] if con_punto and hay(CO.SIN_PUNTO[b0]) else de[ord(b0)]
        alta = b0.isupper() or (tinta(base)[3] > C.X_HEIGHT + 60 and base not in ("ohorn", "uhorn", "i", "j"))
        if armar(P._nombre(code), code, b0, ms, base, alta, C.CAP_HEIGHT if b0.isupper() else tinta(base)[3], 0) is None:
            continue
        hechas[P._nombre(code)] = b0
        sc = P.V.nombre(code) if C.VERSALITAS and ch.isupper() else None
        bsc = P.V.nombre(ord(b0)) if sc else None
        if sc and hay(bsc) and sc not in u:
            armar(sc, None, b0, ms, bsc, True, C.VERSALITAS["alto"], C.VERSALITAS["alto"] - C.CAP_HEIGHT)
    return hechas


# --- Hojas para corregir a mano -----------------------------------------------------------------------------

def hojas(P):
    """hojas/idiomas/<fuente>/: las letras base nuevas, por grupos de 24. Las itálicas, ya inclinadas."""
    e, ms, uni, _ = P.maestros()
    H = P.H
    for m in ms:
        for fuente, (g, adv) in ((m, ms[m]), *(((IT.nombre(m), IT.maestro(P, m, *ms[m], uni)),) if C.ITALICA else ())):
            ital = fuente != m
            dib, firmas = _hojas(fuente)
            propias = {n for n, cs in dib.items() if not H.same(cs, firmas[n])}
            L, _ = letras(P, fuente, g, adv)
            if not L:
                continue
            ns = sorted((n for n in L if unicodedata.category(chr(L[n][2]))[0] == "L" and unicodedata.category(chr(L[n][2])) != "Lm"), key=lambda n: (chr(L[n][2]).lower(), L[n][2]))
            cs = {n: (IT.inclinar(L[n][0]) if ital else L[n][0]) for n in ns}
            cs.update({n: IT.inclinar(g[n]) if ital else g[n] for n in ("n", "H")})
            cs = {n: P._mover(v, max(0, 10 - H.bounds(v)[0])) for n, v in cs.items()}
            av = {n: round(max(L[n][1] if n in L else adv[n], H.bounds(v)[2] + 60)) for n, v in cs.items()}
            fams = {f"L{i // 24 + 1:02d}-idiomas": {"glifos": ns[i:i + 24], "ref": ["n", "H"]} for i in range(0, len(ns), 24)}
            H.FAMILIAS.update(fams)
            dest = HOJAS / fuente.replace(" ", "")
            dest.mkdir(parents=True, exist_ok=True)
            man = {"fuente": fuente, "familias": {}, "familias_extra": fams, "anchos": av}
            for fam in fams:
                ruta = dest / f"{fam}.svg"
                hu = H.escribir_hoja(fam, cs, av, {n: L[n][2] for n in ns}, H.guias_de(g), ruta, titulo=f"{C.FAMILY} {fuente} · {fam}")
                man["familias"][fam] = {n: (P.PROPIA if n in propias else h) for n, h in hu.items()}
                t = ruta.read_text(encoding="utf-8")
                ruta.write_text(re.sub(r'width="([\d.]+)px" height="([\d.]+)px"', r'width="\1pt" height="\2pt"', t, count=1), encoding="utf-8")
            (dest / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
            print(f"{C.rel(dest)}: {len(fams)} hojas · conservadas: {' '.join(sorted(propias)) or 'ninguna'}")


if __name__ == "__main__":
    if not activo():
        sys.exit("proyecto.py no define IDIOMAS, o falta proyecto/idiomas.py")
    if sys.argv[1:] != ["hojas"]:
        sys.exit(__doc__)
    hojas(importlib.import_module("16_publicar"))
