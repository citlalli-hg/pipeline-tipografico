# QA del gris

Una letra puede estar bien en sus líneas (base, altura de x, ascendente, descendente, mayúsculas) y aun así verse más alta, más ancha o más oscura que sus vecinas. Lo que falla entonces es una corrección óptica. Esta prueba mide esas correcciones glifo a glifo, propone cómo arreglar cada una y solo aplica lo que la diseñadora confirma en un documento de pruebas.

```
publicar  →  gris (mide y propone)  →  pruebas.md (la diseñadora marca [x])  →  gris-aplicar  →  publicar  →  gris
```

## Uso

| Tarea | Qué hace |
| --- | --- |
| `mise run gris` | Mide el estilo dibujado (`ESTILO_DIBUJO`); con nombres, esos estilos: `mise run gris -- Regular Bold`. Escribe `proofs/gris/`. |
| `mise run gris-aplicar` | Aplica lo marcado `[x]` en `proofs/gris/pruebas.md`. Con `-- --simular`, solo dice qué haría. |

Lee las fuentes compiladas de `fonts/`: corre antes `mise run publicar`.

En `proofs/gris/` quedan:

- `pruebas.md`: el **documento de pruebas**. Cada hallazgo trae su propuesta y una casilla. En VS Code, la vista previa (Ctrl+Shift+V) muestra las imágenes; las casillas se marcan cambiando `[ ]` por `[x]` en el texto.
- `img/<estilo>-<glifo>.png`: arriba, el glifo antes y después superpuestos (negro = igual, rojo = se añade, azul claro = se quita); abajo, la letra entre dos n (o dos H), antes y después.
- `textura-<estilo>.png`: cadenas nXn, oXo, HXH, OXO y una frase, desenfocadas. Las manchas y los huecos se ven sin leer.
- `informe.md` (tabla de hallazgos), `medidas.json` y `propuestas.json` (lo que `gris-aplicar` lee).

## Dos tipos de propuesta

**Automática.** La prueba dibuja la corrección. Son cambios pequeños que no tocan el carácter de la letra:

| Criterio | Qué mueve |
| --- | --- |
| Alturas | Estira la zona de arriba o de abajo de los contornos que llegan al extremo (se mueve todo el extremo y nada a más de 40 % de la altura). El punto de la i y la j no se mueve. |
| Astas | Mueve cada borde del asta la mitad de la diferencia. El eje del asta queda en su sitio; el espaciado se recalcula al publicar. |
| Curvas | Engrosa o adelgaza la panza desde dentro (mueve el blanco interior, no el contorno de fuera). |
| Filetes | Mueve el borde interior del filete. |
| Barras | Sube la barra de la H y los brazos de E y F. |
| Extremos | Añade nodos en los extremos horizontales y verticales de las curvas. La forma no cambia. |

Confirmada, `gris-aplicar` crea la ronda `correcciones/gris-<estilo>-<fecha>/` con el dibujo propuesto y la propaga en el acto a su hoja de origen: `hojas/semilla/` para el estilo dibujado y `hojas/familia/<estilo>/` para los demás maestros. Es el mismo mecanismo de [correcciones.md](correcciones.md), así que si la hoja cambió después de publicar, el glifo se detiene como conflicto y no se toca.

**A mano.** Hay casos en que un cambio automático decidiría por la diseñadora: anchos, contraformas, gris de letra, manchas en uniones y filetes de letras de un solo contorno (c, s, G). Para esos, la prueba da una recomendación con números. Confirmada, la nota va a la ronda abierta `gris-<estilo>-<fecha>-a-mano/`, generada **después** de aplicar las automáticas, para terminarla en Affinity y `mise run propagar`.

Nada se aplica sin casilla marcada. La imagen de cada glifo muestra todas sus automáticas juntas; si solo se marca una parte, se aplica solo esa.

Commits: los glifos que llegan por propuestas confirmadas van en un commit que empieza con «Gris:» y los nombra (p. ej. `Gris: n, m, h`). Lo que después se retoque en la ronda a mano empieza con «A mano:».

## Criterios y cómo se miden

Todas las medidas van en unidades de la fuente.

