# Familia: de un estilo dibujado a varios pesos

Cómo pasar de una fuente de un solo peso a una familia (Regular, Medium, Bold…) **sin dibujar cada estilo desde cero** y sin que las letras pierdan su forma.

## Idea

Una familia no se hace engordando letras una por una. Se dibujan pocos **maestros** y los demás estilos se **interpolan** entre ellos:

| Pieza | Qué es | Quién lo hace |
| --- | --- | --- |
| Dibujo | El estilo que ya existe. Es un maestro | La diseñadora |
| Maestros extremos | El estilo más fino y el más grueso | El script propone; la diseñadora corrige |
| Estilos intermedios | Todo lo que cae entre dos maestros | Interpolación: no se dibujan |

Para interpolar, los maestros deben tener **los mismos contornos y nodos**. Por eso la propuesta mueve los nodos del dibujo y nunca agrega ni quita.

## 1. Medir: ¿qué peso es el dibujo?

```
mise run familia-medir
```

El nombre del peso no se elige a ojo. Se mide el asta de la n respecto a la altura de x y se compara con familias serif de texto publicadas:

| Peso | Asta de la n / altura de x | Con altura de x 500 |
| --- | --- | --- |
| Regular (400) | 17–19 % | 85–95 |
| Medium (500) | 20–22 % | 100–110 |
| SemiBold (600) | 22–27 % | 110–135 |
| Bold (700) | 26–33 % | 130–165 |

Medido en diciembre de 2026 en Crimson Pro, EB Garamond, Libre Baskerville, Literata, Lora, Merriweather, Newsreader, PT Serif y Source Serif 4. Es una referencia para serif de texto; una display puede salirse a propósito.

Con `CLASE = "sans"` en `proyecto.py` se compara con sans humanistas de texto, que llevan el asta más fina: sin remates, pero con horizontales gruesas, dan el mismo gris con menos.

| Peso | Asta de la n / altura de x | Con altura de x 500 |
| --- | --- | --- |
| Regular (400) | 15–18 % | 75–90 |
| Medium (500) | 18–21 % | 90–105 |
| SemiBold (600) | 21–25 % | 105–125 |
| Bold (700) | 24–30 % | 120–150 |

Medido en enero de 2027 en Alegreya Sans, Cabin, Fira Sans, Hind, Lato, Noto Sans, Open Sans, PT Sans y Source Sans 3. La SemiBold no se midió: es el intervalo entre Medium y Bold. Fira Sans Medium (24 %) queda fuera del rango a propósito: es casi una SemiBold.

## 2. Definir los estilos en `proyecto.py`

```python
ESTILOS = {
    "Regular": {"wght": 400, "asta": 88},
    "Medium": {"wght": 500, "asta": 104},
    "Bold": {"wght": 700, "asta": 144, "ancho": 1.07},
}
ESTILO_DIBUJO = "Medium"
```

- `asta`: grosor del asta de la n, en unidades. El más bajo y el más alto son los maestros extremos.
- `wght`: valor en el eje de peso (CSS, menús de las apps).
- `ancho` (opcional): ensancha el maestro para que no se cierren las contraformas. En una Bold, 1,05–1,08.
- `lados` (opcional): por cuánto se multiplican los lados del maestro. Sin él, siguen a la contraforma de la n. Las Bold publicadas van más juntas de lo que da esa regla: 0,5–0,6 si el dibujo es una Regular abierta. El gris se comprueba con `mise run micro-medir`.
- `ESTILO_DIBUJO`: cuál es el que está dibujado. Puede estar en medio o en un extremo.

Para que Bold se distinga de Regular en texto, su asta debe ser ≈ 1,5 veces o más la de Regular.

## 3. Proponer y corregir los maestros

```
mise run familia-maestros
```

→ `hojas/familia/<Estilo>/S01-controles.svg`… con cada maestro extremo. Son hojas como las semillas: **File › Open** en Affinity, corregir, **File › Export › SVG** encima del mismo archivo.

- **Mueve nodos; no los agregues ni los quites.** Si cambia el número de nodos, ese glifo ya no interpola: `construir` avisa y usa la propuesta.
- Si una hoja ya existe, no se regenera (`-- --forzar` la reemplaza y pierde sus correcciones).
- `-- --notas notas.json` añade avisos en rojo por glifo (el mismo formato de `mise run correcciones`; no se importan).
- Si el dibujo cambia, regenera los maestros antes de corregirlos: la corrección va al final.

Cómo se calcula la propuesta:

