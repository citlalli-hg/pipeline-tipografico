"""Versalitas de la familia (ver docs/versalitas.md): a partir de las mayúsculas del estilo dibujado,
reducidas sin perder grosor, o de las hojas de hojas/versalitas/ si ya están dibujadas.

Lo usa 16_publicar.py cuando proyecto.py define VERSALITAS. Los demás pesos salen de estas mismas
versalitas, como el resto de la familia: solo se dibujan una vez.
"""
import importlib
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import composicion as CO  # noqa: E402
import config as C  # noqa: E402

H = importlib.import_module("11_hojas")
HOJAS = C.ROOT / "hojas" / "versalitas"
CIFRAS = ("zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine")
SIGNOS = ("question", "exclam", "questiondown", "exclamdown", "ampersand")
FAMILIAS = {
    "V01-versalitas-a-m": {"glifos": [f"{c}.sc" for c in "abcdefghijklm"], "ref": ["n", "H"]},
    "V02-versalitas-n-z": {"glifos": [f"{c}.sc" for c in "nopqrstuvwxyz"], "ref": ["n", "H"]},
    "V03-versalitas-cifras": {"glifos": [f"{c}.sc" for c in CIFRAS + SIGNOS], "ref": ["n", "H"]},
}


def _agl(u):
    from fontTools.agl import UV2AGL
    return UV2AGL.get(u) or f"uni{u:04X}"


def nombre(code):
    """Nombre de la versalita de una mayúscula: A → a.sc, Á → aacute.sc, İ → idotaccent.sc."""
    if code == 0x130:
        return "idotaccent.sc"
    baja = chr(code).lower()
    return _agl(ord(baja)) + ".sc" if len(baja) == 1 and baja != chr(code) else None


def nombres(uni):
    """{glifo de caja alta, cifra o signo sin acento: su versalita}."""
    out = {n: nombre(u) for n, u in uni.items() if chr(u).isupper() and nombre(u)}
    out.update({n: n + ".sc" for n in CIFRAS + SIGNOS if n in uni})
    return out


def _hojas():
    """({versalita: contornos}, {versalita: huella}) de las hojas dibujadas."""
    m = HOJAS / "manifiesto.json"
    if not m.exists():
        return {}, {}
    man = json.loads(m.read_text(encoding="utf-8"))
    H.FAMILIAS.update(man["familias_extra"])
    out, firmas = {}, {}
    for fam, huellas in man["familias"].items():
        ruta = HOJAS / f"{fam}.svg"
        if ruta.exists():
            out.update({n: cs for n, cs in H.leer_hoja(ruta, man["anchos"])[0].items() if cs})
            firmas.update(huellas)
    return out, firmas


# Grosor final de cada trazo según el que tiene en la mayúscula, en proporción al asta: los remates y
# las astas delgadas suben, y los finos de las redondas bajan, para que convivan con las minúsculas.
CURVA = ((0, 0), (.14, .18), (.19, .22), (.29, .30), (.48, .37), (.63, .73), (.85, .92), (1, 1), (1.25, 1.1), (3, 2.6))
GRUESOS = {"N": .86, "M": .92, "W": .92, "S": .93}      # diagonales y espinas que se ven más negras


def corregidas():
    """Versalitas corregidas a mano en hojas/versalitas/."""
    dib, firmas = _hojas()
    return {n for n, cs in dib.items() if firmas.get(n) and not H.same(cs, firmas[n])}


def _grosor(t, s0, letra):
    x = t / s0
    for (x0, y0), (x1, y1) in zip(CURVA, CURVA[1:]):
        if x <= x1:
            y = y0 + (y1 - y0) * (x - x0) / (x1 - x0)
            break
    else:
        y = x * .87
    if x > .8:
        y *= {**GRUESOS, **C.VERSALITAS.get("gruesos", {})}.get(letra, 1)
    return y * s0


def propuesta(P, cs, s0, letra=""):
    """Mayúscula reducida a la altura de versalita, con los grosores de CURVA y no los de la escala."""
    k = C.VERSALITAS["alto"] / C.CAP_HEIGHT
    limpio = P.F._normal(cs)
    cs = limpio if [len(c) for c in limpio] != [len(c) for c in cs] else cs
    orig, (_, y0, _, y1) = cs, H.bounds(cs)
    grosor = P.F.grosor_nuevo
    P.F.grosor_nuevo = lambda t, a, b: _grosor(t, s0, letra) / k
    try:
        cs = P.pesar(cs, s0, s0 / k, C.VERSALITAS.get("ancho", 1.08))
    finally:
        P.F.grosor_nuevo = grosor
    # al engrosar, la esquina de un remate puede hundirse en el borde o salirse en pico: cada nodo
    # guarda al menos el 70 % de su distancia al borde de arriba y al de abajo
    def tope(y, o):
        return min(max(y, y0 + max(0, .7 * (min(o, y0 + 70) - y0))), y1 - max(0, .7 * (y1 - max(o, y1 - 70))))
    return [[(op, tuple((x * k, tope(y, q[1]) * k) for (x, y), q in zip(a, d))) for (op, a), (_, d) in zip(c, v)]
            for c, v in zip(cs, orig)]


