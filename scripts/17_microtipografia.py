"""Microtipografía: última compuerta antes de lanzar. ¿La familia forma buenos bloques de texto?

    python pipeline/scripts/17_microtipografia.py medir [--estricto]
        → proofs/microtipografia/informe.md y datos.json: gris, espacios, justificación y pantalla,
          comparados con familias de texto publicadas de la misma clase (CLASE: serif o sans). --estricto termina con error si algo FALLA.
    python pipeline/scripts/17_microtipografia.py espaciado
        → proofs/microtipografia/espaciado.md: cuánto mover cada lado de las minúsculas para emparejar
          los blancos, listo para copiar en proyecto.py (AJUSTE_LADOS). No cambia nada por sí solo.
    python pipeline/scripts/17_microtipografia.py muestra
        → impresion.pdf (tamaño carta, 100 %) y pantalla.html, para leer en papel y en el navegador
    python pipeline/scripts/17_microtipografia.py todo [--estricto]
    python pipeline/scripts/17_microtipografia.py referencias CARPETA
        → vuelve a medir las familias de referencia (CARPETA con <familia>-latin-<peso>-normal.woff2)

Lee fonts/otf/ y fonts/ttf/ (corre antes `mise run publicar`). No modifica glifos.
Método, umbrales y bibliografía: docs/microtipografia.md.
"""
import base64
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

AQUI = Path(__file__).resolve().parent
TEXTOS = AQUI.parent / "textos"
# Familias publicadas con las que se compara: las de la clase del proyecto (CLASE en proyecto.py)
REFERENCIAS = AQUI / ("referencias_micro.json" if C.CLASE == "serif" else f"referencias_micro_{C.CLASE}.json")
DEST = C.PROOFS / "microtipografia"
U = C.MICRO
OK, REV, MAL = "OK", "REVISAR", "FALLA"


def texto(idioma="es"):
    propio = C.ROOT / "brief" / f"texto-{idioma}.txt"
    return (propio if propio.exists() else TEXTOS / f"micro-{idioma}.txt").read_text(encoding="utf-8")


def estilos():
    """[(nombre, peso, ruta)] de los estáticos compilados, del más fino al más grueso."""
    from fontTools.ttLib import TTFont
    out = []
    for p in sorted((C.FONTS / "ttf").glob("*.ttf")):
        t = TTFont(str(p))
        out.append((p.stem.split("-")[-1], t["OS/2"].usWeightClass, p))
    if not out and C.FONT_OTF.exists():
        out = [(C.STYLE, 400, C.FONT_OTF)]
    if not out:
        sys.exit("no hay fuentes compiladas: corre antes `mise run publicar`")
    return sorted(out, key=lambda x: x[1])


def referencia(peso):
    r = json.loads(REFERENCIAS.read_text(encoding="utf-8"))["pesos"]
    return r[min(r, key=lambda k: abs(int(k) - peso))]


# --- Medir ---------------------------------------------------------------------------------------------

def _rango(v, ref, margen=.05, lado=None):
    """¿Cae dentro de lo que hacen las familias publicadas? lado: solo cuenta pasarse por ahí."""
    a, b = min(ref), max(ref)
    h = (b - a) * margen
    bajo, alto = v < a - h, v > b + h
    return REV if (bajo and lado != "max") or (alto and lado != "min") else OK


def componer_bloques(f, idioma, medidas):
    """Medidas del bloque justificado por caracteres por renglón. Cada una es la media de cinco
    anchos vecinos: un solo ancho puede salir bien o mal por casualidad."""
    import micro as M
    tx = texto(idioma)
    lc = f.ancho(tx.replace("\n", " ")) / len(tx.replace("\n", " "))
    out = []
    for cpl in medidas:
        s = [M.calidad_bloque(f, M.bloque(f, tx, lc * (cpl + d), idioma), *U["justificado"]) for d in (-2, -1, 0, 1, 2)]
        a = [M.calidad_bloque(f, M.bloque(f, tx, lc * (cpl + d), idioma, U["aire"]), *U["justificado"])["fuera"] for d in (-2, -1, 0, 1, 2)]
        q = {k: max(x[k] for x in s) if k in ("espacio_max", "guiones_seguidos") else sum(x[k] for x in s) / 5 for k in s[0]}
        out.append({**q, "fuera_aire": sum(a) / 5, "cpl": cpl, "idioma": idioma})
    return out


