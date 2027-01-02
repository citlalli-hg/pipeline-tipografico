"""Glifos clave: 16 letras por estilo que se revisan a mano y arrastran a las demás (ver docs/claves.md).

Uso:  python pipeline/scripts/claves.py hojas [Estilo ...]     pone al día hojas/claves/<Estilo>/ (`mise run claves`)
      python pipeline/scripts/claves.py soltar Black v H     esos glifos vuelven a la propuesta
      python pipeline/scripts/claves.py estado                 qué se corrigió y a qué letras llegó

`mise run publicar` lee estas hojas y pone al día las que no se han corregido. Lo corregido entra tal cual; de cada corrección se mide cuánto cambiaron el
trazo grueso, el fino y el ancho, y ese mismo cambio se aplica a las letras de su grupo.
"""
import importlib
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

DIR = C.ROOT / "hojas" / "claves"
LAMINA = C.ROOT / "proofs" / "claves.html"
HOJAS = {
    "K1-minusculas": {"glifos": ["n", "o", "a", "e", "g", "s", "t", "v"], "ref": []},
    "K2-mayusculas": {"glifos": ["H", "O", "E", "S", "R", "M", "two", "six"], "ref": []},
}
# de qué letra clave sale cada una: comparten asta, panza o diagonal
GRUPOS = {
    "n": "h m u r i l j dotlessi dotlessj hbar mu",
    "o": "b c d p q thorn eth oslash dcroat ordmasculine",
    "a": "ae ordfeminine",
    "e": "oe",
    "s": "",
    "g": "",
    "t": "f lslash",
    "v": "w x y k z",
    "H": "I L U J N Eth Thorn D Dcroat Hbar Lslash",
    "O": "C G Q Oslash",
    "E": "F T Z AE OE",
    "R": "P B K",
    "S": "dollar",
    "M": "A V W X Y",
    "two": "one three four five seven question",
    "six": "zero eight nine ampersand",
}
# con dos letras juntas o una panza sobre dos astas, los trazos se miden entre sí: solo siguen a su clave
COMPUESTAS = {"AE", "OE", "ae", "oe", "thorn", "Thorn", "ampersand", "ordfeminine", "ordmasculine"}


def _m(n):
    return importlib.import_module(n)


def medir(cs, asta):
    """(trazo grueso, trazo fino) de un glifo, perpendiculares al borde; cada borde pesa lo que mide."""
    F = _m("15_familia")
    return _resumen([(g, p) for _, _, g, p in _bordes(F, cs, asta)], asta)


def _bordes(F, cs, asta):
    base = [F._nodos(c) for c in cs]
    ar = F._aristas(base)
    for ci, (pts, segs) in enumerate(base):
        n = len(pts)
        for i, s in enumerate(segs):
            largo = math.dist(pts[i], pts[(i + 1) % n])
            if largo < .3 * asta:
                continue
            for t in (.2, .35, .5, .65, .8):
                g = F._grosor(*F._en(pts[i], s, pts[(i + 1) % n], t), ar)[0]
                if g < 1.45 * asta:
                    yield ci, (i, t), g, largo


def _mediana(xs):
    xs, mitad, ac = sorted(xs), sum(p for _, p in xs) / 2, 0
    for v, p in xs:
        ac += p
        if ac >= mitad:
            return v
    return 0


def _resumen(gs, asta):
    # grueso: el tercio más ancho de los bordes; fino: el tercio más delgado
    gs = sorted(gs)
    total, ac, bajos, altos = sum(p for _, p in gs), 0, [], []
    for g, p in gs:
        ac += p
        if ac <= total * .3 or g < .45 * asta:
            bajos.append((g, p))
        if ac >= total * .62:
            altos.append((g, p))
    return _mediana(altos) or asta, _mediana([x for x in bajos if x[0] < .75 * asta]) or None