1. **Alturas por forma.** Cada letra tiene una forma arriba y abajo: plana, redonda o punta. La tabla `ARRIBA`/`ABAJO` en el script dice cuál. Las planas van en su línea (±2). Las redondas llevan el sobresalto de la o (o de la O en mayúsculas y cifras), ±3. Las puntas, por lo menos ese sobresalto. Si una letra que suele ser redonda está dibujada plana (tinta ancha en el extremo), no se compara: es decisión de diseño. Los vértices que pueden ir en punta o planos (M, N, W) no se comparan.
2. **Anchos** dentro de grupos de formas parecidas (n h u, b d p q, c e, v y, O Q): aviso desde 3 % de la mediana del grupo.
3. **Astas** contra el asta principal (la izquierda) de la n, o de la H: aviso desde 4 %. Se cortan a media altura de x, al 28 % de la de mayúsculas (debajo de las barras) o entre la altura de x y la ascendente.
4. **Curvas y filetes.** La panza más gruesa, a media altura, tiene que pesar entre 3 y 15 % más que el asta. El filete más fino de arriba y de abajo se compara con el de la o (o la O): aviso desde 15 %. La g no entra, porque a media altura no siempre se corta su panza. El filete de abajo de la g y la Q tampoco, porque lo cruzan su lazada y su cola.
5. **Centro óptico.** Las barras de H, E, F y la cintura de la B van por encima del centro geométrico de la altura de mayúsculas.
6. **Contraformas.** Área del blanco cerrado contra su grupo (b d p q, O Q): aviso desde 10 %.
7. **Gris y manchas.** En minúsculas, la tinta de cada letra en la banda de la x, respecto a la media, se compara con lo que esa misma letra tiene en las familias de referencia de [microtipografia.md](microtipografia.md): una v siempre es más clara que una n, y lo que importa es que lo sea como en las buenas fuentes. En mayúsculas no hay referencias: el aviso, desde 20 %, es orientativo. Además, entre dos n (o dos H) se desenfoca la imagen con un radio de 0,6 astas y se busca el pico de negro. Si pasa 10 % del de la media, hay una unión que acumula tinta.

Además, **extremos**: si los manejadores salen más de 5 unidades del dibujo, faltan nodos en los extremos. No se ve en la letra, pero sí en el hinting y al interpolar.

Los umbrales se cambian en `proyecto.py` con `GRIS`, solo los que cambian: `GRIS = {"asta": .05}`. Claves: `plana`, `redonda`, `ancho`, `asta`, `curva` (mínimo y máximo), `filete`, `contra`, `letra`, `tinta_may`, `mancha`, `extremos`.

## Orden de trabajo

1. `mise run publicar` y `mise run gris -- Regular Bold`.
2. Abrir `proofs/gris/pruebas.md`: primero la textura, después glifo por glifo. Marcar `[x]` lo que se acepta.
3. `mise run gris-aplicar -- --simular` para ver qué hará; luego `mise run gris-aplicar`.
4. Terminar en Affinity las rondas a mano y `mise run propagar`.
5. `mise run publicar` y otra vez `mise run gris`. Las automáticas de astas y curvas mueven el gris de la letra, así que las recomendaciones de gris se miran después de aplicarlas.

## Bibliografía

- Tobias Frere-Jones, *Typeface Mechanics 001* (sobresalto) y *002* (sobrepeso de curvas, uniones). Reeditados por Stockholms Typografiska Gille: [001](https://stockholmstypografiskagille.se/typonyheter/typeface-mechanics-001/), [002](https://stockholmstypografiskagille.se/typonyheter/typeface-mechanics-002/).
- Mark Jamra, *Proportion and Optical Image Support* y *Basic Character Spacing*, TypeCulture: [artículo 6](https://typeculture.com/wp-content/uploads/2016/02/tc_article_6.pdf), [artículo 20](https://typeculture.com/wp-content/uploads/2016/02/tc_article_20.pdf).
- Ralph Studer, [*Is What I See What I Get? Math and Optics in Type Design*](https://typographica.org/on-typography/is-what-i-see-what-i-get-math-and-optics-in-type-design), Typographica.
- *Design With FontForge*, [Trusting Your Eyes](https://yellowxz.gitbooks.io/designwithfontforge/content/en-US/Trusting_Your_Eyes.html).
- TypeType, [lección 7: glifos latinos básicos, altura, contraste y tamaños ópticos](https://typetype.org/blog/universitty-lesson-7-designing-basic-latin-characters-glyph-height-contrast-optical-sizes/).
- Stephen Lawrence, [*Fonts Look Bad at Size*](https://help.fontlab.com/fontlab/8/tutorials/calfonts/2.%20Honing/2d-1a%20Fonts%20Look%20Bad%20at%20Size), FontLab.
- Glyphs, [Spacing](https://glyphsapp.com/learn/spacing).
