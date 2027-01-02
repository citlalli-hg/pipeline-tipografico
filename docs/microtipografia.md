# Microtipografía: la última compuerta antes de lanzar

Las etapas anteriores revisan cada letra. Esta revisa lo que pasa cuando las letras forman **bloques de texto**, en papel y en pantalla. No dibuja ni cambia glifos: mide, compara y dice dónde corregir.

```
mise run publicar          (compila la familia)
mise run micro             → proofs/microtipografia/
```

| Archivo | Para qué |
| --- | --- |
| `informe.md` | Resultado de cada prueba por estilo: **OK**, **REVISAR** o **FALLA** |
| `impresion.pdf` | Tamaño carta. Imprimir al 100 % (sin «ajustar a la página») y leer |
| `pantalla.html` | Abrir en el navegador, en los equipos reales: cuerpo, medida, interlínea, fondo oscuro, justificado |
| `espaciado.md` | Propuesta de lados para emparejar los blancos |

## Orden de trabajo

1. **Espaciado.** `mise run micro-espaciado` propone `AJUSTE_LADOS`; se copia en `proyecto.py`, se compila y se vuelve a medir. Los pares con kerning se recalculan, porque sus lados cambiaron.
2. **Gris.** Las letras fuera de gris van a una ronda de corrección a mano (`mise run correcciones`), con la medida que les falta o les sobra.
3. **Bloque.** Se revisa el justificado y se anota desde qué medida funciona.
4. **Leer.** Impreso a 9, 10 y 11 pt, y en pantalla en dos equipos distintos. Ninguna medida sustituye esta lectura.
5. **Compuerta.** Con `mise run micro-estricto`, una FALLA detiene el lanzamiento. Un REVISAR se corrige o se acepta por escrito en `brief/bitacora.md`.

## Qué se mide

| Prueba | Cómo | Se compara con | Fundamento |
| --- | --- | --- | --- |
| Gris medio y por letra | Tinta en la banda de la altura de x ÷ avance | Nueve familias | Color tipográfico: Tracy, Hochuli, Unger |
| Blanco entre letras | Hueco medio de cada par con kerning, contando hasta 0,18 de la altura de x dentro de las letras abiertas | Nueve familias | Tracy; Slattery y Rayner (2013) |
| Contraforma ÷ hueco | Interior de la n contra el blanco entre dos n | Nueve familias | Smeijers, Tracy |
| Efecto de rayas | Primer pico de la autocorrelación horizontal, con altura de x de 27 px | Nueve familias | Wilkins et al. (2007, 2020): a mayor pico, lectura más lenta |
| Espacio de palabra | En em y en relación con el hueco entre letras | 1/6–1/3 de em, óptimo 1/4 | Bringhurst; de Buen; Slattery, Yates y Angele (2016) |
| Justificado | Composición de párrafo completo con guiones, de 40 a 75 caracteres, español e inglés | Nueve familias; espacios de 80–133 % | Knuth y Plass (1981); Hàn Thế Thành (2000) |
| Con letras ±2 % | Igual, dejando que interletra y escala absorban hasta 2 % | ≤ 5 % de renglones fuera | Bringhurst (hasta 3 % de interletra y 2 % de escala); Thành |
| Ríos y guiones | Espacios encadenados en 4 renglones; guiones seguidos | ≤ 5 por 100; ≤ 2 | Thành; de Buen |
| Interlínea | Acento de mayúscula contra descendente | Sin choques | Chung (2004): mejora hasta 1,25–1,5 |
| Cuerpo mínimo impreso | Altura de x de 0,2° a 40 cm (1,4 mm) y filete de 0,25 pt | ≤ 9 pt | Legge y Bigelow (2011) |
| Filete en pantalla | Tinta de la barra de la e al cuerpo de lectura | Nueve familias | Beier; Minakata y Beier (2022) |
| Letras que se confunden | Parecido entre I l 1, rn m, c e, O 0… | El máximo de las nueve | Beier y Larson (2010) |

