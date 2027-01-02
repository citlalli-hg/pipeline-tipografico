"""QA del gris: mide glifo a glifo lo que hace que una letra se vea más alta, más ancha o más oscura
que sus vecinas aunque las líneas de la fuente estén bien, y lo corrige.

    python pipeline/scripts/20_gris.py [ESTILO ...] [--simular]      (mise run gris)
        Sin estilos, el dibujado (ESTILO_DIBUJO). Lee las fuentes compiladas de fonts/otf.
        1. Mide y aplica las correcciones automáticas a la hoja de origen de cada glifo (semilla, o
           hojas/familia/<estilo>/), salvo las que GRIS_EXCLUIR marca como decisión de diseño.
        2. Vuelve a medir con las automáticas puestas y deja lo que queda a mano en una ronda abierta,
           correcciones/gris-<estilo>-<fecha>-a-mano/, con la nota de cada glifo en la hoja.
        3. Escribe proofs/gris/informe.md, muestra-<estilo>.png (texto antes y después y los glifos
           cambiados superpuestos) y textura-<estilo>.png.
        Con --simular no toca hojas ni crea rondas. correcciones/gris-aplicadas.json guarda la huella de la
        compilación medida: hasta que se vuelva a publicar, no se aplica dos veces.

Siete criterios (método y bibliografía en docs/gris.md):
  1. Alturas por forma: planas en su línea, redondas con el sobresalto de la o/O, puntas con más.
  2. Anchos dentro de cada grupo de formas parecidas (n h u, b d p q, c e, v y, O Q).
  3. Astas: cada asta contra el asta principal de la n (o la H).
  4. Curvas y filetes: sobrepeso de la curva sobre el asta y filetes contra los de la o/O.
  5. Centro óptico: barras de H E F por encima del centro geométrico.
  6. Contraformas: blanco cerrado contra el de su grupo.
  7. Gris y manchas: tinta de cada letra frente a familias de referencia y picos de negro desenfocados.
Además, puntos de control fuera del dibujo (faltan nodos en los extremos).
Automáticas (geometría pequeña que no cambia el carácter del dibujo): alturas, astas, curvas,
filetes, barras y extremos. A mano: anchos, contraformas, gris de letra, manchas y filetes de letras
de un solo contorno.
"""
import datetime
import importlib
import json
import math
import re
import struct
import sys
import zlib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config as C  # noqa: E402

try:
    import numpy as np
    import micro as M
    import gris_propuestas as P
    from contornos import _flatten, bounds, tramos_x, tramos_y
except ImportError as e:
    sys.exit(f"Falta {e.name}: pip install -r pipeline/requirements-publicar.txt")

QA = importlib.import_module("19_qa")
MT = importlib.import_module("17_microtipografia")
DEST = C.ROOT / "proofs" / "gris"
MIN, MAY, CIF = "abcdefghijklmnopqrstuvwxyz", "ABCDEFGHIJKLMNOPQRSTUVWXYZ", "0123456789"

# Forma de cada letra en su línea de arriba y de abajo: p = plana o con remate, r = redonda,
# v = punta (vértice), None = no se compara (ganchos, colas, vértices que pueden ir en punta o planos).
# Una «r» que en el dibujo resulta plana (tinta ancha en el extremo) no se compara: es decisión de diseño.
def _formas(texto):
    texto = texto.replace(" ", "")
    assert len(texto) == len(MIN + MAY + CIF), "tabla de formas incompleta"
    return {c: (None if v == "-" else v) for c, v in zip(MIN + MAY + CIF, texto)}


#                  abcdefghijklmnopqrstuvwxyz ABCDEFGHIJKLMNOPQRSTUVWXYZ 0123456789
ARRIBA = _formas("rprpr-rppppprrrrrrr-pppppp vprpppr pppppp- rprprpp p-ppp rprrpprprr")
ABAJO = _formas("rrrrrp-pp-ppppr ppprrrvvp-p pprpppr pprpp-- rp-prpr vvppp rpprprrprr")
ASCENDENTES = set("bdfhklt")
DESCENDENTES = set("gjpqy")

GRUPOS_ANCHO = ["nhu", "bdpq", "ce", "vy", "OQ"]
GRUPOS_CONTRA = ["bdpq", "OQ"]
# astas: qué tramos son astas (índice, de izquierda a derecha) y a qué altura se cortan
# (fracción de la altura de x o de mayúsculas; "asc" = entre la altura de x y la ascendente)
ASTAS = {"n": ((0, -1), .5), "m": ((0, 1, -1), .5), "h": ((0, -1), .5), "u": ((0, -1), .5), "b": ((0,), "asc"),
         "p": ((0,), .5), "d": ((-1,), "asc"), "q": ((-1,), .5), "a": ((-1,), .8), "i": ((0,), .5), "j": ((0,), .5),
         "l": ((0,), "asc"), "k": ((0,), "asc"), "r": ((0,), .5),
         "H": ((0, -1), .28), "I": ((0,), .28), "L": ((0,), .5), "E": ((0,), .28), "F": ((0,), .28), "T": ((0,), .5),
         "D": ((0,), .5), "B": ((0,), .28), "P": ((0,), .28), "R": ((0,), .28), "K": ((0,), .85), "J": ((-1,), .6)}
