"""Página de muestra de la familia: prueba de lectura y todos los glifos, en un solo archivo HTML.

    python pipeline/scripts/18_muestra.py      → proofs/muestra.html

Sirve para cualquier proyecto. Lleva dentro todos los estilos de fonts/webfonts/ (o la fuente de
`mise run build`, si aún no hay familia), así que se abre sin conexión y se puede compartir tal cual.
La presentación y el texto salen de brief/muestra.md, si existe: el primer párrafo presenta la
fuente y los demás son el bloque de texto. Las secciones que la fuente no cubre no aparecen.
Requiere: fonttools, brotli.
"""
import base64
import html
import io
import json
import sys
import unicodedata as U
from pathlib import Path

from fontTools.ttLib import TTFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

SALIDA = C.ROOT / "proofs" / "muestra.html"
PLANTILLA = Path(__file__).with_name("muestra.html")
TEXTO = C.ROOT / "brief" / "muestra.md"
INTRO = "Tipografía en desarrollo. Cambia arriba el estilo, el cuerpo y la medida, y lee como si fuera un libro: ¿qué letra te detiene?"
PARRAFOS = [
    "El lector no debería notar las letras, sino avanzar por ellas; el espacio entre palabras separa sin interrumpir, y el blanco entre renglones guía la vista de regreso al margen izquierdo. Cuando algo falla, el ojo tropieza: una letra demasiado oscura, un hueco que se abre en medio del renglón, dos remates que casi se tocan. Son detalles mínimos, pero se repiten miles de veces.",
    "Durante siglos, los impresores resolvieron estos problemas a mano. Limaban los tipos, metían tiras de papel entre las letras y cambiaban una palabra por otra si el renglón quedaba flojo. Hoy buena parte de ese trabajo vive dentro de la fuente: en los lados de cada glifo, en el kerning y en el ancho del espacio.",
    "¿Qué se revisa, entonces, antes de publicar? Primero, que el gris sea parejo; después, que las cifras convivan con el texto: en 1984 se vendieron 3,672 ejemplares, a $125 cada uno. También que los acentos de «jamás», «razón» o «pingüino» no choquen con el renglón de arriba, y que las mayúsculas de México, Yucatán, Ávila o Zacatecas no abran huecos.",
]
CONFUNDEN = "Il1 rn m · O0 · S5 B8 · 6 8 3 · cl d · vv w · Illinois · Ilíada 1101 · morir modem"
# Artículo 1 de la Declaración Universal de los Derechos Humanos (ONU), en su versión de cada idioma
IDIOMAS = [
    ("Español", "es", "Todos los seres humanos nacen libres e iguales en dignidad y derechos."),
    ("Català", "ca", "Tots els éssers humans neixen lliures i iguals en dignitat i en drets."),
    ("Português", "pt", "Todos os seres humanos nascem livres e iguais em dignidade e em direitos."),
    ("Français", "fr", "Tous les êtres humains naissent libres et égaux en dignité et en droits."),
    ("Deutsch", "de", "Alle Menschen sind frei und gleich an Würde und Rechten geboren."),
    ("Polski", "pl", "Wszyscy ludzie rodzą się wolni i równi pod względem swej godności i swych praw."),
    ("Čeština", "cs", "Všichni lidé rodí se svobodní a sobě rovní co do důstojnosti a práv."),
    ("Türkçe", "tr", "Bütün insanlar hür, haysiyet ve haklar bakımından eşit doğarlar."),
    ("Azərbaycanca", "az", "Bütün insanlar ləyaqət və hüquqlarına görə azad və bərabər doğulurlar."),
    ("Tiếng Việt", "vi", "Tất cả mọi người sinh ra đều được tự do và bình đẳng về nhân phẩm và quyền lợi."),
    ("Hausa", "ha", "Su dai ’yan-adam, ana haifuwarsu ne duka ’yantattu, kuma kowannensu na da mutunci da hakkoki daidai da na kowa."),
    ("Eʋegbe", "ee", "Wodzi amegbetɔwo katã ablɔɖeviwoe eye wodzena bubu kple gomekpɔkpɔ sɔsɔe."),
]
FUNCIONES = [("smcp", "Versalitas"), ("c2sc", "Versalitas"), ("pnum", "Cifras proporcionales"), ("onum", "Cifras elzevirianas")]