def mapa(antes, ahora):
    """Función grosor → grosor que lleva el grueso y el fino de `antes` a los de `ahora`."""
    (g0, f0), (g1, f1) = antes, ahora
    kg = g1 / g0
    kf = f1 / f0 if f0 and f1 else kg

    def f(t):
        if not f0 or t >= g0:
            return t * kg
        if t <= f0:
            return t * kf
        z = (t - f0) / (g0 - f0)
        return t * (kf + z * (kg - kf))
    return f, kg, kf


def grupo(n):
    """Las letras que siguen a la clave n."""
    return {**GRUPOS, **C.CLAVES}.get(n, "").split()


def equilibrar(nuevo, dibujo, s0, s1):
    """En los pesos que van más allá de lo dibujado, cada letra crece a su manera: la t engorda de más, la w de
    menos y los finos se quedan. Las lleva hacia el grueso y el fino que tocan en ese peso, sin pasar de un 12 % en
    el grueso ni de un 35 % en el fino. Es el punto de partida de las hojas clave."""
    F = _m("15_familia")
    for n in [x for k in GRUPOS for x in (k, *grupo(k))]:
        if not nuevo.get(n) or not dibujo.get(n) or n in COMPUESTAS:
            continue
        a, b = medir(dibujo[n], s0), medir(nuevo[n], s1)
        kg = min(1.12, max(.88, F.grosor_nuevo(a[0], s0, s1) / b[0]))
        kf = min(1.35, max(.85, F.grosor_nuevo(a[1], s0, s1) / b[1])) if a[1] and b[1] else kg
        if abs(kg - 1) < .03 and abs(kf - 1) < .08:
            continue
        cs = F._normal(nuevo[n])
        nuevo[n] = _igual_forma(cs, F.propuesta(cs, s1, s1 * kg, 1, mapa(b, (b[0] * kg, (b[1] or 0) * kf))[0]))


def _igual_forma(antes, ahora):
    """El dibujo nuevo, si conserva las piezas y las contraformas; si no, el que había."""
    import pulir
    return ahora if pulir.forma(ahora)[:2] == pulir.forma(antes)[:2] else antes


# --- Leer lo corregido ------------------------------------------------------------------------

def _manifiesto(estilo):
    m = DIR / estilo.replace(" ", "") / "manifiesto.json"
    return json.loads(m.read_text(encoding="utf-8")) if m.exists() else None


def corregidas(estilo):
    """{glifo: contornos tal como están en la hoja} de lo que se corrigió a mano en ese estilo."""
    P, H = _m("16_publicar"), _m("11_hojas")
    man = _manifiesto(estilo)
    if not man:
        return {}
    H.FAMILIAS.update(HOJAS)
    out = {}
    for hoja, huellas in man["familias"].items():
        ruta = DIR / estilo.replace(" ", "") / f"{hoja}.svg"
        if ruta.exists():
            for n, cs in H.leer_hoja(ruta, man["anchos"])[0].items():
                if cs and (huellas.get(n) == P.PROPIA or huellas.get(n) and not H.same(cs, huellas[n])):
                    out[n] = cs
    return out


MARGEN = (.06, .15)                         # lo que el grueso y el fino pueden alejarse de lo que toca


def toca(n, dibujo, s0, s1, it):
    """(grueso, fino) que le tocan a un glifo en ese peso, según el dibujo."""
    F = _m("15_familia")
    k = C.ITALICA.get("ancho", .95) if it else 1           # las itálicas, con el angostado de la recta
    z = (C.ITALICA.get("ancho_mayusculas", .97) if n.isupper() else 1 if len(n) > 1 else k) if it else 1
    return [F.grosor_nuevo(x, s0, s1 / k) * z if x else None for x in medir(dibujo[n], s0)]


