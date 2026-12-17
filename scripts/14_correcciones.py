"""Hojas de corrección: correcciones a mano sin tocar las semillas (ver docs/correcciones.md).

Generar (solo fontTools):
    python pipeline/scripts/14_correcciones.py generar a t f r [--ronda NOMBRE] [--notas notas.json]
                                                               [--sugerencia CARPETA]
        → correcciones/<ronda>/C01-correcciones.svg (+ manifiesto.json) con los glifos pedidos,
          copiados de las hojas semilla (o de las hojas de familia), con sus guías, las
          referencias de control en gris y, si se da --notas, una capa de notas y marcas.
          Con --sugerencia, la silueta corregida de cada glifo va encima en rojo (solo
          contorno): CARPETA tiene hojas con el mismo nombre y formato que las de origen
          (por ejemplo, una copia de hojas/semilla/ con las correcciones propuestas).

Propagar (solo fontTools):
    python pipeline/scripts/14_correcciones.py propagar [RONDA] [--forzar] [--simular]
        → copia a su hoja de origen (hojas/semilla/… u hojas/…) cada glifo que cambió en la
          hoja de corrección. Se detiene en un glifo si su hoja de origen cambió después de
          generar la corrección (conflicto), salvo con --forzar. Con --simular solo informa.
          Deja correcciones/<ronda>/propagacion.md y marca la ronda como aplicada.

Las semillas siguen siendo la única fuente: la hoja de corrección es una copia de trabajo.
La capa de notas (texto y líneas sin relleno) se ignora al propagar, como las guías.
"""
import datetime
import importlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

from fontTools.misc.transform import Identity, Transform

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402
from svg_utils import parse_transform  # noqa: E402

H = importlib.import_module("11_hojas")

CORRECCIONES = C.ROOT / "correcciones"
SEMILLA = C.ROOT / "hojas" / "semilla"
HOJA = "C01-correcciones"
NOTA = "#E2231A"
SUGERENCIA = "#FF5A5A"     # claro a propósito: un trazo oscuro sin relleno hace que 11_hojas avise


# --- Dónde vive cada glifo ---------------------------------------------------------------

def _manifiesto(carpeta):
    m = Path(carpeta) / "manifiesto.json"
    return json.loads(m.read_text(encoding="utf-8")) if m.exists() else None


def origenes():
    """{glifo: (ruta de la hoja, familia, anchos)} para las hojas semilla y las de familia."""
    out = {}
    for carpeta, familias in ((H.HOJAS, H.FAMILIAS), (SEMILLA, H.FAMILIAS_SEMILLA)):
        man = _manifiesto(carpeta)
        if not man:
            continue
        H.FAMILIAS.update(H.FAMILIAS_SEMILLA if man.get("semilla") else {})
        H._cargar_extras(man)
        anchos = man.get("anchos", {})
        for fam, huellas in man.get("familias", {}).items():
            ruta = carpeta / f"{fam}.svg"
            if ruta.exists():
                for g in huellas:
                    out[g] = (ruta, fam, anchos)       # las semillas, al ir después, mandan
    return out


def anchos_de(ruta, anchos):
    """Anchos de celda de una hoja: los del manifiesto o, si no, los de la fuente compilada."""
    if anchos:
        return dict(anchos)
    from fontTools.ttLib import TTFont
    otf = C.ROOT / "fonts" / f"{C.FAMILY}-{C.STYLE}.otf"
    src = otf if otf.exists() else C.ESTABLE_OTF
    t = TTFont(str(src))
    return {n: t["hmtx"][n][0] for n in t.getGlyphOrder()}


def leer(ruta, fam, adv):
    H.FAMILIAS.setdefault(fam, H.FAMILIAS_SEMILLA.get(fam))
    glifos, _ = H.leer_hoja(ruta, adv)
    return glifos


# --- Generar -------------------------------------------------------------------------------