def medir_estilo(nombre, peso, ruta):
    import micro as M
    f = M.Fuente(ruta)
    t = texto("es")
    letras, pares = M.frecuencias(t)
    m = M.todo(f, t, letras, pares)
    refs = referencia(peso)
    col = lambda k: [r[k] for r in refs.values()]  # noqa: E731
    rng = lambda k, d=2: f"{min(col(k)):.{d}f}–{max(col(k)):.{d}f}"  # noqa: E731
    filas = [
        ("Gris medio (tinta en la banda de la x)", f"{m['gris']:.3f}", rng("gris", 3), _rango(m["gris"], col("gris"))),
        ("Variación de gris entre letras", f"{100 * m['gris_cv']:.1f} %", f"{100 * min(col('gris_cv')):.1f}–{100 * max(col('gris_cv')):.1f} %",
         _rango(m["gris_cv"], col("gris_cv"), lado="max")),
        ("Variación del blanco entre letras", f"{100 * m['hueco_cv']:.1f} %", f"{100 * min(col('hueco_cv')):.1f}–{100 * max(col('hueco_cv')):.1f} %",
         _rango(m["hueco_cv"], col("hueco_cv"), lado="max")),
        ("Contraforma de la n ÷ blanco entre dos n", f"{m['contraforma_hueco']:.2f}", rng("contraforma_hueco"),
         _rango(m["contraforma_hueco"], col("contraforma_hueco"))),
        ("Efecto de rayas (pico de autocorrelación)", f"{m['pico']:.3f}", rng("pico", 3), _rango(m["pico"], col("pico"), lado="max")),
        ("Espacio de palabra (em)", f"{m['espacio_em']:.3f}", f"{U['espacio'][0]:.3f}–{U['espacio'][2]:.3f}",
         OK if U["espacio"][0] <= m["espacio_em"] <= U["espacio"][2] else MAL),
        ("Espacio de palabra ÷ blanco entre letras", f"{m['espacio_hueco']:.2f}", rng("espacio_hueco"),
         _rango(m["espacio_hueco"], col("espacio_hueco"), lado="min")),
        ("Filete en pantalla a cuerpo normal (tinta)", f"{m['filete_px']:.2f}", rng("filete_px"), _rango(m["filete_px"], col("filete_px"), lado="min")),
    ]
    # letras y pares que se salen
    fuera_l = []
    for c, v in m["gris_letras"].items():
        q = [r["gris_letras"][c] for r in refs.values() if c in r["gris_letras"]]
        med, d = sum(q) / len(q), max(q) - min(q)
        if (v > max(q) or v < min(q)) and abs(v - med) > max(U["letra"], d / 2):
            fuera_l.append((v - med, c, v, med))
    conf = [(k, v, max(r["confusion"][k] for r in refs.values())) for k, v in m["confusion"].items()]
    conf = [(k, v, x) for k, v, x in conf if v > x + .01]
    filas.append(("Letras fuera de gris", str(len(fuera_l)), "0", REV if fuera_l else OK))
    filas.append(("Pares de letras que se confunden en pantalla", str(len(conf)), "0", REV if conf else OK))

    # bloques justificados: solo con espacios, y con el margen de interletra y escala
    lc = f.ancho(t.replace("\n", " ")) / len(t.replace("\n", " "))
    bloques = [q for i in ("es", "en") for q in componer_bloques(f, i, U["medidas"])]
    sirve = lambda q: q["fuera_aire"] <= U["fuera_max"] and q["rios"] <= U["rios_max"]  # noqa: E731
    base = [q for q in bloques if q["cpl"] == U["medida_base"]]
    for q in base:
        rb = [r["bloque_" + q["idioma"]] for r in refs.values()]
        filas.append((f"Justificado a {q['cpl']} car. ({q['idioma']}): renglones fuera de 80–133 %", f"{q['fuera']:.0f} %",
                      f"{min(rb):.0f}–{max(rb):.0f} %", _rango(q["fuera"], rb, lado="max")))
    minima = next((c for c in U["medidas"] if all(sirve(q) for q in bloques if q["cpl"] >= c)), None)

    # interlínea y tamaños mínimos
    choque = M.choque_renglones(f)
    linea = (f.tt["hhea"].ascent - f.tt["hhea"].descent + f.tt["hhea"].lineGap) / f.upm
    filas.append(("Interlínea propia de la fuente", f"{linea:.2f}", f"≥ {choque:.2f} (sin choques)", OK if linea >= choque else MAL))
    x_mm = lambda grados, cm: 2 * cm * 10 * __import__("math").tan(__import__("math").radians(grados) / 2)  # noqa: E731
    filete = grosor_filete(f)
    pt = x_mm(.2, 40) / .3528 / m["xh"]
    pt_fil = U["filete_pt"] / filete
    px = x_mm(.2, U["pantalla_cm"]) / U["pixel_mm"] / m["xh"]
    tam = {"impreso_pt": pt, "impreso_filete_pt": pt_fil, "pantalla_px": px, "filete": filete * f.upm}
    lim = max(pt, pt_fil)
    filas.append(("Cuerpo mínimo impreso", f"{lim:.1f} pt", f"≤ {U['cuerpo_pt']} pt", OK if lim <= U["cuerpo_pt"] else MAL))
    return {"nombre": nombre, "peso": peso, "filas": filas, "medidas": m, "letras_fuera": sorted(fuera_l, key=lambda x: -abs(x[0])),
            "confusiones": conf, "bloques": bloques, "medida_minima": minima, "choque": choque, "tamanos": tam, "ancho_medio": lc / f.upm}