def de_maestro(P, nuevo, g, uni, s1):
    """Versalitas de otro peso: de sus propias mayúsculas, más lo que se haya corregido a mano en la
    hoja del estilo dibujado (nodo a nodo). Con otros nodos, la hoja corregida se engruesa."""
    s0 = P.F.medida_n(g["n"])[0]
    dib, firmas = _hojas()
    for n, sc in nombres(uni).items():
        if sc not in g or not nuevo.get(n):
            continue
        cs = propuesta(P, nuevo[n], s1, n)
        if dib.get(sc) and not H.same(dib[sc], firmas.get(sc)):
            base = propuesta(P, g[n], s0, n)
            if not P.F.compatible(dib[sc], base):
                continue                               # se queda la engrosada
            cs = [[(op, tuple((x + p[0] - q[0], y + p[1] - q[1]) for (x, y), p, q in zip(a, d, e)))
                   for (op, a), (_, d), (_, e) in zip(c, v, w)] for c, v, w in zip(cs, dib[sc], base)]
        if C.SEPARADAS or [[op for op, _ in c] for c in cs] == [[op for op, _ in c] for c in g[sc]]:
            nuevo[sc] = cs                             # si no, se queda la que engruesa la del dibujo


def anadir(P, g, adv, uni, dibujadas=True):
    """Añade las versalitas al estilo dibujado (contornos y avances)."""
    s0 = P.F.medida_n(g["n"])[0]
    hechas = _hojas()[0] if dibujadas else {}
    f = C.VERSALITAS.get("lados", .95)
    abiertos = {"one": ("abierto", "abierto"), "four": ("abierto", "abierto"), "seven": ("abierto", "abierto")}
    for n, sc in nombres(uni).items():
        if not g.get(n):
            continue
        cs = hechas.get(sc) or propuesta(P, g[n], s0, n)
        a, b = H.bounds(g[n]), H.bounds(cs)
        li, ld = a[0], adv[n] - a[2]
        if n in CIFRAS and C.AVANCE_CIFRAS:            # proporcionales: van dentro de siglas y fechas
            li, ld = (C.LADOS_MAY[v] * .8 + 6 for v in abiertos.get(n, ("redondo", "redondo")))
        li, ld = li * f, ld * f
        g[sc], adv[sc] = [[(op, tuple((x + li - b[0], y) for x, y in p)) for op, p in c] for c in cs], li + b[2] - b[0] + ld


