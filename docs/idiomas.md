# Todos los idiomas latinos

Con `IDIOMAS = True` en `proyecto.py` y un `proyecto/idiomas.py`, `mise run publicar` añade a cada
fuente las letras y marcas del resto de los idiomas de alfabeto latino: africanos, vietnamita, pinyin,
lenguas de América, sámi, azerí, transliteración del árabe y del sánscrito… Sin la opción nada cambia.

## Por etapas

Cada letra nueva se multiplica por todos los estilos, y hay que revisarla en todos. Por eso `IDIOMAS`
también acepta una cadena con los caracteres que entran:

1. **Lo que no pide dibujo:** letras con acento cuyas piezas ya existen (ō, ũ, ẽ, ŭ…).
2. **Un idioma a la vez:** sus letras base y marcas, revisadas en `hojas/idiomas/` antes de pasar al siguiente.
3. `IDIOMAS = True`: todo.

## De dónde sale cada cosa

| Qué | Quién lo hace |
| --- | --- |
| Letras base nuevas (ɓ ɛ ŋ ə ơ ʒ Ɣ…) | `proyecto/idiomas.py`: `formas(g, adv, pesar)` las arma con las piezas de **cada fuente**, ya corregidas |
| Lo que corriges a mano | `hojas/idiomas/<fuente>/`: manda sobre lo anterior |
| Marcas sueltas y sus anclas | `formas` da el dibujo y la clase (arriba, abajo, costado, fija); el pipeline pone las anclas |
| Letras con una o más marcas (ấ ṹ ḗ ǭ) | `scripts/idiomas.py`: todas las precompuestas de Unicode cuya base y marcas existan |
| Versalitas y kerning | Automáticos. `COMO` dice de qué letra hereda el kerning cada letra nueva |

Lo que la fuente ya tenía no se toca, salvo lo que `SUSTITUYE` nombre.

## Corregir a mano

1. `mise run idiomas-hojas` escribe `hojas/idiomas/<fuente>/` (las itálicas, ya inclinadas).
2. Corrige en Affinity y exporta el SVG sobre el mismo archivo.
3. `mise run publicar`. Si vuelves a generar las hojas, lo corregido se conserva.

## Criterios

- **Vietnamita:** con circunflejo, el agudo, el grave y el gancho van a la derecha; la tilde, encima.
  Con breve, todo va encima, metido en el cuenco.
- **Letras con gancho:** el gancho alto es el de la f; el bajo, la cola de la j.
- **Interlineado:** no cambia. Las mayúsculas con dos acentos pueden pedir más interlínea.
- **Peso de los archivos:** para la web conviene recortar la fuente a los idiomas del sitio.

## Comprobar

La cobertura se mide con los alfabetos de `gflanguages` (Google Fonts), no contando caracteres.