# redondas: (referencia, tramo de la panza a media altura: 0 izquierda, -1 derecha, None ambos).
# La g no entra: de uno o dos pisos, a media altura no siempre se corta la panza.
CURVAS = {"o": ("o", None), "c": ("o", 0), "e": ("o", 0), "b": ("o", -1), "d": ("o", 0), "p": ("o", -1), "q": ("o", 0),
          "O": ("O", None), "C": ("O", 0), "G": ("O", 0), "D": ("O", -1), "Q": ("O", None)}
SIN_FILETE_ABAJO = set("gGQ")         # la lazada, el espolón de la G o la cola cruzan el filete de abajo
BARRAS = {"H": "entre", "E": "brazo", "F": "brazo", "B": "centro"}

UMBRAL = {"plana": 2, "redonda": 3, "ancho": .03, "asta": .04, "curva": (1.03, 1.15), "filete": .15,
          "contra": .10, "letra": 3, "tinta_may": .20, "mancha": .10, "extremos": 5, **C.GRIS}


# --- Medidas por glifo ---------------------------------------------------------------------------

def _tramos(cs, y):
    return [(a, b) for a, b in tramos_y(cs, y) if b - a > 1]


def _vtramos(cs, x):
    return [(a, b) for a, b in tramos_x(cs, x) if b - a > 1]


def _area(pts):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(pts, pts[1:] + pts[:1])) / 2


def contraforma(cs):
    """Blanco cerrado: suma de los contornos que giran al revés que el mayor."""
    a = [_area(_flatten(c, 12)) for c in cs]
    if not a:
        return 0
    signo = math.copysign(1, max(a, key=abs))
    return sum(-v * signo for v in a if v * signo < 0)


def sin_puntos(cs, tope):
    """Quita puntos y acentos: contornos que empiezan por encima de `tope`."""
    return [c for c in cs if P.caja([c])[1] < tope]


def _filete(cs, xa, xb, medio):
    """Filete más fino de arriba y de abajo entre xa y xb: (grosor, x, borde interior)."""
    arriba, abajo = [], []
    for i in range(1, 20):
        x = xa + (xb - xa) * i / 20
        v = _vtramos(cs, x)
        sup = [t for t in v if t[0] > medio]
        inf = [t for t in v if t[1] < medio]
        if sup:
            a, b = min(sup)
            arriba.append((b - a, x, a))
        if inf:
            a, b = max(inf)
            abajo.append((b - a, x, b))
    return (min(arriba) if arriba else None), (min(abajo) if abajo else None)


def medir(f, ch):
    n = f.cmap.get(ord(ch))
    if not n:
        return None
    cs = f.contornos(n)
    if not cs:
        return None
    es_caja = ch in MAY or ch in CIF
    alto = C.CAP_HEIGHT if es_caja else C.X_HEIGHT
    cuerpo = sin_puntos(cs, alto * 1.04) if ch in "ij" else cs
    x0, y0, x1, y1 = P.caja(cuerpo)
    b = bounds(cuerpo)
    linea_arriba = C.ASCENDER if ch in ASCENDENTES else alto
    linea_abajo = C.DESCENDER if ch in DESCENDENTES else 0
    tr = _tramos(cuerpo, alto * (.28 if es_caja else .5))
    ancho_en = lambda y: sum(q - p for p, q in _tramos(cuerpo, y)) / max(1, x1 - x0)  # noqa: E731
    m = {"glifo": n, "alto": alto, "contornos": len(cuerpo), "plano_arriba": ancho_en(y1 - 1.5) > .25,
         "plano_abajo": ancho_en(y0 + 1.5) > .25, "caja": [round(v, 1) for v in (x0, y0, x1, y1)],
         "ancho": x1 - x0, "arriba": y1 - linea_arriba, "abajo": linea_abajo - y0, "contraforma": contraforma(cuerpo),
         "control_fuera": round(max(b[2] - x1, x0 - b[0], b[3] - y1, y0 - b[1]))}
    if ch in ASTAS:
        cuales, h = ASTAS[ch]
        ya = (alto + C.ASCENDER) / 2 if h == "asc" else alto * h
        ta = _tramos(cuerpo, ya)
        sel = [ta[i] for i in cuales if -len(ta) <= i < len(ta)]
        m["astas"] = [round(q - p, 1) for p, q in sel]
        m["astas_x"] = [(round(p, 1), round(q, 1)) for p, q in sel]
    if ch in CURVAS:
        c = _tramos(cuerpo, alto * .5)
        i = CURVAS[ch][1]
        if len(c) >= 2:
            lados = [0, -1] if i is None else [i]
            m["curvas"] = [(lado, round(c[lado][1] - c[lado][0], 1), round(c[lado][0], 1), round(c[lado][1], 1))
                           for lado in lados]
            m["curva"] = max(v for _, v, _, _ in m["curvas"])
            xa, xb = c[0][1], c[-1][0]
        else:
            xa, xb = (c[0][1] if c else x0 + .2 * (x1 - x0)), x1 - .15 * (x1 - x0)
        m["contra_x"] = (round(xa, 1), round(xb, 1))
        fa, fb = _filete(cuerpo, xa, xb, alto * .5)
        if fa:
            m["filete_arriba"], m["filete_arriba_en"] = round(fa[0], 1), (round(fa[1], 1), round(fa[2], 1))
        if fb and ch not in SIN_FILETE_ABAJO:
            m["filete_abajo"], m["filete_abajo_en"] = round(fb[0], 1), (round(fb[1], 1), round(fb[2], 1))
    if ch in BARRAS:
        m.update(_barra(cuerpo, ch, alto, tr, (x0, x1)))
    return m