def _ronda_nueva(nombre):
    base = nombre or datetime.date.today().isoformat()
    ronda, i = base, 2
    while (CORRECCIONES / ronda).exists():
        ronda, i = f"{base}-{i}", i + 1
    return ronda


def _refs(glifos):
    refs = []
    if any(not (len(g) == 1 and g.isupper()) for g in glifos):
        refs += ["n", "o"]
    if any(len(g) == 1 and g.isupper() for g in glifos):
        refs += ["H", "O"]
    return [r for r in refs if r not in glifos]


def _partir(texto, ancho, tam):
    """Parte un texto en renglones que quepan en `ancho` (aprox. 0,55 × tamaño por carácter)."""
    maximo = max(8, int(ancho / (tam * 0.55)))
    renglones, actual = [], ""
    for palabra in texto.split():
        if actual and len(actual) + 1 + len(palabra) > maximo:
            renglones.append(actual)
            actual = palabra
        else:
            actual = f"{actual} {palabra}".strip()
    return renglones + ([actual] if actual else [])


def _capa_notas(ruta, cells, notas):
    """Añade a la hoja una capa con las notas y marcas (sin relleno: no se importa)."""
    out = [f'<g id="notas-correccion" fill="none" stroke="{NOTA}" font-family="sans-serif">']
    for g, ref, x0, by_, w in cells:
        n = notas.get(g)
        if ref or not n:
            continue
        for y, texto in n.get("lineas", []):
            out.append(f'<line x1="{x0 - 30}" y1="{by_ - y}" x2="{x0 + w + 30}" y2="{by_ - y}" '
                       f'stroke-width="3" stroke-dasharray="16 8"/>')
            if texto:
                out.append(f'<text x="{x0}" y="{by_ - y - 10}" font-size="24" fill="{NOTA}" '
                           f'stroke="none">{escape(texto)}</text>')
        for x1, y1, x2, y2, texto in n.get("marcas", []):
            out.append(f'<line x1="{x0 + x1}" y1="{by_ - y1}" x2="{x0 + x2}" y2="{by_ - y2}" stroke-width="6"/>')
            if texto:
                out.append(f'<text x="{x0 + max(x1, x2) + 14}" y="{by_ - (y1 + y2) / 2 + 10}" font-size="30" '
                           f'fill="{NOTA}" stroke="none">{escape(texto)}</text>')
        renglones = [r for texto in n.get("notas", []) for r in _partir(texto, w + H.GAP - 40, 30)]
        for i, texto in enumerate(renglones):
            out.append(f'<text x="{x0}" y="{by_ - H.BOTTOM + 150 + i * 38}" font-size="30" fill="{NOTA}" '
                       f'stroke="none">{escape(texto)}</text>')
    out.append("</g>")
    svg = ruta.read_text(encoding="utf-8")
    ruta.write_text(svg.replace("</svg>", "\n".join(out) + "</svg>", 1), encoding="utf-8")


def _capa_sugerencia(ruta, cells, sugerencias):
    """Silueta propuesta de cada glifo, solo contorno en rojo (sin relleno: no se importa)."""
    out = [f'<g id="sugerencia-correccion" fill="none" stroke="{SUGERENCIA}" stroke-width="3">']
    for g, ref, x0, by_, w in cells:
        cs = sugerencias.get(g)
        if ref or not cs:
            continue
        out.append(f'<path id="sugerencia-{g}" d="{H.to_d(cs, lambda x, y: (x0 + x, by_ - y))}"/>')
    out.append("</g>")
    svg = ruta.read_text(encoding="utf-8")
    ruta.write_text(svg.replace("</svg>", "\n".join(out) + "</svg>", 1), encoding="utf-8")


