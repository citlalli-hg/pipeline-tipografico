# QA del gris

Una letra puede estar bien en sus líneas (base, altura de x, ascendente, descendente, mayúsculas) y aun así verse más alta, más ancha o más oscura que sus vecinas. Lo que falla entonces es una corrección óptica. Esta prueba mide esas correcciones glifo a glifo. Aplica sola las que son geometría pequeña y deja a la diseñadora una hoja con las que piden su ojo.

```
publicar  →  gris (aplica las automáticas, deja la hoja a mano)  →  Affinity + propagar  →  publicar  →  gris
```

## Uso

| Tarea | Qué hace |
| --- | --- |
| `mise run gris` | Mide el estilo dibujado (`ESTILO_DIBUJO`); con nombres, esos estilos: `mise run gris -- Regular Bold`. Aplica las automáticas, crea la ronda a mano y escribe `proofs/gris/`. |
| `mise run gris-simular` | Lo mismo sin tocar hojas ni crear rondas: informe y muestra de lo que haría. |

Lee las fuentes compiladas de `fonts/otf`: corre antes `mise run publicar`. Hasta que se vuelva a publicar, no aplica dos veces. Para eso guarda la huella de la compilación en `correcciones/gris-aplicadas.json`, que va en git y así vale en los dos equipos.

En `proofs/gris/` quedan:

- `informe.md`: lo aplicado (glifo, criterio, cambio, hoja), lo que no se pudo aplicar, las decisiones de diseño y lo que queda a mano.
- `muestra-<estilo>.png`: el mismo texto antes y después de las automáticas. Debajo, cada glifo cambiado superpuesto: negro = igual, rojo = se añadió, azul claro = se quitó.
- `textura-<estilo>.png`: cadenas nXn, oXo, HXH, OXO y una frase, desenfocadas. Las manchas y los huecos se ven sin leer.
- `medidas.json`.

## Qué se aplica solo y qué queda a mano

**Automáticas.** Son cambios pequeños que no tocan el carácter de la letra. Se escriben directo en la hoja de origen: `hojas/semilla/` para el estilo dibujado y `hojas/familia/<estilo>/` para los demás maestros. Se comprueba cada una al releer la hoja. Si la hoja no coincide con la fuente compilada (se dibujó después de publicar), el glifo no se toca y pasa a la hoja a mano.

| Criterio | Qué mueve |
| --- | --- |
| Alturas | Estira la zona de arriba o de abajo de los contornos que llegan al extremo (se mueve todo el extremo y nada a más de 40 % de la altura). El punto de la i y la j no se mueve. |
| Astas | Mueve cada borde del asta la mitad de la diferencia. El eje del asta queda en su sitio; el espaciado se recalcula al publicar. |
| Curvas | Engrosa o adelgaza la panza desde dentro (mueve el blanco interior, no el contorno de fuera). |
| Filetes | Mueve el borde interior del filete. |
| Barras | Sube la barra de la H y los brazos de E y F. |
| Extremos | Añade nodos en los extremos horizontales y verticales de las curvas. La forma no cambia. |

**A mano.** Anchos, contraformas, gris de letra, manchas en uniones y filetes de letras de un solo contorno (c, s, G): ahí un cambio automático decidiría por la diseñadora. Después de aplicar las automáticas, la prueba mide otra vez sobre una copia de la fuente con los cambios puestos. Lo que sigue fuera de rango va a la ronda abierta `correcciones/gris-<estilo>-<fecha>-a-mano/`. En su hoja (`C01-correcciones.svg`), cada glifo lleva una nota y la silueta sugerida en rojo, sin relleno: más o menos grosor para el gris, el cruce abierto para una mancha, el filete o el blanco interior corregidos en su sitio. La silueta orienta; el dibujo lo hace la diseñadora encima, y al propagar se ignora. Se termina en Affinity (File › Open y File › Export › SVG sobre el mismo archivo) y se pasa con `mise run propagar`.

**Lo corregido a mano manda.** Si una ronda a mano ya se propagó después de la última pasada automática de un estilo, sus glifos no reciben automáticas. La única excepción son los nodos en los extremos, que no cambian la forma. Esas automáticas saltadas quedan solo en el informe («Sin aplicar»), no en la hoja a mano, para no pedir que se deshaga un retoque. Las recomendaciones a mano de esos glifos (gris, manchas, contraformas) sí siguen en la hoja. Así una pasada automática no deshace un retoque que se hizo a propósito, como un asta adelgazada para abrir una unión.

**Decisiones de diseño.** Una propuesta que no se quiere nunca se anota en `proyecto.py` y en la bitácora:

```python
GRIS_EXCLUIR = {
    "Regular": ["b:filete-arriba", "c:altura-arriba"],
    "Bold": ["F:asta"],
    "*": [],                      # para todos los estilos
}
```

Se compara por prefijo con la clave de cada propuesta, `<glifo>:<criterio>[-<detalle>]`. Por ejemplo, `F:asta` deja fuera todas las astas de la F y `b:filete-arriba` solo el filete de arriba de la b. Detalles posibles: `altura-arriba`, `altura-abajo`, `asta-izquierda`, `asta-central`, `asta-derecha`, `filete-arriba`, `filete-abajo`.