def _barra(cs, ch, alto, tr, xs):
    """Barra o brazo central: grosor, altura de su centro y tramo horizontal que ocupa."""
    modo = BARRAS[ch]
    if modo == "entre" and len(tr) >= 2:
        x, zona = (tr[0][1] + tr[1][0]) / 2, (tr[0][1] - 2, tr[1][0] + 2)
    elif modo == "brazo" and tr:
        x, zona = tr[0][1] + 40, (tr[0][1] - 2, xs[1] + 2)
    else:
        x, zona = (xs[0] + xs[1]) / 2, None
    medio = [(a, b) for a, b in _vtramos(cs, x) if .15 * alto < (a + b) / 2 < .85 * alto]
    if not medio:
        return {}
    a, b = min(medio, key=lambda t: abs((t[0] + t[1]) / 2 - alto / 2))
    return {"barra": round(b - a, 1), "barra_centro": round((a + b) / 2, 1), "barra_y": (round(a, 1), round(b, 1)),
            "barra_zona": zona}


# --- Gris y manchas ------------------------------------------------------------------------------

def _gauss(img, s):
    r = max(1, int(3 * s))
    k = np.exp(-(np.arange(-r, r + 1) ** 2) / (2 * s * s))
    k /= k.sum()
    img = np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 1, img)
    return np.apply_along_axis(lambda v: np.convolve(v, k, mode="same"), 0, img)


def _asta_px(mf, px_em):
    img = M.imagen(mf, ["n"], px_em, 1.6)
    fila = img[int(px_em - mf.xh * px_em / mf.upm / 2)]
    d = np.flatnonzero(np.diff(np.concatenate([[0], (fila > .5).astype(int), [0]])))
    return (d[1] - d[0]) if len(d) >= 2 else None


def manchas(mf, letras, px_em=60):
    """Tinta media y pico de negro (desenfocado) de cada letra entre dos n (minúsculas) o dos H."""
    sigma = (_asta_px(mf, px_em) or 100 * px_em / mf.upm) * .6
    out = {}
    for ch in letras:
        ref = "H" if ch in MAY or ch in CIF else "n"
        g = mf.componer(ref * 2 + ch + ref * 2)
        if len(g) != 5:
            continue
        img = M.imagen(mf, [ref * 2 + ch + ref * 2], px_em, 1.6)
        k = px_em / mf.upm
        alto = (mf.cap if ref == "H" else mf.xh) * k
        banda = img[max(0, int(px_em - alto)):px_em + 1]
        x = 5 + sum(a[1] for a in g[:2]) * k
        sl = slice(int(x), int(math.ceil(x + g[2][1] * k)))
        ven = _gauss(banda, sigma)[:, sl]
        if ven.size:
            out[ch] = {"tinta": float(banda[:, sl].mean()), "pico": float(np.percentile(ven, 99))}
    return out


def textura_png(mf, ruta, px_em=22):
    """Cadenas de control desenfocadas, para ver a simple vista dónde se mancha el gris."""
    renglones = ["n" + "n".join(MIN) + "n", "o" + "o".join(MIN) + "o", "H" + "H".join(MAY) + "H", "O" + "O".join(MAY) + "O",
                 "el apus vuela veloz sobre la plaza y traza curvas en el aire"]
    img = _gauss(M.imagen(mf, renglones, px_em, 1.7), px_em * .06)
    png(ruta, 255 - np.clip(img * 255, 0, 255).astype(np.uint8))


def png(ruta, img):
    """PNG sin dependencias: gris (h × w) o RGB (h × w × 3), uint8."""
    color = img.ndim == 3
    h, w = img.shape[:2]
    img = np.ascontiguousarray(img, np.uint8)
    crudo = b"".join(b"\x00" + img[i].tobytes() for i in range(h))

    def trozo(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_bytes(b"\x89PNG\r\n\x1a\n" + trozo(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2 if color else 0, 0, 0, 0))
                     + trozo(b"IDAT", zlib.compress(crudo, 9)) + trozo(b"IEND", b""))


# --- Hallazgos y propuestas ----------------------------------------------------------------------