def generar(glifos, ronda=None, notas=None, sugerencia=None):
    org = origenes()
    faltan = [g for g in glifos if g not in org]
    if faltan:
        sys.exit("no encuentro en hojas/semilla/ ni en hojas/: " + " ".join(faltan))
    contornos, origen, adv = {}, {}, {}
    for g in glifos:
        ruta, fam, anchos = org[g]
        a = anchos_de(ruta, anchos)
        adv.update(a)
        cs = leer(ruta, fam, a).get(g) or []
        if not cs:
            print(f"aviso: {g} está vacío en {C.rel(ruta)}")
        contornos[g] = cs
        origen[g] = {"hoja": Path(C.rel(ruta)).as_posix(), "familia": fam, "huella": H.signature(cs)}
    # referencias de control, tomadas también de su hoja
    refs = _refs(glifos)
    for r in refs:
        if r in org:
            ruta, fam, anchos = org[r]
            a = anchos_de(ruta, anchos)
            adv.setdefault(r, a.get(r, H.ancho_tipico(r)))
            contornos[r] = leer(ruta, fam, a).get(r) or []
    ronda = _ronda_nueva(ronda)
    destino = CORRECCIONES / ronda
    destino.mkdir(parents=True)
    spec = {"glifos": list(glifos), "ref": [r for r in refs if contornos.get(r)]}
    H.FAMILIAS[HOJA] = spec
    hoja = destino / f"{HOJA}.svg"
    huellas = H.escribir_hoja(HOJA, contornos, adv, {}, H.guias_de(contornos), hoja,
                              titulo=f"correcciones · {ronda}")
    # los contornos que vienen de Affinity pueden tener cualquier sentido: par-impar, como en Affinity
    hoja.write_text(hoja.read_text(encoding="utf-8").replace('<g id="glifos" fill="#000000">',
                    '<g id="glifos" fill="#000000" fill-rule="evenodd">', 1)
                    .replace(f'<g id="referencia" fill="{H.GRIS}">',
                             f'<g id="referencia" fill="{H.GRIS}" fill-rule="evenodd">', 1), encoding="utf-8")
    notas = notas or {}
    cells, _, _ = H.layout(HOJA, adv)
    sugerencias = {}
    if sugerencia:
        for g in glifos:
            ruta, fam, anchos = org[g]
            alt = Path(sugerencia) / ruta.name
            if not alt.exists():
                print(f"aviso: sin sugerencia para {g} (no existe {alt})")
                continue
            cs = leer(alt, fam, anchos_de(ruta, anchos)).get(g) or []
            if cs and not H.same(cs, origen[g]["huella"]):
                sugerencias[g] = cs
        _capa_sugerencia(hoja, cells, sugerencias)
    if notas:
        _capa_notas(hoja, cells, notas)
    manifest = {"correccion": True, "ronda": ronda, "creada": datetime.datetime.now().isoformat(timespec="seconds"),
                "familias_extra": {HOJA: spec}, "familias": {HOJA: huellas},
                "anchos": {g: adv[g] for g in spec["glifos"] + spec["ref"] if g in adv},
                "origen": origen, "notas": notas, "sugerencia": sorted(sugerencias), "aplicada": None}
    (destino / "manifiesto.json").write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{C.rel(hoja)}: {len(glifos)} glifos ({' '.join(glifos)})"
          + (f", referencia {' '.join(spec['ref'])}" if spec["ref"] else "")
          + (f", sugerencia en rojo: {' '.join(sorted(sugerencias))}" if sugerencias else ""))
    print("Ábrela en Affinity (File › Open), corrige y exporta encima (File › Export › SVG).")


# --- Propagar ------------------------------------------------------------------------------

_TAG = re.compile(r"<(path|rect|circle|ellipse|polygon|polyline)\b[^>]*?(?:/>|>\s*</\1>)", re.S)
_FORMAS = ("path", "rect", "circle", "ellipse", "polygon", "polyline")


