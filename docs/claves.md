# Hojas de glifos clave

Un estilo calculado no se corrige letra por letra. Se revisan a mano **16 glifos clave**, y el pipeline lleva cada corrección a las letras que comparten sus trazos.

`mise run publicar` crea y pone al día `hojas/claves/<Estilo>/` cada vez que genera la familia, para todo estilo que no tenga hojas completas:

- `K1-minusculas.svg`: n o a e g s t v
- `K2-mayusculas.svg`: H O E S R M 2 6

`proofs/claves.html` muestra cada clave en todos los pesos, uno junto a otro.

## Qué arrastra cada una

| Clave | Letras que la siguen |
| --- | --- |
| n | h m u r i l j |
| o | b c d p q þ ð ø đ º |
| a · e · t | æ ª · œ · f ł |
| v | w x y k z |
| H | I L U J N D Ð Þ Đ Ħ Ł |
| O | C G Q Ø |
| E | F T Z Æ Œ |
| R | P B K |
| S | $ |
| M | A V W X Y |
| 2 · 6 | 1 3 4 5 7 ? · 0 8 9 & |

La g y la s se corrigen solas. Las versalitas siguen a su mayúscula, y los acentos y ligaduras a su letra. `CLAVES` en `proyecto.py` cambia un grupo: `CLAVES = {"t": ""}`.

## Cómo se corrige

1. **File › Open** en Affinity sobre la hoja. Abajo de cada glifo, en rojo, dice cuánto miden su trazo grueso y su fino; si se apartan de lo que toca en ese peso, dice también cuánto toca. Es una guía, salvo con `REGLA_CLAVES` (abajo).
2. Corrige la forma. Aquí se pueden agregar o quitar nodos. No muevas los cuadros negros de las esquinas.
3. **File › Export › SVG** sobre el mismo archivo.
4. `mise run publicar`. Dice qué arrastró cada clave: `clave Black · v: grueso +2%, fino +30%, ancho +0% → w x y k z`.

**Orden:** primero la recta y después su itálica. La itálica sale de la recta ya corregida, así que muchas correcciones le llegan solas.

De cada corrección se miden tres cosas —trazo grueso, trazo fino y ancho— y eso es lo que pasa al grupo. Un detalle de forma (un remate, una gota) se queda en su letra. Si en una letra el cambio cerrara un hueco, esa letra no cambia.

**La regla va sobre la corrección** (`REGLA_CLAVES = True` en `proyecto.py`): si un trazo se aleja de lo que toca en ese peso más de 6 % en el grueso o 15 % en el fino, y queda más de 2 unidades peor que en la propuesta, vuelve a la medida de la propuesta. La forma se conserva. Vale también para las letras arrastradas; no para las compuestas (Æ, œ, þ, &…), donde los trazos se miden entre sí. El informe lo dice: `a la regla: fino 89 → 72`.

Lo corregido no se vuelve a generar. Para regresar un glifo a la propuesta: `mise run claves-soltar Black v H`. Para ver qué hay corregido: `mise run claves-estado`.

## Punto de partida

En los pesos que van más allá de lo dibujado (Black, Thin), prolongar el cambio nodo a nodo exagera las diferencias: una t engorda de más y una w de menos. Antes de hacer las hojas, `claves.equilibrar` lleva cada letra hacia el grueso y el fino que tocan en ese peso, con un tope de 12 % y 35 %.