def _mediana(v):
    v = sorted(v)
    if not v:
        return None
    return v[len(v) // 2] if len(v) % 2 else (v[len(v) // 2 - 1] + v[len(v) // 2]) / 2


def _r(v):
    return round(v, 1)


def revisar(m, gm):
    """Lista de hallazgos: {glifo, criterio, texto, ops (automática) o None (a mano), nota}."""
    out = []

    def poner(ch, crit, texto, ops=None, sub=None, sugerencia=None):
        out.append({"glifo": ch, "criterio": crit, "clave": f"{ch}:{crit}" + (f"-{sub}" if sub else ""),
                    "texto": texto, "ops": ops or None, "nota": f"{crit}: {texto}", "sugerencia": sugerencia})

    # sobresalto de las redondas: el de proyecto.py si lo fija; si no, el que tienen la o y la O
    so = {"min": (C.OVERSHOOT,) * 2 if C.OVERSHOOT is not None else
          ((m["o"]["arriba"], m["o"]["abajo"]) if "o" in m else (10, 10)),
          "may": (C.OVERSHOOT_MAY,) * 2 if C.OVERSHOOT_MAY is not None else
          ((m["O"]["arriba"], m["O"]["abajo"]) if "O" in m else (10, 10))}
    fijo = {"min": C.OVERSHOOT is not None, "may": C.OVERSHOOT_MAY is not None}
    # 1. alturas: se estira la zona de arriba (o de abajo) de los contornos que llegan a ella
    for ch, x in m.items():
        caja_ = "may" if ch in MAY or ch in CIF else "min"
        ref = so[caja_]
        for lado, forma, i in (("arriba", ARRIBA.get(ch), 0), ("abajo", ABAJO.get(ch), 1)):
            d = round(x[lado])
            if forma == "p" and abs(d) > UMBRAL["plana"]:
                meta, txt = 0, f"{lado}: {'sobresale' if d > 0 else 'no llega'} {abs(d)} (forma plana: en la línea)"
            elif forma == "r" and abs(d - ref[i]) > UMBRAL["redonda"] and (fijo[caja_] or ch not in "oO") and not x["plano_" + lado]:
                meta, txt = round(ref[i]), f"{lado}: sobresalto {d} (redondas: {round(ref[i])})"
            elif forma == "v" and d < ref[i] - 1:
                meta, txt = round(ref[i]) + 2, f"{lado}: punta con sobresalto {d}, menos que las redondas ({round(ref[i])})"
            else:
                continue
            mov = meta - d
            op = {"op": "estirar", "eje": "y", "lado": "max" if lado == "arriba" else "min",
                  "d": mov if lado == "arriba" else -mov, "banda": _r(.4 * x["alto"]), "margen": _r(.35 * x["alto"])}
            if ch in "ij":
                op["sin_puntos"] = _r(x["alto"] * 1.04)
            poner(ch, "altura", f"{txt} → {'subir' if op['d'] > 0 else 'bajar'} la zona de {lado} {abs(mov)}", [op], lado)
    # 2. anchos por grupo (a mano: el ancho cambia la estructura de la letra)
    for grupo in GRUPOS_ANCHO:
        v = {c: m[c]["ancho"] for c in grupo if c in m}
        med = _mediana(list(v.values()))
        for c, a in v.items():
            if med and abs(a / med - 1) > UMBRAL["ancho"]:
                poner(c, "ancho", f"ancho {round(a)} (grupo {grupo}: {round(med)}, {100 * (a / med - 1):+.0f} %) "
                      f"→ acercar a {round(med)}, sin tocar grosores", sugerencia={"tipo": "ancho", "meta": med})
    # 3. astas: cada borde se mueve la mitad, el eje del asta queda donde está
    for caja_, ref in (("min", "n"), ("may", "H")):
        if not m.get(ref, {}).get("astas"):
            continue
        r = m[ref]["astas"][0]
        for c, x in m.items():
            if (c in MAY) != (caja_ == "may") or "astas" not in x:
                continue
            for k, (a, (xa, xb)) in enumerate(zip(x["astas"], x["astas_x"])):
                if (c == ref and k == 0) or abs(a / r - 1) <= UMBRAL["asta"]:
                    continue
                d = _r(r - a)
                y0, y1 = x["caja"][1] - 5, x["caja"][3] + 5
                ops = [{"op": "mover", "caja": [xa - 2, y0, xa + 2, y1], "dx": _r(-d / 2)},
                       {"op": "mover", "caja": [xb - 2, y0, xb + 2, y1], "dx": _r(d / 2)}]
                n_ = len(x["astas"])
                cual = "" if n_ == 1 else ("izquierda " if k == 0 else "derecha " if k == n_ - 1 else "central ")
                poner(c, "asta", f"asta {cual}{round(a)} (asta principal de la {ref}: {round(r)}, {100 * (a / r - 1):+.0f} %) → "
                      f"{'ensanchar' if d > 0 else 'adelgazar'} {abs(d):g} ({abs(d) / 2:g} por lado)", ops, cual.strip() or None)
    # 4. curvas (sobrepeso, desde dentro) y filetes (desde dentro)
    lo, hi = UMBRAL["curva"]
    for c, x in m.items():
        ref = CURVAS.get(c, (None,))[0]
        if not ref or ref not in m:
            continue
        asta = (m.get("n" if ref == "o" else "H", {}).get("astas") or [None])[0]
        if asta and "curvas" in x:
            ops, fuera = [], []
            xa, xb = x["contra_x"]
            for lado, v, a, b in x["curvas"]:
                q = v / asta
                if lo <= q <= hi:
                    continue
                d = _r(asta * (lo + .02 if q < lo else hi - .02) - v)      # lo justo para entrar en el rango
                fuera.append((abs(q - 1), q, v, d))
                if lado == 0:     # panza izquierda: se mueve el lado izquierdo del blanco
                    ops.append({"op": "estirar", "eje": "x", "lado": "min", "d": d, "banda": _r(.45 * (xb - xa)),
                                "sonda": [b, _r(x["alto"] * .5)]})
                else:
                    ops.append({"op": "estirar", "eje": "x", "lado": "max", "d": -d, "banda": _r(.45 * (xb - xa)),
                                "sonda": [a, _r(x["alto"] * .5)]})
            if ops:
                _, q, v, d = max(fuera)
                poner(c, "curva", f"curva {round(v)} = {100 * (q - 1):+.0f} % sobre el asta ({round(asta)}); se espera "
                      f"+{100 * (lo - 1):.0f} a +{100 * (hi - 1):.0f} % → {'engrosar' if d > 0 else 'adelgazar'} la panza "
                      f"desde dentro {abs(d):g}", ops if x["contornos"] > 1 else None)
        for lado in ("filete_arriba", "filete_abajo"):
            if lado not in x or lado not in m[ref] or c == ref:
                continue
            r = m[ref][lado]
            if abs(x[lado] / r - 1) <= UMBRAL["filete"]:
                continue
            d = _r(x[lado] - r)
            fx, fy = x[lado + "_en"]
            arriba = lado == "filete_arriba"
            op = {"op": "estirar", "eje": "y", "lado": "max" if arriba else "min", "d": d if arriba else -d,
                  "banda": _r(.4 * x["alto"]), "sonda": [fx, fy]}
            # en letras de un solo contorno (c, s…) el borde interior es el exterior: solo a mano
            poner(c, "filete", f"{lado.replace('_', ' ')} {round(x[lado])} ({ref}: {round(r)}) → "
                  f"{'adelgazar' if d > 0 else 'engrosar'} {abs(d):g} desde dentro", [op] if x["contornos"] > 1 else None,
                  "arriba" if arriba else "abajo",
                  {"tipo": "filete", "punto": [fx, fy], "radio": _r(.25 * x["alto"]), "d": -d})
    # 5. centro óptico
    href = m.get("H", {}).get("barra_centro")
    for c in BARRAS:
        x = m.get(c)
        if not x or "barra_centro" not in x or x["barra_centro"] >= C.CAP_HEIGHT / 2:
            continue
        meta = href if href and href >= C.CAP_HEIGHT / 2 and c != "H" else C.CAP_HEIGHT * .52
        d = _r(meta - x["barra_centro"])
        a, b = x["barra_y"]
        ops = [{"op": "mover", "caja": [x["barra_zona"][0], a - 2, x["barra_zona"][1], b + 2], "dy": d}] if x.get("barra_zona") else None
        poner(c, "centro", f"barra centrada en {round(x['barra_centro'])}, en o bajo el centro geométrico ({C.CAP_HEIGHT // 2}) "
              f"→ subirla {d:g}", ops)
    # 6. contraformas (a mano)
    for grupo in GRUPOS_CONTRA:
        v = {c: m[c]["contraforma"] for c in grupo if c in m and m[c]["contraforma"]}
        med = _mediana(list(v.values()))
        for c, a in v.items():
            if med and abs(a / med - 1) > UMBRAL["contra"]:
                poner(c, "contraforma", f"contraforma {100 * (a / med - 1):+.0f} % frente a su grupo ({grupo}) → "
                      f"{'cerrar' if a > med else 'abrir'} el blanco interior, sin mover el contorno de fuera",
                      sugerencia={"tipo": "contra", "rel": med / a - 1})
    # 7. gris y manchas (a mano; las automáticas de astas y curvas ya lo mueven: medir otra vez antes)
    gl, refs = gm.get("_letras", {}), gm.get("_refs", {})
    for c, v in gl.items():
        q = [r["gris_letras"][c] for r in refs.values() if c in r.get("gris_letras", {})]
        if not q:
            continue
        med, d = sum(q) / len(q), max(q) - min(q)
        if (v > max(q) or v < min(q)) and abs(v - med) > max(UMBRAL["letra"], d / 2):
            poner(c, "gris", f"{'más oscura' if v > med else 'más clara'} de lo habitual: {v:+.0f} % frente a la media "
                  f"(en las referencias: {min(q):+.0f} a {max(q):+.0f} %) → {'aligerar' if v > med else 'oscurecer'} "
                  f"≈{abs(v - med):.0f} % de tinta", sugerencia={"tipo": "tinta", "rel": (med - v) / (100 + v)})
    for caja_ in (MIN, MAY):
        v = {c: gm[c] for c in caja_ if c in gm}
        if not v:
            continue
        mt, mp = _mediana([x["tinta"] for x in v.values()]), _mediana([x["pico"] for x in v.values()])
        for c, x in v.items():
            d = x["tinta"] / mt - 1
            if caja_ == MAY and abs(d) > UMBRAL["tinta_may"]:
                meta = math.copysign(UMBRAL["tinta_may"], d)
                poner(c, "gris", f"{'más oscura' if d > 0 else 'más clara'} que la media de las mayúsculas: {100 * d:+.0f} % "
                      "de tinta (orientativo)", sugerencia={"tipo": "tinta", "rel": (meta - d) / (1 + d)})
            p = x["pico"] / mp - 1
            if p > UMBRAL["mancha"]:
                poner(c, "mancha", f"pico de negro {100 * p:+.0f} % sobre la media → abrir las uniones "
                      "(trampa de tinta) o adelgazar los trazos junto al cruce", sugerencia={"tipo": "union"})
    # extremos
    for c, x in m.items():
        if x.get("control_fuera", 0) > UMBRAL["extremos"]:
            poner(c, "extremos", f"puntos de control {x['control_fuera']} unidades fuera del dibujo → añadir nodos en los "
                  "extremos (no cambia la forma; ayuda al hinting y a interpolar)", [{"op": "extremos"}])
    return out




# --- Aplicar las automáticas ---------------------------------------------------------------------

def _orden(c):
    return (c not in MIN, c not in MAY, c)


def excluido(est, h):
    """¿Es una decisión de diseño (GRIS_EXCLUIR)? Se compara por prefijo: «F:asta» deja fuera todas las astas de la F."""
    return any(h["clave"].startswith(e) for e in C.GRIS_EXCLUIR.get(est, []) + C.GRIS_EXCLUIR.get("*", []))


REGISTRO = C.ROOT / "correcciones" / "gris-aplicadas.json"


def huella(f):
    """Huella de los contornos de la fuente compilada: si no cambió, las automáticas ya están en las hojas."""
    import hashlib
    return hashlib.sha256(f.t.getTableData("CFF ")).hexdigest()[:16]


def retocados_a_mano(est):
    """Glifos que ella corrigió a mano en una ronda propagada desde la última pasada automática de este estilo:
    la prueba no los vuelve a tocar (salvo nodos en los extremos) y lo que les quede va a la hoja a mano."""
    desde = _registro().get(est, {}).get("fecha")
    if not desde:
        return set()
    maestro = None if est == (C.ESTILO_DIBUJO or est) else est
    out = set()
    for man in sorted((C.ROOT / "correcciones").glob("*/manifiesto.json")):
        d = json.loads(man.read_text(encoding="utf-8"))
        ap = d.get("aplicada") or {}
        if d.get("maestro") == maestro and ap.get("fecha", "") >= desde and d.get("creada", "")[:10] >= desde:
            out.update(ap.get("glifos", []))
    return out


def _registro():
    return json.loads(REGISTRO.read_text(encoding="utf-8")) if REGISTRO.exists() else {}


def fuente_con_cambios(f, cambios, ruta):
    """Copia de la fuente compilada con los contornos cambiados, para medir el resultado y hacer la muestra."""
    from fontTools.pens.t2CharStringPen import T2CharStringPen
    from fontTools.ttLib import TTFont
    t = TTFont(str(f.ruta))
    if "CFF " not in t:
        sys.exit("la QA del gris mide las OTF (CFF); no encontré la tabla CFF en " + C.rel(f.ruta))
    cs = t["CFF "].cff.topDictIndex[0].CharStrings
    for g, contornos in cambios.items():
        viejo = cs[g]
        nominal = getattr(viejo.private, "nominalWidthX", 0)
        pen = T2CharStringPen(t["hmtx"][g][0] - nominal, None)
        for c in contornos:
            for op, a in c:
                getattr(pen, op)(*a)
        nuevo = pen.getCharString(private=viejo.private, globalSubrs=viejo.globalSubrs)
        if cs.charStringsAreIndexed:
            cs.charStringsIndex[cs.charStrings[g]] = nuevo
        else:
            cs.charStrings[g] = nuevo
    ruta.parent.mkdir(parents=True, exist_ok=True)
    t.save(str(ruta))
    return ruta


def _texto_muestra():
    palabras = MT.texto("es").split()
    renglones, act = [], ""
    for w in palabras:
        if len(act) + len(w) + 1 > 62:
            renglones.append(act)
            act = w
            if len(renglones) == 6:
                break
        else:
            act = f"{act} {w}".strip()
    return renglones


def muestra_png(est, antes, despues, cambios, f, ruta, px_em=34):
    """Una imagen por estilo: el texto antes y después y, debajo, los glifos cambiados superpuestos
    (negro = igual, rojo = se añadió, azul claro = se quitó)."""
    ma, md = M.Fuente(antes), M.Fuente(despues)
    renglones = _texto_muestra()
    bloques = []
    for etiqueta, mf in (("antes", ma), ("después", md)):
        bloques.append(1 - np.clip(M.imagen(ma, [f"{est} · {etiqueta}"], 18, 1.6), 0, 1))
        bloques.append(1 - np.clip(M.imagen(mf, renglones, px_em, 1.45), 0, 1))
    grises = [np.repeat((b * 255).astype(np.uint8)[..., None], 3, 2) for b in bloques]
    filas, fila, ancho_max = [], [], 1400
    for g in sorted(cambios, key=lambda n: _orden(chr(next(k for k, v in f.cmap.items() if v == n)))):
        av = f.avance(g)
        img = P.comparacion((f.contornos(g), av), (cambios[g], av), ([], []), s=.09, s_grande=.16)
        img = img[:img.shape[0] * 10 // 23]                 # solo la superposición, sin los renglones
        if fila and sum(x.shape[1] for x in fila) + img.shape[1] > ancho_max:
            filas.append(fila)
            fila = []
        fila.append(img)
    if fila:
        filas.append(fila)
    for fila in filas:
        h = max(x.shape[0] for x in fila)
        grises.append(np.concatenate([np.pad(x, ((0, h - x.shape[0]), (0, 0), (0, 0)), constant_values=255) for x in fila], 1))
    W = max(x.shape[1] for x in grises)
    sep = np.full((14, W, 3), 255, np.uint8)
    partes = []
    for x in grises:
        partes += [np.pad(x, ((0, 0), (0, W - x.shape[1]), (0, 0)), constant_values=255), sep]
    png(ruta, np.concatenate(partes))


def _aplicar_estilo(K, f, hs, simular):
    """Aplica a las hojas de origen las automáticas de un estilo. Devuelve (aplicadas, no_aplicadas, cambios en la fuente)."""
    est = f.nombre
    maestro = None if est == (C.ESTILO_DIBUJO or est) else est
    org = K.origenes(maestro)
    mano = retocados_a_mano(est)
    aplicadas, no, cambios = [], [], {}
    for ch in dict.fromkeys(h["glifo"] for h in hs if h["ops"]):
        mias = [h for h in hs if h["glifo"] == ch and h["ops"]]
        mias = [h for h in mias if not excluido(est, h)]
        if not mias:
            continue
        g = f.cmap[ord(ch)]
        if g in mano:
            no += [(h, "retocado a mano después de la última pasada: no se toca") for h in mias if h["criterio"] != "extremos"]
            mias = [h for h in mias if h["criterio"] == "extremos"]
            if not mias:
                continue
        ops = [op for h in mias for op in h["ops"]]
        if g not in org:
            no += [(h, "no encontré su hoja") for h in mias]
            continue
        ruta, fam, anchos = org[g]
        adv = K.anchos_de(ruta, anchos)
        hoja = K.leer(ruta, fam, adv).get(g) or []
        fuente = f.contornos(g)
        dx, dy, igual = P.ajuste(fuente, hoja) if hoja else (0, 0, False)
        if not igual:
            no += [(h, "la hoja no coincide con la fuente compilada: publica y vuelve a medir") for h in mias]
            continue
        nuevo = P.aplicar(hoja, ops, dx, dy)
        if not simular:
            K.reemplazar(ruta, fam, adv, g, nuevo)
            leido = K.leer(ruta, fam, adv).get(g) or []
            if not K.H.same(leido, K.H.signature(nuevo), tol=1):
                no += [(h, f"AVISO: la relectura de {C.rel(ruta)} no coincide; revisa el glifo") for h in mias]
                continue
        cambios[g] = P.aplicar(fuente, ops)
        aplicadas += [(h, C.rel(ruta)) for h in mias]
    return aplicadas, no, cambios


def _siluetas(K, f, a_mano, cambios, maestro, m):
    """Silueta sugerida (en coordenadas de la hoja) de cada glifo con recomendaciones a mano."""
    try:
        import shapely  # noqa: F401
    except ImportError:
        print("aviso: sin shapely no hay silueta sugerida en la hoja a mano (pip install -r pipeline/requirements-publicar.txt)")
        return {}
    org = K.origenes(maestro)
    asta = ((m.get("n") or {}).get("astas") or [C.X_HEIGHT * .2])[0]
    out = {}
    for ch in dict.fromkeys(h["glifo"] for h in a_mano):
        sug = [h["sugerencia"] for h in a_mano if h["glifo"] == ch and h.get("sugerencia")]
        g = f.cmap[ord(ch)]
        if not sug or g not in org:
            continue
        cs = cambios.get(g) or f.contornos(g)
        for s in sug:
            if s["tipo"] == "union":
                s["punto"], s["radio"] = P.punto_mas_negro(cs, asta), 1.2 * asta
        ruta, fam, anchos = org[g]
        hoja = K.leer(ruta, fam, K.anchos_de(ruta, anchos)).get(g) or []
        if not hoja:
            continue
        dx, dy, _ = P.ajuste(cs, hoja)
        sil = P.trasladar(P.silueta(cs, sug, asta), dx, dy)
        out[g] = [[[op, [list(p) for p in a]] for op, a in c] for c in sil]
    return out


def informe(res, fecha, simular):
    L = [f"# {C.FAMILY} · QA del gris · {fecha}", "",
         ("Simulación: no se tocó ninguna hoja. " if simular else "")
         + "Las automáticas se aplican solas a la hoja de origen; las recomendaciones a mano van a la hoja de la ronda "
         "`-a-mano`, medidas otra vez con las automáticas ya puestas. Método y bibliografía: `pipeline/docs/gris.md`.", ""]
    for est, r in res.items():
        L += [f"## {est}", "", f"Muestra: `muestra-{est}.png` · textura: `textura-{est}.png`"
              + (f" · hoja a mano: `{r['ronda']}/C01-correcciones.svg`" if r.get("ronda") else ""), "",
              f"### Aplicadas ({len(r['aplicadas'])})", "", "| Glifo | Criterio | Cambio | Hoja |", "| --- | --- | --- | --- |"]
        L += [f"| {h['glifo']} | {h['criterio']} | {h['texto']} | {hoja} |" for h, hoja in r["aplicadas"]]
        if r["no"]:
            L += ["", f"### Sin aplicar ({len(r['no'])})", "", "| Glifo | Propuesta | Motivo |", "| --- | --- | --- |"]
            L += [f"| {h['glifo']} | {h['texto']} | {m} |" for h, m in r["no"]]
        if r["excluidas"]:
            L += ["", f"### Decisiones de diseño (GRIS_EXCLUIR, {len(r['excluidas'])})", ""]
            L += [f"- {h['glifo']} · {h['criterio']}: {h['texto']}" for h in r["excluidas"]]
        L += ["", f"### A mano ({len(r['a_mano'])}, medidas después de las automáticas)", "",
              "| Glifo | Criterio | Qué se ve y qué se propone |", "| --- | --- | --- |"]
        L += [f"| {h['glifo']} | {h['criterio']} | {h['texto']} |" for h in sorted(r["a_mano"], key=lambda h: _orden(h["glifo"]))]
        L.append("")
    return "\n".join(L)


def _medir_fuente(f):
    mf = M.Fuente(f.ruta)
    m = {ch: x for ch in MIN + MAY + CIF if (x := medir(f, ch))}
    gm = manchas(mf, MIN + MAY)
    letras, _ = M.frecuencias(MT.texto("es") + MT.texto("en"))
    _, _, gm["_letras"] = M.gris_letras(mf, letras)
    gm["_refs"] = MT.referencia(f.t["OS/2"].usWeightClass)
    return m, gm, revisar(m, gm)


def main():
    args = sys.argv[1:]
    simular = "--simular" in args
    K = importlib.import_module("14_correcciones")
    fs = QA.cargar()
    quiero = [a for a in args if not a.startswith("--")] or [C.ESTILO_DIBUJO or fs[0].nombre]
    fecha = datetime.date.today().isoformat()
    DEST.mkdir(parents=True, exist_ok=True)
    res, medidas = {}, {}
    for f in fs:
        if f.nombre not in quiero:
            continue
        if not simular and _registro().get(f.nombre, {}).get("huella") == huella(f):
            sys.exit(f"{f.nombre}: las automáticas de esta compilación ya están en las hojas ({C.rel(REGISTRO)}). "
                     "Corre `mise run publicar` y vuelve a medir.")
        m, gm, hs = _medir_fuente(f)
        textura_png(M.Fuente(f.ruta), DEST / f"textura-{f.nombre}.png")
        aplicadas, no, cambios = _aplicar_estilo(K, f, hs, simular)
        excluidas = [h for h in hs if h["ops"] and excluido(f.nombre, h)]
        # medir otra vez con las automáticas puestas: lo que queda a mano ya cuenta con ellas
        despues = fuente_con_cambios(f, cambios, DEST / "tmp" / f"{C.PS_FAMILY}-{f.nombre}.otf")
        _, _, hs2 = _medir_fuente(QA.Fuente(despues))
        a_mano = [h for h in hs2 if not h["ops"]]
        # lo que no se aplicó va a la hoja a mano, salvo lo que choca con un retoque suyo: eso solo va al informe
        a_mano += [{**h, "nota": f"{h['nota']} (sin aplicar: {mot})"} for h, mot in no if not mot.startswith("retocado a mano")]
        muestra_png(f.nombre, f.ruta, despues, cambios, f, DEST / f"muestra-{f.nombre}.png")
        ronda = None
        if a_mano and not simular:
            maestro = None if f.nombre == (C.ESTILO_DIBUJO or f.nombre) else f.nombre
            notas = {}
            for h in a_mano:
                notas.setdefault(f.cmap[ord(h["glifo"])], {"notas": []})["notas"].append(h["nota"])
            siluetas = _siluetas(K, f, a_mano, cambios, maestro, m)
            ronda = K._ronda_nueva(f"gris-{f.nombre}-{fecha}-a-mano")
            K.generar(list(notas), ronda, notas, maestro, {"siluetas": siluetas} if siluetas else None)
            ronda = C.rel(K.CORRECCIONES / ronda)
        if not simular and aplicadas:
            reg = _registro()
            reg[f.nombre] = {"huella": huella(f), "fecha": fecha, "glifos": sorted({h["glifo"] for h, _ in aplicadas}, key=_orden)}
            REGISTRO.parent.mkdir(parents=True, exist_ok=True)
            REGISTRO.write_text(json.dumps(reg, ensure_ascii=False, indent=1), encoding="utf-8")
        res[f.nombre] = {"aplicadas": aplicadas, "no": no, "excluidas": excluidas, "a_mano": a_mano, "ronda": ronda}
        medidas[f.nombre] = {"antes": m, "gris": {k: v for k, v in gm.items() if k != "_refs"}}
        print(f"{f.nombre}: {len({h['glifo'] for h, _ in aplicadas})} glifos con automáticas "
              f"{'por aplicar' if simular else 'aplicadas'} · {len(no)} sin aplicar · {len(excluidas)} decisiones de diseño · "
              f"{len(a_mano)} a mano" + (f" → {ronda}" if ronda else ""))
    if not res:
        sys.exit(f"No encontré los estilos {', '.join(quiero)} en fonts/")
    (DEST / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
    (DEST / "informe.md").write_text(informe(res, fecha, simular), encoding="utf-8")
    print(f"Informe: {C.rel(DEST / 'informe.md')} · muestras: {C.rel(DEST)}/muestra-<estilo>.png")
    if not simular:
        print("Sigue: termina las hojas a mano en Affinity y `mise run propagar`; luego `mise run publicar` y `mise run gris`.")


if __name__ == "__main__":
    main()