def _elementos(svg_text):
    """Elementos con relleno oscuro, en orden de documento: (texto crudo, transformación
    acumulada, ids, d en coordenadas de la hoja exportada)."""
    root = ET.fromstring(svg_text)
    crudos = iter(_TAG.finditer(svg_text))
    out = []

    def walk(el, tf, st, ids):
        tag = el.tag.rsplit("}", 1)[-1]
        if tag in ("defs", "clipPath", "mask", "title", "desc", "text", "metadata"):
            # los elementos de forma dentro de estos bloques también consumen su texto crudo
            for sub in el.iter():
                if sub is not el and sub.tag.rsplit("}", 1)[-1] in _FORMAS:
                    next(crudos)
            return
        t2 = tf.transform(parse_transform(el.get("transform")))
        st2 = H._style(el, st)
        ids2 = ids + ([el.get("id")] if el.get("id") else [])
        if tag in _FORMAS:
            crudo = next(crudos)
            d = H._shape_d(el, tag)
            relleno = st2.get("fill", "#000")
            if d and st2.get("display") != "none" and relleno not in ("none", "transparent") \
                    and H._oscuro(relleno):
                out.append((crudo, t2, ids2, d, el))
        for child in el:
            walk(child, t2, st2, ids2)

    walk(root, Identity, {"fill": "#000"}, [])
    return out


def _centro(d, t):
    from fontTools.pens.boundsPen import BoundsPen
    from fontTools.pens.transformPen import TransformPen
    from fontTools.svgLib.path.parser import parse_path
    p = BoundsPen(None)
    parse_path(d, TransformPen(p, t))
    b = p.bounds
    return ((b[0] + b[2]) / 2, (b[1] + b[3]) / 2) if b else None


def reemplazar(ruta, fam, adv, g, contornos):
    """Sustituye en la hoja `ruta` los contornos del glifo `g` por `contornos` (unidades de
    fuente), respetando la escala y las transformaciones con que Affinity exportó la hoja."""
    H.FAMILIAS.setdefault(fam, H.FAMILIAS_SEMILLA.get(fam))
    cells, W, Hh = H.layout(fam, adv)
    celda = next(c for c in cells if c[0] == g and not c[1])
    _, _, x0, by_, w = celda
    texto = Path(ruta).read_text(encoding="utf-8")
    tf, s, marcas = H.calibrar(H.leer_svg(ruta), W, Hh)
    # inversa de la calibración: hoja original → hoja exportada
    ox, oy = tf(0, 0)
    ex = lambda X, Y: ((X - ox) / s, (Y - oy) / s)  # noqa: E731
    propios = []
    for crudo, t, ids, d, el in _elementos(texto):
        if any(i and (i.startswith("ref-") or i in ("referencia", "registro")) for i in ids):
            continue
        c = _centro(d, t)
        if not c:
            continue
        cx, cy = tf(*c)
        if x0 - H.GAP / 2 <= cx <= x0 + w + H.GAP / 2 and by_ - H.TOP <= cy <= by_ - H.BOTTOM:
            propios.append((crudo, t, el))
    if not propios:
        raise RuntimeError(f"no encontré el glifo {g} en {C.rel(ruta)}")
    crudo, t, el = propios[0]
    inv = t.inverse()
    local = lambda x, y: inv.transformPoint(ex(x0 + x, by_ - y))  # noqa: E731
    d = H.to_d(contornos, local)
    attrs = "".join(f' {k}="{escape(v)}"' for k, v in el.attrib.items()
                    if k in ("id", "transform", "style", "fill", "fill-rule"))
    nuevo = f'<path d="{d}"{attrs}/>'
    partes, fin = [], 0
    for c, *_ in propios:
        partes.append(texto[fin:c.start()])
        if c is crudo:
            partes.append(nuevo)
        fin = c.end()
    partes.append(texto[fin:])
    Path(ruta).write_text("".join(partes), encoding="utf-8")


def _ronda(nombre):
    if nombre:
        return CORRECCIONES / nombre
    abiertas = [p.parent for p in sorted(CORRECCIONES.glob("*/manifiesto.json"))
                if not json.loads(p.read_text(encoding="utf-8")).get("aplicada")]
    if not abiertas:
        sys.exit("no hay rondas de corrección abiertas en correcciones/")
    if len(abiertas) > 1:
        sys.exit("hay varias rondas abiertas; indica cuál: " + " ".join(p.name for p in abiertas))
    return abiertas[0]