def grosor_filete(f):
    """Barra horizontal más fina de e, H y A (en em)."""
    import numpy as np
    import freetype
    px = 1000
    out = []
    for ch in "eHA":
        f.ft.set_char_size(px * 64, 0, 72, 72)
        f.ft.load_char(ch, freetype.FT_LOAD_RENDER | freetype.FT_LOAD_NO_HINTING)
        b = f.ft.glyph.bitmap
        a = np.array(b.buffer, dtype=np.uint8).reshape(b.rows, b.pitch)[:, :b.width] > 127
        c = a[:, b.width // 2]
        d = np.flatnonzero(np.diff(np.concatenate([[0], c.astype(int), [0]])))
        tramos = [(d[i + 1] - d[i], d[i]) for i in range(0, len(d), 2)]
        medio = [g for g, y in tramos if .2 * b.rows < y < .8 * b.rows]
        if medio:
            out.append(min(medio))
    return min(out) / px


def familia(res):
    """Escalones de peso: cada estilo debe distinguirse del vecino sin saltos bruscos."""
    out = []
    for a, b in zip(res, res[1:]):
        k = b["medidas"]["gris"] / a["medidas"]["gris"]
        r = [y["gris"] / x["gris"] for x, y in zip(referencia(a["peso"]).values(), referencia(b["peso"]).values())] \
            if len(referencia(a["peso"])) == len(referencia(b["peso"])) else None
        out.append((f"{a['nombre']} → {b['nombre']}", k, r))
    return out


def medir(estricto=False):
    res = [medir_estilo(*e) for e in estilos()]
    DEST.mkdir(parents=True, exist_ok=True)
    t = [f"# {C.FAMILY} · microtipografía", "", f"Versión {C.VERSION}. Rango: el de nueve familias {C.CLASE} de texto publicadas, en el peso más cercano, "
         "o el límite de la bibliografía. Método: `pipeline/docs/microtipografia.md`.", "",
         "| Prueba | " + " | ".join(r["nombre"] for r in res) + " |", "| --- |" + " --- |" * len(res)]
    for i, (n, *_) in enumerate(res[0]["filas"]):
        t.append(f"| {n} | " + " | ".join(f"{r['filas'][i][1]} · {r['filas'][i][3]}" for r in res) + " |")
    for r in res:
        t += ["", f"## {r['nombre']}", "", "| Prueba | Valor | Rango | Resultado |", "| --- | --- | --- | --- |"]
        t += [f"| {a} | {b} | {c} | {d} |" for a, b, c, d in r["filas"]]
        if r["letras_fuera"]:
            t += ["", "Letras fuera de gris (desvío frente a la media de la fuente; entre paréntesis, lo habitual): "
                  + ", ".join(f"**{c}** {v:+.0f} % ({m:+.0f} %)" for _, c, v, m in r["letras_fuera"]) + "."]
        if r["confusiones"]:
            t += ["", "Se parecen más de lo habitual en pantalla: " + ", ".join(f"{k} ({v:.2f}; máximo de referencia {x:.2f})" for k, v, x in r["confusiones"]) + "."]
        t += ["", "| Justificado | Fuera de 80–133 % | Con letras ±2 % | Espacio máximo | Guiones | Seguidos | Ríos por 100 renglones |", "| --- | --- | --- | --- | --- | --- | --- |"]
        t += [f"| {q['idioma']} · {q['cpl']} car. | {q['fuera']:.0f} % | {q['fuera_aire']:.0f} % | {100 * q['espacio_max']:.0f} % | {q['guiones']:.0f} % | {q['guiones_seguidos']} | {q['rios']:.1f} |"
              for q in r["bloques"]]
        z = r["tamanos"]
        t += ["", "- Justificado: " + (f"desde **{r['medida_minima']} caracteres** por renglón, con interletra y escala de glifo en ±{100 * U['aire']:.0f} %; "
              "por debajo, en bandera." if r["medida_minima"] else "**mejor en bandera**: ninguna medida probada queda pareja."),
              f"- Cuerpo mínimo impreso: **{max(z['impreso_pt'], z['impreso_filete_pt']):.1f} pt** (altura de x legible a 40 cm: {z['impreso_pt']:.1f}; "
              f"filete de {z['filete']:.0f} unidades a {U['filete_pt']} pt: {z['impreso_filete_pt']:.1f}).",
              f"- Cuerpo mínimo en pantalla: **{z['pantalla_px']:.0f} px** (a {U['pantalla_cm']} cm, píxel de {U['pixel_mm']} mm).",
              f"- Interlínea sin choques: desde {r['choque']:.2f}; para leer, 1.25–1.35 hasta 65 caracteres y 1.4–1.5 en renglones más largos o en pantalla."]
    t += ["", "## Escalones de peso", ""]
    for n, k, r in familia(res):
        t.append(f"- {n}: el gris crece ×{k:.2f}" + (f" (referencia: ×{min(r):.2f}–{max(r):.2f})." if r else "."))
    (DEST / "informe.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    (DEST / "datos.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    for r in res:
        print(f"{r['nombre']:10}", " ".join(f"{k}:{sum(x[3] == k for x in r['filas'])}" for k in (OK, REV, MAL)))
        for a, b, c, d in r["filas"]:
            if d != OK:
                print(f"   {d}: {a} = {b} (rango {c})")
    print(C.rel(DEST / "informe.md"))
    if estricto and any(x[3] == MAL for r in res for x in r["filas"]):
        sys.exit(1)


# --- Propuesta de espaciado ----------------------------------------------------------------------------------

def espaciado():
    """Mínimos cuadrados sobre los pares del texto: qué lados hay que mover, por estilo, para que los
    blancos se repartan como en las familias de referencia. La media no cambia: la fuente no se aprieta ni se abre."""
    import micro as M
    import numpy as np
    letras, pares = M.frecuencias(texto("es") + texto("en"))
    deltas, antes = {}, {}
    for nombre, peso, ruta in estilos():
        f = M.Fuente(ruta)
        refs = referencia(peso)
        _, cv, h = M.blancos_pares(f, pares)
        ind = {(c, l): i for i, (c, l) in enumerate((c, l) for c in sorted(letras) for l in ("izq", "der"))}
        A, b = [], []
        for p, v in h.items():
            q = [r["hueco_pares"][p] for r in refs.values() if p in r["hueco_pares"]]
            if len(q) < 5:
                continue
            w = pares[p] ** .5
            fila = np.zeros(len(ind))
            fila[ind[p[0], "der"]] = fila[ind[p[1], "izq"]] = w
            A.append(fila)
            b.append(-w * (v - float(np.median(q))))
        n = len(ind)
        A += list(np.eye(n) * U["freno"])               # freno: sin datos suficientes, el lado no se mueve
        b += [0] * n
        x = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0] * f.xh / 100
        tope = U["lado_max"]
        deltas[nombre] = {k: float(np.clip(x[i], -tope, tope)) for k, i in ind.items()}
        antes[nombre] = cv
    comun = {}
    for c in sorted(letras):
        v = [round(float(np.mean([d[c, l] for d in deltas.values()]))) for l in ("izq", "der")]
        v = [0 if abs(q) < U["lado_min"] else q for q in v]
        if any(v):
            comun[c] = tuple(v)
    t = [f"# {C.FAMILY} · propuesta de espaciado", "", "Unidades que hay que sumar a cada lado, iguales en todos los pesos. "
         "Para aplicarla, copia en `proyecto.py` y vuelve a compilar:", "", "```python", "AJUSTE_LADOS = {"]
    t += [f'    "{c}": ({a}, {b}),' for c, (a, b) in comun.items()] + ["}", "```", "",
         "| Letra | " + " | ".join(f"{n} izq. | {n} der." for n in deltas) + " |", "| --- |" + " --- | --- |" * len(deltas)]
    t += [f"| {c} | " + " | ".join(f"{d[c, 'izq']:+.0f} | {d[c, 'der']:+.0f}" for d in deltas.values()) + " |" for c in sorted(letras)]
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "espaciado.md").write_text("\n".join(t) + "\n", encoding="utf-8")
    print("AJUSTE_LADOS =", comun)
    print(C.rel(DEST / "espaciado.md"))
    return comun


