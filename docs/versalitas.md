# Versalitas

Mayúsculas a la altura de las minúsculas, para siglas, siglos, créditos y arranques de párrafo. Reducir la mayúscula no basta: el asta adelgaza con ella y la palabra se ve pálida.

## Medidas de referencia

Ocho familias serif publicadas con versalitas (Alegreya, Cormorant Garamond, EB Garamond, Literata, Playfair Display, Source Serif 4, Spectral y Vollkorn), en Regular:

| Medida | Rango |
| --- | --- |
| Altura respecto de la x | 1,09–1,24 (cinco de ocho, 1,09–1,14) |
| Asta respecto de la n | 1,02–1,07 |
| Asta respecto de la mayúscula | 0,93–1,00 |
| Ancho de la H respecto de la mayúscula reducida | 1,06–1,21 |

## Cómo se hacen

1. En `proyecto.py`: `VERSALITAS = {"alto": 565, "ancho": 1.08}`. `lados` (0,95) es el blanco lateral respecto del de la mayúscula.
2. `mise run versalitas-hojas` escribe `hojas/versalitas/`. Se corrigen y se exportan encima, como las semillas.
3. `mise run publicar` las añade a todos los pesos. Lo que no se corrija sale de la mayúscula.

Se dibujan una sola vez, en el estilo dibujado: aquí sí se pueden añadir o quitar nodos, porque los demás pesos parten de esta hoja.

El grosor de cada trazo sigue `CURVA` en `scripts/versalitas.py`: los remates y las astas delgadas suben y los finos de las redondas bajan, para que convivan con las minúsculas. `"gruesos": {"N": .86}` en `VERSALITAS` cambia el de una letra.

## Cómo se usan

- `smcp`: minúsculas → versalitas. En la web, `font-variant-caps: small-caps`.
- `c2sc`: mayúsculas, cifras, `?`, `!`, `¿`, `¡` y `&` → versalitas. Junto con `smcp`, todo en versalitas: `font-variant-caps: all-small-caps`.