def a_la_regla(n, cs, propuesta, debe, asta):
    """(contornos, [lo que volvió a su medida]). La forma corregida se conserva; el trazo que sale del margen, y queda
    peor que en la propuesta, vuelve al grosor de la propuesta."""
    F = _m("15_familia")
    va, era, meta, notas = medir(cs, asta), medir(propuesta, asta), [], []
    for m, p, t, margen, que in zip(va, era, debe, MARGEN, ("grueso", "fino")):
        fuera = m and p and t and abs(m / t - 1) > margen and abs(m - t) > abs(p - t) + 2
        meta.append(p if fuera else m)
        if fuera:
            notas.append(f"{que} {m:.0f} → {p:.0f}")
    if not notas:
        return cs, notas
    cs = F._normal(cs)
    for _ in range(4):                                     # una pasada se queda corta donde dos bordes comparten el cambio
        f, kg, _ = mapa(va, tuple(meta))
        nuevo = F.propuesta(cs, asta, asta * kg, 1, f)
        medida = medir(nuevo, asta)
        falta = lambda v: sum(abs(x - y) for x, y in zip(v, meta) if x and y)  # noqa: E731
        if falta(medida) >= falta(va):
            break
        cs, va = nuevo, medida
        if falta(va) < 1:
            break
    return cs, notas


def aplicar(P, estilo, g, adv, uni, propias=(), dibujo=None):
    """(contornos, avances, {clave: qué arrastró}). Pone lo corregido y lleva el cambio a su grupo. `propias`:
    glifos con hoja completa, que no se tocan."""
    import pulir
    F, H, IT = P.F, P.H, P.IT
    hechas = corregidas(estilo)
    if not hechas:
        return g, adv, {}
    antes, g, adv, notas = g, dict(g), dict(adv), {}
    asta = F.medida_n(antes["n"])[0]
    lados = lambda n: (H.bounds(antes[n])[0], adv0[n] - H.bounds(antes[n])[2])  # noqa: E731
    adv0, tocados = dict(adv), []

    def poner(n, cs):
        li, ld = lados(n)
        b = H.bounds(cs)
        g[n], adv[n] = P._mover(cs, li - b[0]), li + b[2] - b[0] + ld
        if n in P.H_CIFRAS and C.AVANCE_CIFRAS:            # las cifras conservan su avance, centradas
            g[n], adv[n] = P._mover(g[n], (adv0[n] - (b[2] - b[0])) / 2 - li), adv0[n]
        tocados.append(n)

    def regla(n, cs):
        """La regla va sobre la corrección a mano (REGLA_CLAVES): devuelve el glifo dentro del margen."""
        if not C.REGLA_CLAVES or not dibujo or not dibujo.get(n) or n in COMPUESTAS:
            return cs
        cs, que = a_la_regla(n, cs, F._normal(antes[n]), toca(n, dibujo, F.medida_n(dibujo["n"])[0], asta, "Italic" in estilo), asta)
        if que:
            vueltas[n] = ", ".join(que)
        return cs

    vueltas = {}
    for n, cs in hechas.items():
        if n in antes and n not in propias:
            poner(n, regla(n, F._normal(IT.enderezar(cs) if "Italic" in estilo and not IT.recto(n, uni) else cs)))
    for n in hechas:
        if n not in antes or n in propias:
            continue
        a, b = medir(antes[n], asta), medir(g[n], asta)
        f, kg, kf = mapa(a, b)
        x, y = H.bounds(antes[n]), H.bounds(g[n])
        ancho = min(1.15, max(.87, (y[2] - y[0] - (b[0] - a[0])) / (x[2] - x[0])))
        partes = [f"grueso {kg - 1:+.0%}", f"fino {kf - 1:+.0%}", f"ancho {ancho - 1:+.0%}"]
        if max(abs(kg - 1), abs(kf - 1) / 2, abs(ancho - 1)) < .01:
            notas[n] = "corrigió la forma; su grupo no cambia"
            continue
        sigue = [x for x in grupo(n) if antes.get(x) and x not in hechas and x not in propias]
        if C.VERSALITAS and n.isupper():                   # las versalitas salen de las mayúsculas
            sigue += [x.lower() + ".sc" for x in (n, *grupo(n)) if antes.get(x.lower() + ".sc")]
        for x in sigue:
            base = F._normal(antes[x])
            poner(x, regla(x, _igual_forma(base, F.propuesta(base, asta, asta * kg, ancho, f))))
        notas[n] = ", ".join(partes) + (" → " + " ".join(sigue) if sigue else "")
    for n, (a, b) in pulir.JUNTAS.items():                 # fi fl ij: con las letras ya corregidas
        if n not in propias and antes.get(n) and (a in tocados or b in tocados) and g.get(a) and g.get(b):
            g[n], adv[n] = pulir.juntar(P, n, g, adv, antes, adv0)
    for n, t in vueltas.items():
        notas[n] = "; ".join(x for x in (notas.get(n), f"a la regla: {t}") if x)
    return g, adv, notas


