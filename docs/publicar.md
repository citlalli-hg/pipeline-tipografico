# Publicar: de la familia dibujada a los archivos que se entregan

```
pip install -r pipeline/requirements-publicar.txt     (una vez)
mise run publicar
```

→ `fonts/ttf/`, `fonts/otf/`, `fonts/webfonts/` y `fonts/variable/Familia[wght].ttf`, con todos los glifos en todos los pesos. Los UFO y el designspace de los que salen quedan en `sources/familia/`; se regeneran: la fuente de verdad sigue siendo `hojas/` y el `.sfd`.

## La licencia va primero

| Camino | Qué implica |
| --- | --- |
| **Libre (OFL)**: Google Fonts | Cualquiera la usa, la modifica y la incluye en productos; no se puede vender sola. Una versión publicada con OFL no se retira. Google pide que **toda** la familia, con sus estilos futuros, sea OFL, y que el repositorio sea público |
| **Comercial**: tienda propia, MyFonts, Fontspring… | Se vende por licencias (escritorio, web, app). MyFonts no acepta fuentes gratuitas o que se consigan gratis en otro lado |
| **Las dos** | Una familia básica libre y otra ampliada, con otro nombre, de pago. Lo que salga con OFL ya no cuenta como exclusivo |

En `proyecto.py`: `LICENCIA = "OFL"`, o el texto de la licencia comercial más `LICENCIA_URL`. Mientras sea `None`, los archivos salen sin licencia escrita: sirven para pruebas, no para publicar.

## Qué revisa cada librería

| Requisito | Google Fonts | MyFonts (Monotype) | Dónde se resuelve |
| --- | --- | --- | --- |
| Juego de caracteres | GF Latin Core (319) | ≈ 186 glifos con monedas; el mismo en toda la familia | `COMPOSITES` y `completar.py` |
| Formato | TTF; variable recomendada | OTF o TTF | `mise run publicar` |
| Contornos | Sin encimes en los estáticos | Sin encimes ni inversiones | fontmake |
| Métricas verticales | typo = hhea, lineGap 0, win = extremos, iguales en la familia | Consistentes | `METRICAS_LINEA` |
| Incrustación | fsType 0 | Según licencia | siempre 0 |
| Cifras | Proporcionales por defecto (recomendado) y `tnum` | — | `AVANCE_CIFRAS`; hay `tnum` y `pnum` |
| Copyright | `Copyright AÑO The FAMILIA Project Authors (URL del repo)` | A nombre de la fundición | `COPYRIGHT` |
| Nombre | Sin nombre ni siglas de quien firma, sin marcas registradas | No parecido a otro del catálogo | A mano: namecheck.fontdata.com, MyFonts, registro de marcas |
| Presentación | Issue «Submitting a new OFL Font» y firma del CLA | Solicitud de fundición y al menos 5 imágenes 2:1 | A mano |

## Comprobar

Font Bakery se instala aparte, con `pip install "fontbakery[googlefonts]"` en un entorno propio. Antes, la compuerta de microtipografía: `mise run micro-estricto` (→ [microtipografia.md](microtipografia.md)).

```
fontbakery check-googlefonts fonts/ttf/*.ttf
fontbakery check-googlefonts "fonts/variable/Familia[wght].ttf"
fontbakery check-universal fonts/otf/*.otf
```

Sin `FAIL` es la condición para enviar. Los avisos (`WARN`) se leen uno por uno: algunos son rasgos del dibujo.

Fuentes: [Google Fonts Guide](https://googlefonts.github.io/gf-guide/), [OFL FAQ](https://openfontlicense.org/ofl-faq/), Monotype Foundry Support. Consultadas en diciembre de 2026. No es asesoría legal.
