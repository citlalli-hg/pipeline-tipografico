# Fuentes separadas e itálicas

## Una fuente por estilo

Con `SEPARADAS = True` en `proyecto.py`, cada estilo es una fuente propia, como en PT Serif: Regular 400, Italic, Bold 700 y Bold Italic. No hay pesos intermedios ni fuente variable.

| | Separadas | Interpoladas (por defecto) |
| --- | --- | --- |
| Dibujo | Cada estilo tiene sus hojas; se pueden añadir o quitar nodos | Todos los pesos comparten nodos |
| Kerning | `sources/kern.fea` y, por estilo, `sources/kern-<estilo>.fea` con los pares que cambian | Los mismos pares en todos |
| Pesos intermedios | No | Sí |
| Archivos | TTF, OTF y WOFF2 por estilo | Además, la variable |

`mise run publicar` compila según esa opción. `mise run publicar-hojas` pone al día las hojas; lo corregido a mano se conserva siempre.

## Itálica

`ITALICA = {"angulo": 10, "ancho": .95, "ancho_mayusculas": .97, "giradas": ("o", "e", "c"), "giro": 3}`. Pide `SEPARADAS`.

No es la recta inclinada:

1. `proyecto/italica.py` da las formas propias, sin inclinar, a partir de las letras rectas del mismo peso: «a» de un piso, «f» con cola, pies en curva.
2. `scripts/italica.py` estrecha, gira un poco las redondas para que no engorden en la diagonal e inclina.
3. Las hojas quedan en `hojas/familia/Italic/` y `hojas/familia/BoldItalic/`, ya inclinadas. Lo que se corrija ahí manda.

Flechas, signos matemáticos y figuras no se inclinan. Si la itálica no tiene kerning propio (`kern-Italic.fea`, `kern-BoldItalic.fea`), usa el de su recta.