# --- Hojas -----------------------------------------------------------------------------------

def _avisos(g, dibujo, s0, s1, it):
    """Nota en rojo por glifo: lo que mide y lo que toca en ese peso."""
    out = {}
    for h in HOJAS.values():
        for n in h["glifos"]:
            if not g.get(n) or not dibujo.get(n):
                continue
            b = medir(g[n], s1)
            m = toca(n, dibujo, s0, s1, it)
            t = f"grueso {b[0]:.0f}" + (f" (toca {m[0]:.0f})" if abs(b[0] / m[0] - 1) > MARGEN[0] else "")
            if b[1] and m[1]:
                t += f" · fino {b[1]:.0f}" + (f" (toca {m[1]:.0f})" if abs(b[1] / m[1] - 1) > MARGEN[1] else "")
            siguen = [_letra(x) for x in grupo(n) if x != "dotlessj"][:10]
            out[n] = {"notas": [t] + ([f"arrastra {' '.join(siguen)}"] if siguen else [])}
    return out


def _letra(n):
    from fontTools.agl import toUnicode
    return toUnicode(n) or n


def hojas(estilos, uni, dibujo, soltar=()):
    """Escribe hojas/claves/<Estilo>/ para cada estilo sin hojas completas. Conserva lo corregido.
    estilos: {estilo: (contornos, avances)} antes de aplicar las correcciones. soltar: glifos que vuelven a la
    propuesta."""
    P, H, K, IT = _m("16_publicar"), _m("11_hojas"), _m("14_correcciones"), _m("italica")
    H.FAMILIAS.update(HOJAS)
    rev = {n: u for n, u in uni.items()}
    for estilo, (gr, av) in estilos.items():
        if estilo == C.ESTILO_DIBUJO or (C.ROOT / "hojas" / "familia" / estilo.replace(" ", "")).is_dir():
            continue                                       # ya tiene hojas completas
        it = "Italic" in estilo
        dir_ = DIR / estilo.replace(" ", "")
        propias = {n: cs for n, cs in corregidas(estilo).items() if n not in soltar}
        vieja = _manifiesto(estilo)
        cs_ = {n: IT.inclinar(cs) if it and not IT.recto(n, uni) else cs for n, cs in gr.items() if cs}
        g = {n: cs_[n] for h in HOJAS.values() for n in h["glifos"] if n in cs_}
        g = {n: P._mover(cs, max(0, 10 - H.bounds(cs)[0])) for n, cs in g.items()}
        anchos = {n: round(max(av[n], H.bounds(cs)[2] + 60)) for n, cs in g.items()}
        if vieja:                                          # lo corregido no cambia de celda ni de dibujo
            anchos.update({n: vieja["anchos"][n] for n in propias if n in vieja["anchos"]})
        g.update(propias)
        dir_.mkdir(parents=True, exist_ok=True)
        s0, s1 = (_m("15_familia").medida_n(x["n"])[0] for x in (dibujo, gr))
        notas = _avisos(gr, dibujo, s0, s1, it)
        man = {"claves": True, "maestro": estilo, "familias": {}, "anchos": anchos, "familias_extra": HOJAS}
        for hoja in HOJAS:
            ruta = dir_ / f"{hoja}.svg"
            hu = H.escribir_hoja(hoja, g, anchos, rev, H.guias_de(gr), ruta, titulo=f"{estilo} · {hoja}")
            K._capa_notas(ruta, H.layout(hoja, anchos)[0], {n: x for n, x in notas.items() if n not in propias})
            man["familias"][hoja] = {n: (P.PROPIA if n in propias else h) for n, h in hu.items()}
        (dir_ / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"claves {estilo}: " + (f"corregidas {' '.join(propias)}" if propias else "sin corregir"))