def fuentes():
    """[(nombre, peso, itálica, TTFont, woff2)], de fina a gruesa."""
    rutas = sorted((C.FONTS / "webfonts").glob("*.woff2")) if (C.FONTS / "webfonts").exists() else []
    out = []
    for p in rutas or [C.FONT_OTF]:
        if not p.exists():
            sys.exit(f"falta {C.rel(p)}: corre antes `mise run build` o `mise run publicar`")
        f = TTFont(str(p))
        if "fvar" in f:                              # la variable repite lo que ya llevan las estáticas
            continue
        f.flavor = "woff2"
        d = io.BytesIO()
        f.save(d)
        n = f["name"]
        out.append((n.getDebugName(17) or n.getDebugName(2), f["OS/2"].usWeightClass, bool(f["head"].macStyle & 2 or f["OS/2"].fsSelection & 1), f, d.getvalue()))
    return sorted(out, key=lambda x: (x[1], x[2]))


def grupo(ch):
    c, cat = ord(ch), U.category(ch)
    d = U.normalize("NFD", ch)
    if cat in ("Lu", "Ll", "Lt"):
        lado = "Mayúsculas" if cat != "Ll" else "Minúsculas"
        if c < 0x80:
            return lado
        if 0x370 <= c < 0x400 or ch in "ªºµℓ℮Ω":
            return "Matemáticos y símbolos"
        if len(d) > 1 and ord(d[0]) < 0x250:
            return f"{lado} con acento" if len(d) == 2 and c < 0x180 else f"{lado} con acento: más idiomas"
        return f"{lado} de otros idiomas"
    if cat == "Lm" or 0x2B0 <= c < 0x300 and cat != "Sk":
        return "Letras voladas y modificadoras"
    if cat[0] == "M":
        return "Marcas combinantes"
    if cat == "Lo":
        return "Minúsculas de otros idiomas" if ch not in "ªº" else "Matemáticos y símbolos"
    if cat[0] == "N":
        return "Cifras" if cat == "Nd" else "Fracciones, superíndices y subíndices"
    if cat == "Sc":
        return "Monedas"
    if cat == "Sk":
        return "Acentos sueltos"
    if cat[0] == "P":
        return "Puntuación"
    return "Flechas y figuras" if 0x2190 <= c < 0x2200 or 0x2500 <= c else "Matemáticos y símbolos"


INTERNOS = "Piezas sin carácter propio"
ORDEN = ["Mayúsculas", "Minúsculas", "Cifras", "Puntuación", "Mayúsculas con acento", "Minúsculas con acento", "Versalitas", "Mayúsculas de otros idiomas",
         "Minúsculas de otros idiomas", "Mayúsculas con acento: más idiomas", "Minúsculas con acento: más idiomas", "Monedas", "Matemáticos y símbolos",
         "Fracciones, superíndices y subíndices", "Flechas y figuras", "Acentos sueltos", "Marcas combinantes", "Letras voladas y modificadoras", "Cifras proporcionales",
         "Cifras elzevirianas", "Ligaduras y otras variantes", INTERNOS]