# --- Muestras ------------------------------------------------------------------------------------------------------

def _pdf(res):
    import micro as M
    from fontTools.pens.basePen import BasePen
    from reportlab.pdfgen import canvas

    class Pluma(BasePen):
        def __init__(self, gs, p):
            super().__init__(gs)
            self.p = p

        def _moveTo(self, a):
            self.p.moveTo(*a)

        def _lineTo(self, a):
            self.p.lineTo(*a)

        def _curveToOne(self, a, b, c):
            self.p.curveTo(*a, *b, *c)

        def _closePath(self):
            self.p.close()

    W, Ht, mg = 612, 792, 54
    ruta = DEST / "impresion.pdf"
    c = canvas.Canvas(str(ruta), pagesize=(W, Ht))
    c.setTitle(f"{C.FAMILY} · microtipografía")
    c.setAuthor(C.DESIGNER)
    formas = set()

    def linea(f, s, x, y, cuerpo, rel=1.0):
        k = cuerpo / f.upm
        for n, av, dx, dy, i in f.componer(s):
            if s[i] == " ":
                x += av * k * rel
                continue
            forma = f"g{id(f)}_{f.orden.index(n)}"
            if forma not in formas:                    # cada glifo se guarda una sola vez en el PDF
                formas.add(forma)
                p = c.beginPath()
                f.gs[n].draw(Pluma(f.gs, p))
                c.beginForm(forma, *(f.caja(n)[i] + (-9, -9, 9, 9)[i] for i in range(4)))
                c.drawPath(p, fill=1, stroke=0)
                c.endForm()
            c.saveState()
            c.translate(x + dx * k, y + dy * k)
            c.scale(k, k)
            c.doForm(forma)
            c.restoreState()
            x += av * k
        return x

    def columna(f, tx, x, y, ancho, cuerpo, inter, idioma, fondo, marcar=True):
        for t, rel, _, ultimo in M.bloque(f, tx, ancho / cuerpo * f.upm, idioma):
            if y < fondo:
                break
            linea(f, t, x, y, cuerpo, rel)
            if marcar and not ultimo and not (U["justificado"][0] - .005 <= rel <= U["justificado"][1] + .005):
                c.setFillColorRGB(.85, .1, .1)
                c.rect(x - 9, y, 3, cuerpo * .5, fill=1, stroke=0)
                c.setFillColorRGB(0, 0, 0)
            y -= cuerpo * inter
        return y

    fs = {n: M.Fuente(r) for n, _, r in estilos()}
    texto_es, texto_en = texto("es"), texto("en")
    for r in res:
        n, f = r["nombre"], fs[r["nombre"]]
        ancho_lc = r["ancho_medio"]
        pagina = lambda s: (linea(f, f"{C.FAMILY} {n} · {s}", mg, Ht - 36, 8),)  # noqa: E731, B023
        pagina("impresión al 100 %. Marca roja: renglón con espacios fuera de 80–133 %")
        y = Ht - 72
        for cuerpo, cpl, inter in ((11, 72, 1.35), (10, 66, 1.35), (9, 60, 1.35)):
            linea(f, f"{cpl} caracteres por renglón · {cuerpo} / {cuerpo * inter:.1f} pt", mg, y, 7)
            y = columna(f, "\n".join(texto_es.split("\n")[:2]), mg, y - 16, cpl * ancho_lc * cuerpo, cuerpo, inter, "es", mg) - 14
        c.showPage()
        pagina("dos columnas, 9 / 12 pt, español e inglés")
        w = (W - 2 * mg - 20) / 2
        columna(f, texto_es, mg, Ht - 72, w, 9, 1.33, "es", mg)
        columna(f, texto_en, mg + w + 20, Ht - 72, w, 9, 1.33, "en", mg)
        c.showPage()
        pagina("cascada: del cuerpo mínimo al título")
        y = Ht - 72
        for cuerpo in (6, 7, 8, 9, 10, 11, 12, 14, 18, 24, 36):
            for t in M.renglones_bandera(f, texto_es.split("\n")[1], (W - 2 * mg - 24) / cuerpo * f.upm)[:3 if cuerpo < 14 else 1]:
                linea(f, str(cuerpo), mg - 24, y, 6)
                linea(f, t, mg, y, cuerpo)
                y -= cuerpo * 1.32
            y -= 7
        c.showPage()
    f0 = fs[res[0]["nombre"]]
    linea(f0, f"{C.FAMILY} · la familia junta: mismo texto en cada peso, 10 / 13.5 pt", mg, Ht - 36, 8)
    y = Ht - 72
    for r in res:
        f = fs[r["nombre"]]
        linea(f, r["nombre"], mg, y, 8)
        y = columna(f, texto_es.split("\n")[0], mg, y - 16, W - 2 * mg, 10, 1.35, "es", mg, False) - 18
    c.save()
    return ruta