def lamina(estilos):
    """proofs/claves.html: cada glifo clave en todos los pesos, para comparar antes de corregir."""
    import html
    P, H = _m("16_publicar"), _m("11_hojas")
    IT = P.IT
    filas = []
    for grupo_ in (False, True):
        cols = [e for r in C.ESTILOS for e in ([IT.nombre(r)] if grupo_ else [r]) if e in estilos]      # de fino a grueso
        for h in HOJAS.values():
            for n in h["glifos"]:
                celdas = []
                for e in cols:
                    g, av = estilos[e]
                    if not g.get(n):
                        continue
                    cs = IT.inclinar(g[n]) if grupo_ else g[n]
                    x0, _, x1, _ = H.bounds(cs)
                    s = _m("15_familia").medida_n(g["n"])[0]
                    a, f = medir(g[n], s)
                    celdas.append(f'<figure><svg viewBox="{x0 - 30:.0f} -780 {x1 - x0 + 60:.0f} 1020"><path d="{H.to_d(cs, lambda x, y: (x, -y))}"/></svg>'
                                  f'<figcaption>{html.escape(e)}<br>{a:.0f} · {f or 0:.0f}</figcaption></figure>')
                filas.append(f"<section>{''.join(celdas)}</section>")
    LAMINA.parent.mkdir(exist_ok=True)
    LAMINA.write_text(f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>{C.FAMILY}: glifos clave</title>
<style>body{{margin:0;padding:24px;font:13px system-ui;color:#1b1420;background:#fff}}section{{display:flex;gap:18px;overflow-x:auto;border-bottom:1px solid #e3dde6;padding:10px 0}}
figure{{margin:0;flex:0 0 auto}}svg{{height:150px;display:block;overflow:visible}}figcaption{{color:#5d5265;margin-top:4px}}</style>
<p>Grosor del trazo grueso · del fino, en unidades.</p>{''.join(filas)}</html>""", encoding="utf-8")
    print(f"{C.rel(LAMINA)}")


def main():
    P = _m("16_publicar")
    orden = sys.argv[1] if len(sys.argv) > 1 else ""
    if not C.SEPARADAS:
        sys.exit("las hojas clave piden SEPARADAS en proyecto.py (docs/claves.md)")
    if orden == "hojas":
        base, final, uni, _ = P.estilos_finales()
        hojas({e: x for e, x in base.items() if not sys.argv[2:] or e.replace(" ", "") in sys.argv[2:]}, uni, base[C.ESTILO_DIBUJO][0])
        lamina(final)
    elif orden == "soltar" and len(sys.argv) > 3:
        base, _, uni, _ = P.estilos_finales()
        if sys.argv[2] not in {e.replace(" ", "") for e in base}:
            sys.exit(f"no hay un estilo {sys.argv[2]}; escríbelo sin espacios, como BlackItalic")
        hojas({e: x for e, x in base.items() if e.replace(" ", "") == sys.argv[2]}, uni, base[C.ESTILO_DIBUJO][0], sys.argv[3:])
    elif orden == "estado":
        _, _, _, notas = P.estilos_finales()
        for e, x in notas.items():
            for n, t in x.items():
                print(f"{e} · {n}: {t}")
        if not any(notas.values()):
            print("ninguna hoja clave corregida todavía")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