def glifos(f):
    """[(grupo, [[texto, glifo, código, función, nombre Unicode]])]: los que tienen código y los que salen con una función."""
    cmap, g, vistos = f.getBestCmap(), {}, set()
    de = {}
    for c, n in cmap.items():
        ch = chr(c)
        if U.category(ch)[0] in "ZC":
            vistos.add(n)
            continue
        de.setdefault(n, ch)
        vistos.add(n)
        marca = U.category(ch)[0] == "M"
        g.setdefault(grupo(ch), []).append([("◌" if marca else "") + ch, n, f"U+{c:04X}", "", U.name(ch, "").capitalize()])
    if "GSUB" in f:
        t = f["GSUB"].table
        feats = {}
        for r in t.FeatureList.FeatureRecord:
            feats.setdefault(r.FeatureTag, set()).update(r.Feature.LookupListIndex)
        nombres = dict(FUNCIONES)
        for tag in [x for x, _ in FUNCIONES] + sorted(set(feats) - set(nombres)):
            for i in sorted(feats.get(tag, ())):
                for st in t.LookupList.Lookup[i].SubTable:
                    st = getattr(st, "ExtSubTable", st)
                    if hasattr(st, "mapping"):
                        pares = [(de.get(a), b) for a, b in st.mapping.items()]
                    elif hasattr(st, "ligatures"):
                        pares = [("".join(filter(None, [de.get(a)] + [de.get(x) for x in lg.Component])), lg.LigGlyph) for a, ls in st.ligatures.items() for lg in ls]
                    else:
                        continue
                    for txt, b in pares:
                        if txt and b not in vistos and tag not in ("ccmp", "locl"):
                            vistos.add(b)
                            g.setdefault(nombres.get(tag, "Ligaduras y otras variantes"), []).append([txt, b, "", tag, ""])
    # lo que no se puede teclear ni activar (acentos de mayúscula, variantes de idioma…): su dibujo
    from fontTools.pens.svgPathPen import SVGPathPen
    gs = f.getGlyphSet()
    for n in f.getGlyphOrder():
        if n not in vistos:
            pen = SVGPathPen(gs, ntos=lambda v: str(round(v)))
            gs[n].draw(pen)
            if pen.getCommands():
                g.setdefault(INTERNOS, []).append(["", n, "", "", "", pen.getCommands(), gs[n].width])
    alfa = lambda v: (U.normalize("NFD", v[0].lstrip("◌"))[:1].lower(), v[0]) if v[0][:1].isalpha() else ("", v[0])  # noqa: E731
    for k, v in g.items():
        if k not in (INTERNOS, "Cifras", "Matemáticos y símbolos", "Marcas combinantes"):
            v.sort(key=alfa)
    return [(k, g[k]) for k in ORDEN if k in g], len(vistos)