def _html(res):
    caras, pesos = [], []
    for n, w, r in estilos():
        web = C.FONTS / "webfonts" / (r.stem + ".woff2")
        dato, fmt = (web, "woff2") if web.exists() else (r, "truetype" if r.suffix == ".ttf" else "opentype")
        b = base64.b64encode(dato.read_bytes()).decode()
        caras.append(f"@font-face{{font-family:'Muestra';font-weight:{w};src:url(data:font/{fmt};base64,{b}) format('{fmt}')}}")
        pesos.append((n, w))
    ps = "".join(f"<p>{p}</p>" for p in texto("es").strip().split("\n"))
    bot = "".join(f'<button data-w="{w}"{" aria-pressed=true" if i == 0 else ""}>{n}</button>' for i, (n, w) in enumerate(pesos))
    # frases enteras, hasta unos 250 caracteres: nunca se corta una palabra
    muestra_corta = ""
    for frase in texto("es").split("\n")[1].split(". "):
        if muestra_corta and len(muestra_corta) + len(frase) > 250:
            break
        muestra_corta += frase.rstrip(".") + ". "
    muestra_corta = muestra_corta.strip()
    casc = "".join(f'<div class="fila"><span>{s} px</span><p style="font-size:{s}px">{muestra_corta}</p></div>' for s in (11, 12, 13, 14, 15, 16, 18, 20))
    conf = "Il1 rn m · O0 · S5 B8 · 6 8 3 · cl d · vv w · Illinois · Ilíada 1101 · morir modem"
    h = f"""<!doctype html><html lang="es"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{C.FAMILY} · prueba en pantalla</title><style>{''.join(caras)}
:root{{--f:#fff;--t:#1a1a1a;--g:#666;--l:#ccc}}body.osc{{--f:#161616;--t:#e8e8e8;--g:#a0a0a0;--l:#444}}
*{{box-sizing:border-box}}body{{margin:0;background:var(--f);color:var(--t);font-family:Muestra,serif;font-weight:{pesos[0][1]}}}
nav{{position:sticky;top:0;background:var(--f);border-bottom:1px solid var(--l);padding:10px 16px;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;font:13px system-ui,sans-serif}}
button{{font:inherit;color:var(--t);background:none;border:1px solid var(--l);border-radius:4px;padding:5px 10px;cursor:pointer}}button[aria-pressed=true]{{background:var(--t);color:var(--f)}}
label{{display:flex;gap:6px;align-items:center}}main{{padding:24px 16px 80px;max-width:1100px;margin:auto}}h2{{font:600 13px system-ui,sans-serif;color:var(--g);margin:40px 0 12px}}
#b{{font-size:17px;line-height:1.45;width:65ch;max-width:100%}}#b p{{margin:0;hyphens:manual}}#b p+p{{text-indent:1.4em}}
#b.j{{text-align:justify}}#b.j p{{hyphens:auto}}body.wcag #b{{line-height:1.5;letter-spacing:.12em;word-spacing:.16em}}body.wcag #b p{{margin-bottom:2em;text-indent:0}}
.fila{{display:grid;grid-template-columns:52px 1fr;gap:12px;margin:0 0 14px}}.fila span{{font:12px system-ui;color:var(--g)}}.fila p{{margin:0;line-height:1.4;max-width:65ch}}
.c p{{margin:0 0 6px}}</style>
<nav>{bot}<label>Cuerpo <input id="s" type="range" min="11" max="24" value="17"><output id="so">17 px</output></label>
<label>Medida <input id="m" type="range" min="30" max="85" value="65"><output id="mo">65</output></label>
<label>Interlínea <input id="i" type="range" min="110" max="180" value="145"><output id="io">1.45</output></label>
<button id="jt" aria-pressed="false">Justificar</button><button id="ot" aria-pressed="false">Fondo oscuro</button><button id="wt" aria-pressed="false">Espaciado WCAG</button></nav>
<main><h2>Bloque de texto</h2><div id="b">{ps}</div><h2>Cascada de cuerpos</h2>{casc}
<h2>Letras que se confunden</h2><div class="c">{''.join(f'<p style="font-size:{s}px">{conf}</p>' for s in (12, 14, 17, 24))}</div></main>
<script>const q=s=>document.querySelector(s),b=q('#b');document.querySelectorAll('[data-w]').forEach(x=>x.onclick=()=>{{document.body.style.fontWeight=x.dataset.w;document.querySelectorAll('[data-w]').forEach(y=>y.setAttribute('aria-pressed',y===x))}});
q('#s').oninput=e=>{{b.style.fontSize=e.target.value+'px';q('#so').value=e.target.value+' px'}};q('#m').oninput=e=>{{b.style.width=(e.target.value*{res[0]['ancho_medio']:.4f})+'em';q('#mo').value=e.target.value}};q('#m').oninput({{target:q('#m')}});
q('#i').oninput=e=>{{b.style.lineHeight=e.target.value/100;q('#io').value=(e.target.value/100).toFixed(2)}};
const alt=(id,f)=>q(id).onclick=e=>e.target.setAttribute('aria-pressed',f());alt('#jt',()=>b.classList.toggle('j'));alt('#ot',()=>document.body.classList.toggle('osc'));
alt('#wt',()=>{{const v=document.body.classList.toggle('wcag');b.style.lineHeight=v?'':q('#i').value/100;return v}});</script></html>"""
    ruta = DEST / "pantalla.html"
    ruta.write_text(h, encoding="utf-8")
    return ruta