def propagar(nombre=None, forzar=False, simular=False):
    carpeta = _ronda(nombre)
    man = _manifiesto(carpeta)
    H.FAMILIAS.update(man["familias_extra"])
    hoja = carpeta / f"{HOJA}.svg"
    nuevos, escala = H.leer_hoja(hoja, man["anchos"])
    org = origenes()
    filas, aplicados = [], []
    for g in man["familias"][HOJA]:
        cs = nuevos.get(g) or []
        if not cs:
            filas.append((g, "celda vacía: no se toca"))
            continue
        if H.same(cs, man["familias"][HOJA][g]):
            filas.append((g, "sin cambios"))
            continue
        ruta, fam, anchos = org[g]
        adv = anchos_de(ruta, anchos)
        actual = leer(ruta, fam, adv).get(g) or []
        if not H.same(actual, man["origen"][g]["huella"]) and not forzar:
            filas.append((g, f"CONFLICTO: {C.rel(ruta)} cambió después de generar la corrección; "
                             "no se toca (revisa y usa --forzar)"))
            continue
        if simular:
            filas.append((g, f"se copiaría a {C.rel(ruta)}"))
            continue
        reemplazar(ruta, fam, adv, g, cs)
        verif = leer(ruta, fam, adv).get(g) or []
        ok = H.same(verif, H.signature(cs), tol=3)
        filas.append((g, f"copiado a {C.rel(ruta)}" + ("" if ok else " — AVISO: la relectura no coincide")))
        aplicados.append(g)
    for g, estado in filas:
        print(f"  {g}: {estado}")
    for aviso in dict.fromkeys(H.AVISOS):
        print("AVISO:", aviso)
    if simular:
        return
    conflictos = [g for g, e in filas if e.startswith("CONFLICTO")]
    informe = [f"# Propagación · {man['ronda']}", "",
               f"{datetime.datetime.now().isoformat(timespec='seconds')} · escala de Affinity ×{escala:.3f}", "",
               "| Glifo | Resultado |", "| --- | --- |"] + [f"| {g} | {e} |" for g, e in filas]
    (carpeta / "propagacion.md").write_text("\n".join(informe) + "\n", encoding="utf-8")
    if aplicados and not conflictos:
        man["aplicada"] = {"fecha": datetime.date.today().isoformat(), "glifos": aplicados}
        (carpeta / "manifiesto.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(aplicados)} glifos propagados · informe en {C.rel(carpeta / 'propagacion.md')}"
          + (f" · {len(conflictos)} en conflicto (la ronda sigue abierta)" if conflictos else "")
          + (" · nada cambió en la hoja de corrección: la ronda sigue abierta" if not aplicados and not conflictos else ""))


def main():
    if len(sys.argv) < 2 or sys.argv[1] not in ("generar", "propagar"):
        sys.exit(__doc__)
    args = sys.argv[2:]

    def opcion(nombre):
        if nombre in args:
            i = args.index(nombre)
            valor = args[i + 1]
            del args[i:i + 2]
            return valor
        return None

    if sys.argv[1] == "generar":
        ronda = opcion("--ronda")
        notas = opcion("--notas")
        sugerencia = opcion("--sugerencia")
        glifos = [a for a in args if not a.startswith("--")]
        if not glifos:
            sys.exit("indica los glifos: … generar a t f r")
        generar(glifos, ronda, json.loads(Path(notas).read_text(encoding="utf-8")) if notas else None,
                sugerencia)
    else:
        nombres = [a for a in args if not a.startswith("--")]
        propagar(nombres[0] if nombres else None, forzar="--forzar" in args, simular="--simular" in args)


if __name__ == "__main__":
    main()