Commits: los cambios de la prueba van en un commit que empieza con «Gris:» y nombra los glifos (p. ej. `Gris: n, m, h`). Lo que después se retoque en la ronda a mano empieza con «A mano:».

## Criterios y cómo se miden

Todas las medidas van en unidades de la fuente.

1. **Alturas por forma.** Cada letra tiene una forma arriba y abajo: plana, redonda o punta. La tabla `ARRIBA`/`ABAJO` en el script dice cuál. Las planas van en su línea (±2). Las redondas llevan el sobresalto de `proyecto.py` (`OVERSHOOT`, y `OVERSHOOT_MAY` en mayúsculas y cifras), ±3, y la o y la O también se miden contra él. Si no está definido, se toma el de la o y la O. Las puntas, por lo menos ese sobresalto. Si una letra que suele ser redonda está dibujada plana (tinta ancha en el extremo), no se compara: es decisión de diseño. Los vértices que pueden ir en punta o planos (M, N, W) no se comparan.
2. **Anchos** dentro de grupos de formas parecidas (n h u, b d p q, c e, v y, O Q): aviso desde 3 % de la mediana del grupo.
3. **Astas** contra el asta principal (la izquierda) de la n, o de la H: aviso desde 4 %. Se cortan a media altura de x, al 28 % de la de mayúsculas (debajo de las barras) o entre la altura de x y la ascendente.
4. **Curvas y filetes.** La panza más gruesa, a media altura, tiene que pesar entre 3 y 15 % más que el asta. El filete más fino de arriba y de abajo se compara con el de la o (o la O): aviso desde 15 %. La g no entra, porque a media altura no siempre se corta su panza. El filete de abajo de la g, la G y la Q tampoco, porque lo cruzan su lazada, su espolón y su cola.
5. **Centro óptico.** Las barras de H, E, F y la cintura de la B van por encima del centro geométrico de la altura de mayúsculas.
6. **Contraformas.** Área del blanco cerrado contra su grupo (b d p q, O Q): aviso desde 10 %.
7. **Gris y manchas.** En minúsculas, la tinta de cada letra en la banda de la x, respecto a la media, se compara con lo que esa misma letra tiene en las familias de referencia de [microtipografia.md](microtipografia.md): una v siempre es más clara que una n, y lo que importa es que lo sea como en las buenas fuentes. En mayúsculas no hay referencias: el aviso, desde 20 %, es orientativo. Además, entre dos n (o dos H) se desenfoca la imagen con un radio de 0,6 astas y se busca el pico de negro. Si pasa 10 % del de la media, hay una unión que acumula tinta.

Además, **extremos**: si los manejadores salen más de 5 unidades del dibujo, faltan nodos en los extremos. No se ve en la letra, pero sí en el hinting y al interpolar.

Los umbrales se cambian en `proyecto.py` con `GRIS`, solo los que cambian: `GRIS = {"asta": .05}`. Claves: `plana`, `redonda`, `ancho`, `asta`, `curva` (mínimo y máximo), `filete`, `contra`, `letra`, `tinta_may`, `mancha`, `extremos`.

## Orden de trabajo

1. `mise run publicar` y `mise run gris -- Regular Bold`.
2. Mirar `proofs/gris/muestra-<estilo>.png`. Si una automática no convence, revertir ese glifo en su hoja con git, anotarlo en `GRIS_EXCLUIR` y en la bitácora.
3. Terminar en Affinity la hoja de cada ronda `-a-mano` y `mise run propagar`.
4. `mise run publicar` y otra vez `mise run gris`. Las automáticas de astas y curvas mueven el gris de la letra: la hoja a mano ya lo toma en cuenta, porque se mide con ellas puestas.

## Bibliografía

- Tobias Frere-Jones, *Typeface Mechanics 001* (sobresalto) y *002* (sobrepeso de curvas, uniones). Reeditados por Stockholms Typografiska Gille: [001](https://stockholmstypografiskagille.se/typonyheter/typeface-mechanics-001/), [002](https://stockholmstypografiskagille.se/typonyheter/typeface-mechanics-002/).
- Mark Jamra, *Proportion and Optical Image Support* y *Basic Character Spacing*, TypeCulture: [artículo 6](https://typeculture.com/wp-content/uploads/2016/02/tc_article_6.pdf), [artículo 20](https://typeculture.com/wp-content/uploads/2016/02/tc_article_20.pdf).
- Ralph Studer, [*Is What I See What I Get? Math and Optics in Type Design*](https://typographica.org/on-typography/is-what-i-see-what-i-get-math-and-optics-in-type-design), Typographica.
- *Design With FontForge*, [Trusting Your Eyes](https://yellowxz.gitbooks.io/designwithfontforge/content/en-US/Trusting_Your_Eyes.html).
- TypeType, [lección 7: glifos latinos básicos, altura, contraste y tamaños ópticos](https://typetype.org/blog/universitty-lesson-7-designing-basic-latin-characters-glyph-height-contrast-optical-sizes/).
- Stephen Lawrence, [*Fonts Look Bad at Size*](https://help.fontlab.com/fontlab/8/tutorials/calfonts/2.%20Honing/2d-1a%20Fonts%20Look%20Bad%20at%20Size), FontLab.
- Glyphs, [Spacing](https://glyphsapp.com/learn/spacing).