El 0,25 pt del filete es una regla de taller, no un dato de estudio: confírmalo con la imprenta. Todos los umbrales están en `MICRO`, en `config.py`; `proyecto.py` puede cambiar solo los que necesite: `MICRO = {"cuerpo_pt": 8}`.

## Con qué se compara

Crimson Pro, EB Garamond, Libre Baskerville, Literata, Lora, Merriweather, Newsreader, PT Serif y Source Serif 4, en 400, 500 y 700, medidas en diciembre de 2026 (`scripts/referencias_micro.json`). Son **serif de texto**: salir de su rango no es un error, es una pregunta.

Con `CLASE = "sans"` en `proyecto.py` la comparación, también la de la QA del gris, usa nueve **sans humanistas de texto**: Alegreya Sans, Cabin, Fira Sans, Hind, Lato, Noto Sans, Open Sans, PT Sans y Source Sans 3, medidas en enero de 2027 (`scripts/referencias_micro_sans.json`).

Para una display, o para volver a medir las de la clase del proyecto:

```
python pipeline/scripts/17_microtipografia.py referencias CARPETA
```

El propio texto de prueba puede cambiarse con `brief/texto-es.txt` y `brief/texto-en.txt`.

## Lo que la investigación no resuelve

- **Justificar o no:** la mayoría de los estudios no encuentra diferencia de velocidad; perjudica a lectores con dificultades en renglones cortos. Por eso aquí se decide por calidad del bloque, no por regla.
- **Contraste entre trazos:** Minakata y Beier (2022) encontraron que el contraste bajo permite leer a menor tamaño, pero en su prueba de sensibilidad las serif fueron mejor con contraste alto. En lectores con baja visión (2023), las serif con trazo uniforme dieron el mejor resultado.
- **Rayas:** los remates suben el pico en casi cualquier serif. Se compara entre serif, no contra una sans.
- **Más interletra** no siempre ayuda: la que perjudica con claridad es la cerrada.

## Bibliografía

Consultada para esta etapa (diciembre de 2026):

- Wilkins, A. et al. (2007). [*Stripes within words affect reading*](https://visualstress.info/2007-177.pdf). Perception 36.
- Wilkins, A. et al. (2020). [*The Influence of Typography on Algorithms that Predict the Speed and Comfort of Reading*](https://pmc.ncbi.nlm.nih.gov/articles/PMC7175152/). Vision 4.
- Legge, G. y Bigelow, C. (2011). [*Does print size matter for reading?*](https://pmc.ncbi.nlm.nih.gov/articles/PMC3428264). Journal of Vision 11.
- Minakata, K. y Beier, S. (2022). [*The dispute about sans serif versus serif fonts*](https://adk.elsevierpure.com/files/66012108/2022MinakataBeierStrokeSerifNormalVision.pdf). Acta Psychologica 228.
- Minakata, K. et al. (2023). [*The effect of serifs and stroke contrast on low vision reading*](https://doi.org/10.1016/j.actpsy.2022.103810). Acta Psychologica 232.
- Dyson, M. [*Legibility*, cap. 6](https://legible-typography.com/en/6-overview-of-research-typography): resume a Tinker, Chung, Slattery, Perea y otros sobre medida, interlínea y espaciado.
- Beier, S. et al. (2022). [*Readability Research: An Interdisciplinary Approach*](https://arxiv.org/pdf/2107.09615).
- Hàn Thế Thành (2000). *Micro-typographic extensions to the TeX typesetting system*. Masaryk University.
- W3C. [*WCAG 2.2, 1.4.12 Text Spacing*](https://www.w3.org/WAI/WCAG22/Understanding/text-spacing.html).
- De Buen, J. *Manual de diseño editorial*: medida del renglón y espacio entre palabras en español.

De consulta en papel; aquí se citan por sus reglas conocidas, sin copia revisada: Bringhurst, *Los elementos del estilo tipográfico*; Hochuli, *El detalle en la tipografía*; Knuth y Plass, *Breaking Paragraphs into Lines* (1981); Tracy, *Letters of Credit*; Smeijers, *Counterpunch*.
