# Página de muestra

`mise run muestra` crea `proofs/muestra.html`: un solo archivo, con las fuentes dentro, que se abre
sin conexión y se puede compartir. Sirve para cualquier proyecto, desde una fuente en construcción
(usa la de `mise run build`) hasta la familia completa (`fonts/webfonts/`).

- **Prueba:** la familia, un bloque de texto con cuerpo, medida, interlínea y justificado a elegir, una
  cascada de cuerpos y las letras que se confunden. Las secciones de versalitas, itálica, idiomas y
  símbolos aparecen solo si la fuente los cubre.
- **Glifos:** todos, por grupos, con buscador (carácter, código o nombre), selector de estilo y ficha
  con las líneas de la fuente. Los que salen con una función OpenType muestran cuál, y al final van las
  piezas sin carácter propio, dibujadas en el estilo regular.

La presentación y el texto se cambian en `brief/muestra.md`: el primer párrafo presenta la fuente y los
demás son el bloque de texto. La plantilla es `scripts/muestra.html`; un cambio ahí llega a todas.