def muestra():
    datos = DEST / "datos.json"
    if not datos.exists():
        medir()
    res = json.loads(datos.read_text(encoding="utf-8"))
    print(C.rel(_pdf(res)))
    print(C.rel(_html(res)))


def referencias(carpeta):
    import re
    from datetime import date
    import micro as M
    t = texto("es")
    letras, pares = M.frecuencias(t + texto("en"))
    out = {}
    for p in sorted(Path(carpeta).rglob("*-latin-*-normal.woff2")):
        fam, w = re.match(r"(.+)-latin-(\d+)-normal", p.name).groups()
        f = M.Fuente(p)
        m = M.todo(f, t, letras, pares)
        m["hueco_pares"] = {k: round(v, 1) for k, v in M.blancos_pares(f, pares, todos=True)[2].items()}
        for i in ("es", "en"):
            m["bloque_" + i] = componer_bloques(f, i, (U["medida_base"],))[0]["fuera"]
        out.setdefault(w, {})[fam] = json.loads(json.dumps(m, default=float), parse_float=lambda v: round(float(v), 4))
        print(w, fam)
    REFERENCIAS.write_text(json.dumps({"origen": f"Fontsource (familias {C.CLASE} con licencia OFL), {date.today():%Y-%m}", "pesos": out},
                                      ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main():
    a = sys.argv[1:]
    orden, estricto = (a[0] if a else ""), "--estricto" in a
    if orden == "medir":
        medir(estricto)
    elif orden == "espaciado":
        espaciado()
    elif orden == "muestra":
        muestra()
    elif orden == "todo":
        medir()
        espaciado()
        muestra()
        if estricto:
            medir(True)
    elif orden == "referencias" and len(a) > 1:
        referencias(a[1])
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