def main():
    fs = fuentes()
    ini = min(range(len(fs)), key=lambda i: (fs[i][2], abs(fs[i][1] - 400)))
    f = fs[ini][3]
    cmap = f.getBestCmap()
    cubre = lambda t: all(ord(c) in cmap for c in t)  # noqa: E731
    tags = {r.FeatureTag for r in f["GSUB"].table.FeatureList.FeatureRecord} if "GSUB" in f else set()
    e = html.escape
    ps = [" ".join(p.split()) for p in TEXTO.read_text(encoding="utf-8").split("\n\n") if p.strip() and not p.lstrip().startswith("#")] if TEXTO.exists() else [INTRO, *PARRAFOS]
    intro, parrafos = ps[0], ps[1:] or PARRAFOS
    css = "".join(f"@font-face{{font-family:Muestra;font-weight:{w};font-style:{'italic' if i else 'normal'};src:url(data:font/woff2;base64,{base64.b64encode(d).decode()}) format('woff2')}}" for _, w, i, _, d in fs)
    sec = ""
    if "smcp" in tags:
        sec += ('<h2>Versalitas</h2><p class="lig"><span class="sc">El dibujo de una letra</span> empieza en el blanco que la rodea. En el siglo <span class="asc">XXI</span>, la '
                '<span class="asc">UNAM</span> y el <span class="asc">INBA</span> publican con <span class="asc">ISBN</span> propio.</p>')
    if any(x[2] for x in fs):
        sec += '<h2>Itálica dentro del texto</h2><p class="lig">En <em>El espejo</em>, la cámara de Tarkovski avanza como quien recuerda; <em>Pedro Páramo</em> hace lo mismo con las voces.</p>'
    idi = [x for x in IDIOMAS if cubre(x[2])]
    if len(idi) > 1:
        sec += '<h2>Idiomas</h2><div class="idi">' + "".join(f'<div class="fila"><span>{e(n)}</span><p lang="{c}">{e(t)}</p></div>' for n, c, t in idi) + "</div>"
    simb = [x for x in ("← ↑ → ↓ ↔ ↖ ↗ ↘ ↙", "hola@ejemplo.com", "№ 7", "5′ 10″", "≠ ≈ ≤ ≥ ∞ √ ∑ ∏ ∫ ∂ π Ω", "⅓ ⅔ ⅛ ⅜ ⅝ ⅞", "x⁰⁴⁵⁶⁷⁸⁹ H₂O", "$ € £ ¥ ₡ ₱ ₿ ₲ ₹ ₽ ₩ ₺ ₫", "■ □ ● ○ ▲ ▼ ◊ ✓ ✕") if cubre(x.replace(" ", ""))]
    if simb:
        sec += f'<h2>Símbolos</h2><p class="lig">{" · ".join(simb)}</p>'
    gs, total = glifos(f)
    hmtx, upm = f["hmtx"], f["head"].unitsPerEm
    media = sum(hmtx[cmap[ord(c)]][0] for p in parrafos for c in p if ord(c) in cmap) / max(1, sum(ord(c) in cmap for p in parrafos for c in p)) / upm
    k = 1000 / upm
    datos = {"estilos": [{"n": n, "w": w, "i": int(i)} for n, w, i, _, _ in fs], "inicial": ini, "grupos": gs, "car": round(media, 4),
             "lineas": [[n, round(v * k)] for n, v in (("base", 0), ("x", C.X_HEIGHT), ("mayúsculas", C.CAP_HEIGHT), ("ascendente", C.ASCENDER), ("descendente", C.DESCENDER))]}
    corto = parrafos[min(1, len(parrafos) - 1)].split(". ")[1:2] or [parrafos[0]]
    corto = corto[0].rstrip(".") + "."
    v = {"TITULO": f"{e(C.FAMILY)} · prueba en pantalla",
         "BUSCA": e(f"Muestra de la tipografía {C.FAMILY} en {len(fs)} estilos, con {len(cmap)} caracteres. Quien la abre cambia estilo, cuerpo, medida, interlínea y fondo para ver cómo se lee, y en la pestaña Glifos busca y revisa cada letra y signo. Es un espécimen tipográfico (type specimen, type tester, glyph viewer)."),
         "FAMILIA": e(C.FAMILY), "INTRO": e(intro), "FUENTES": css,
         "ESTILOS": "".join(f'<p style="font-weight:{w};font-style:{"italic" if i else "normal"}">{e(n)}: ritmo, huella y mano</p>' for n, w, i, _, _ in fs),
         "SECCIONES": sec, "TEXTO": "".join(f"<p>{e(p)}</p>" for p in parrafos),
         "CASCADA": "".join(f'<div class="fila"><span>{c} px</span><p style="font-size:{c}px">{e(corto)}</p></div>' for c in (11, 12, 13, 14, 15, 16, 18, 20)),
         "CONFUNDEN": "".join(f'<p style="font-size:{c}px">{CONFUNDEN}</p>' for c in (12, 14, 17, 24)),
         "DATOS": json.dumps(datos, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")}
    t = PLANTILLA.read_text(encoding="utf-8")
    for a, b in v.items():
        t = t.replace(f"__{a}__", b)
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    SALIDA.write_text(t, encoding="utf-8")
    print(f"{C.rel(SALIDA)}: {len(fs)} estilos · {sum(len(x) for _, x in gs)} glifos a la vista de {len(f.getGlyphOrder())} (el espacio y los vacíos no se muestran) · {SALIDA.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