| Regla | Efecto |
| --- | --- |
| Se mide el grosor local de cada trazo | Las astas cambian enteras y los trazos finos, menos: el contraste no se dispara |
| `FILETE_MIN` (30) | Al aligerar, ningún filete baja de ahí |
| Los bordes sobre una línea de altura no se mueven | Se conservan altura de x, mayúsculas, ascendentes, base y sobresaltos |
| `ARRASTRE_REMATE` (0,85) | La punta del remate acompaña al asta |
| Uniones de arco y asta (n, h, m, b, u…) | Si el arco queda más fino de lo que le toca, la unión se desliza por el asta: no se cierra en un pelo |
| Terminales (z, s, E, T…) | El extremo conserva su largo y el costado se mueve entero: no se afilan |
| Los puntos (i, j) crecen desde su centro | Siguen redondos |
| Los lados siguen a la contraforma de la n | La Bold va más junta; la Light, más abierta |

**Contraformas inclinadas.** Si una panza tiene el eje mucho más inclinado que las demás redondas (la a, por ejemplo), en el peso negro es un rasgo y en el ligero salta: el hueco crece y ya no lo contiene la masa. La propuesta no lo corrige; se endereza a mano en el maestro ligero, con los mismos nodos, y los estilos intermedios lo heredan en parte.

Qué revisar a mano en una propuesta: uniones de arcos y astas, contraformas pequeñas (a, e, g), cruces de x, w y M, vértices de v y A, terminales, y remates que se acercan entre sí (m, x, M).

## 4. Construir

```
mise run familia
```

→ `proofs/familia/`: un OTF por estilo, la **fuente variable** (`Familia[wght].ttf`) y `familia.md` con las medidas y los avisos. El kerning sale de `sources/kern.fea` y es el mismo en todos los pesos; los pares críticos se revisan aparte en cada extremo.

## Qué sigue sin cubrir

- **Itálica**: es otro dibujo, no una inclinación.
- **Condensada**: necesita otro eje (`wdth`) y sus propios maestros.
- Kerning por maestro.

## Más pesos sin dibujarlos todos (fuentes separadas)

Con `SEPARADAS = True`, cada estilo de `ESTILOS` es una fuente y puede decir de cuál sale con `desde`:

| `desde` | Qué hace | Cuándo |
| --- | --- | --- |
| (nada) | Engrosa o aligera el estilo dibujado, midiendo cada trazo | Un peso cercano, o el segundo maestro |
| `"Bold"` | Lo mismo, partiendo de otro estilo ya corregido | |
| `("Regular", "Bold")` | Sigue el cambio entre los dos, nodo a nodo: en medio interpola (contornos, lados y kerning) y más allá lo prolonga | Medium, SemiBold y Black. Conserva lo corregido a mano |

`cifras` cambia el avance tabular de ese peso. `aire` abre la letra: suma esas unidades a cada lado de letras,
versalitas y puntuación, en la recta y en su itálica, sin cambiar el dibujo, el kerning ni las cifras. Un estilo con hojas en `hojas/familia/<Estilo>/` manda sobre
todo lo anterior: basta dibujar ahí las letras que no convenzan. Los pesos extremos son los que más lo piden.

### Mover el dibujo a otro peso

Si al medir resulta que el dibujo pesa como una Medium, no hace falta redibujar: cambia su nombre y la Regular se calcula.

1. En `proyecto.py`: `ESTILO_DIBUJO` y `STYLE` en `"Medium"`, su `asta` en `ESTILOS`, y la Regular con `"desde": ("Medium", "Light")`. En los demás `desde` y en `GRIS_EXCLUIR`, el nombre nuevo.
2. Las hojas de la itálica dibujada pasan de `hojas/familia/Italic/` a `hojas/familia/MediumItalic/`. En `correcciones/gris-aplicadas.json`, la clave del estilo.
3. `mise run publicar`. Los glifos de la Medium deben salir iguales a los de la Regular anterior.

Sin hojas completas, cada estilo se revisa con 16 glifos clave que arrastran a los demás: [claves.md](claves.md).

## Un dibujo por peso (fuentes paramétricas)

Si el proyecto tiene `proyecto/pesos.py`, cada peso sale de su propio dibujo en lugar de engrosar el de otro. El archivo define una función:

```python
def dibujo(estilo, datos):      # datos: lo que ESTILOS dice de ese estilo
    return {"n": contornos, "o": contornos, "a.sc": contornos}
```

- Sirve para todos los glifos o solo para algunos; los que falten siguen el camino de siempre.
- **Lo corregido a mano manda.** Las hojas de un maestro se comparan con su propuesta, por área. Un glifo corregido en el estilo dibujado, o en el maestro del que sale un peso, deja de tomarse de `pesos.py` en los pesos que dependen de él: se interpola o se engrosa desde tu corrección. Sus versalitas también.
- **Recoger una corrección.** Cuando lo corregido se lleva también a `pesos.py`, `python pipeline/scripts/16_publicar.py recoger Regular Bold` lo anota en `proyecto/recogidas.json`. Desde ahí los demás pesos salen del dibujo, con la corrección dentro, aunque las dos hojas tengan distinto número de nodos. La hoja sigue mandando en su propio peso, y si se vuelve a corregir, vuelve a mandar en todos.
- Sin el archivo, nada cambia.