def hojas(P):
    """Escribe hojas/versalitas/ para corregir a mano; lo que ya se corrigió se conserva."""
    g, adv, uni = P.leer_dibujo(versalitas=False)
    dib, firmas = _hojas()
    propias = {n for n, cs in dib.items() if not H.same(cs, firmas.get(n))}
    anadir(P, g, adv, uni, dibujadas=False)
    for n in propias:
        g[n] = dib[n]
        adv[n] = max(adv[n], H.bounds(dib[n])[2] + 30)
    H.FAMILIAS.update(FAMILIAS)
    HOJAS.mkdir(parents=True, exist_ok=True)
    adv = {n: round(a) for n, a in adv.items()}
    man = {"versalitas": C.VERSALITAS, "familias": {}, "familias_extra": FAMILIAS,
           "anchos": {n: adv[n] for f in FAMILIAS.values() for n in f["glifos"] + f["ref"] if n in adv}}
    guias = [x for x in H.guias_de(g) if "sobresalto +" not in x[0]] + [(f"versalitas {C.VERSALITAS['alto']}", C.VERSALITAS["alto"], 1.6)]
    for fam in FAMILIAS:
        ruta = HOJAS / f"{fam}.svg"
        huellas = H.escribir_hoja(fam, g, man["anchos"], {}, guias, ruta, titulo=fam)
        man["familias"][fam] = {n: ([[-9999, -9999]] if n in propias else h) for n, h in huellas.items()}
        t = ruta.read_text(encoding="utf-8")           # en puntos: Affinity no reescala
        ruta.write_text(re.sub(r'width="([\d.]+)px" height="([\d.]+)px"', r'width="\1pt" height="\2pt"', t, count=1), encoding="utf-8")
    (HOJAS / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{C.rel(HOJAS)}: {len(FAMILIAS)} hojas · conservadas: {' '.join(sorted(propias)) or 'ninguna'}")


def acentuadas(u, g, uni, tinta, hay, borde):
    """Versalitas con acento, como componentes: [(glifo, letra base, clase)]."""
    from ufoLib2.objects import Component
    de, out = {v: k for k, v in uni.items()}, []
    alto = C.VERSALITAS["alto"]
    for code in C.COMPOSITES:
        ch0 = chr(code)
        pz = CO.piezas(ch0) if ch0.isupper() else None
        sc = nombre(code) if pz else None
        if not sc or sc in u:
            continue
        ch, acento, clase = pz
        acento = CO.variante(ch, acento, clase, hay)
        base = nombre(ord(ch))
        if ord(ch) not in de or not hay(base) or not hay(acento):
            continue
        dx = round(CO.desplazar(ch, clase, tinta(base), tinta(acento), borde(g[base]) if clase == "lateral" else 0))
        dy = alto - (C.CAP_HEIGHT if acento.endswith(".case") else C.X_HEIGHT) if clase in ("arriba", "lateral") else 0
        if clase == "lateral":
            dy = alto - H.bounds(g[acento])[3]
        gl = u.newGlyph(sc)
        gl.width = u[base].width
        if clase == "lateral":
            gl.width = max(gl.width, round(tinta(acento)[2] + dx + 24))
        gl.components += [Component(base), Component(acento, (1, 0, 0, 1, dx, dy))]
        out.append((sc, ch, base, clase))
    return out


def funciones(u):
    """smcp (minúsculas → versalitas) y c2sc (mayúsculas, cifras y signos → versalitas)."""
    may, mins = {}, {}
    for gl in u:
        for code in gl.unicodes:
            ch = chr(code)
            if ch.isupper() and nombre(code) in u:
                may[gl.name] = nombre(code)
            elif ch.islower() and _agl(code) + ".sc" in u:
                mins[gl.name] = _agl(code) + ".sc"
    for n, sc in (("dotlessi", "i.sc"), ("dotlessj", "j.sc"), ("i.loclTRK", "idotaccent.sc")):
        if n in u and sc in u:
            mins[n] = sc
    may.update({n: n + ".sc" for n in CIFRAS + SIGNOS if n in u and n + ".sc" in u})
    bloque = lambda tag, m: f"feature {tag} {{\n" + "\n".join(f"  sub {a} by {b};" for a, b in sorted(m.items())) + f"\n}} {tag};"  # noqa: E731
    return [bloque("smcp", mins), bloque("c2sc", may)] if mins else []


def kern(fea, u):
    """Kerning de las versalitas: el de sus mayúsculas, a su escala, también tras una mayúscula."""
    a_sc = {gl.name: nombre(c) for gl in u for c in gl.unicodes if chr(c).isupper() and nombre(c) in u}
    clases = {"@" + m[1]: m[2].split() for m in re.finditer(r"@(\w+) = \[([^\]]*)\];", fea)}
    lista = lambda t: clases.get(t, [n for n in t.strip("[]").split() if n in u])  # noqa: E731
    versalita = lambda t: [a_sc[n] for n in lista(t) if n in a_sc]  # noqa: E731
    otros = lambda t: [n for n in lista(t) if n not in a_sc and not (u[n].unicodes and chr(u[n].unicodes[0]).isalpha())]  # noqa: E731
    altas = lambda t: [n for n in lista(t) if n in a_sc]  # noqa: E731
    k, lineas = C.VERSALITAS["alto"] / C.CAP_HEIGHT * 1.05, []
    vistos = set()
    for m in re.finditer(r"pos (\S+) (\S+) (-?\d+);", fea):
        for izq, der in ((versalita(m[1]), versalita(m[2])), (altas(m[1]), versalita(m[2])),
                         (versalita(m[1]), otros(m[2])), (otros(m[1]), versalita(m[2]))):
            for a in izq:
                ds = [d for d in der if (a, d) not in vistos]
                vistos.update((a, d) for d in ds)
                if ds:
                    lineas.append(f"  enum pos {a} [{' '.join(ds)}] {round(int(m[3]) * k)};")
    return "feature kern {\n" + "\n".join(lineas) + "\n} kern;" if lineas else ""
