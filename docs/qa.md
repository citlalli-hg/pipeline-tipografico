# QA de lanzamiento

La última compuerta antes de publicar. Trata la familia como un producto que sale a producción: se corrige sola en lo que es seguro, se prueba en uso y se revisa el código que la genera.

```
publicar  →  lanzamiento  →  revisión del código  →  publicar la versión
(pulido)     (seis bloques)   (DeepSeek y Claude)      (la decide la diseñadora)
```

## 1. Correcciones automáticas

`mise run publicar` pule cada estilo que **no** está dibujado a mano comparándolo con el que sí (`scripts/pulir.py`). Al terminar dice qué tocó:

| Nota | Qué hizo |
| --- | --- |
| unión limpia | quitó huecos y astillas donde se juntan las piezas |
| piezas separadas | apartó partes que se pegaron al engrosar (“ ő ™ ≤) |
| trazo cruzado · remate | devolvió su forma a un remate que se dio vuelta o perdió su grueso |
| punto redondo | rehízo como círculo el punto de i, j, ¿ |
| aire entre remates | separó los pies de n, h, m en los pesos altos |
| ensanchada · menos peso para no cerrarse | conservó una contraforma que se cerraba |

En todos los estilos, también en los dibujados, quita los nodos que sobran: los encimados, los que están en medio de una recta y las púas. El dibujo se mueve menos de una unidad y **las hojas no se tocan**.

Una reparación solo se acepta si es un retoque. Si el glifo cambiaría mucho, se deja como está y aparece en el informe.

## 2. Pruebas

`mise run lanzamiento` lee las fuentes ya compiladas y escribe `proofs/lanzamiento.md` y `proofs/lanzamiento.html`, con los textos de todos los idiomas para verlos en cada estilo.

- **Glifos**: trazos cerrados, sin nodos de más, sin astillas ni trazos encimados, misma construcción en todos los pesos y peso siempre creciente.
- **Reproducibilidad**: cada estilo en OTF, TTF y WOFF2 con el mismo juego y los mismos avances; filtro OTS de Chrome y Firefox; misma línea en Mac, Windows y web; nombres que Office y Mac agrupan bien; permiso de incrustación, PANOSE y hinting.
- **Coherencia**: las medidas del brief (`BRIEF` en `proyecto.py`), alturas estables, pesos que se distinguen e itálica verdadera.
- **Accesibilidad**: altura de x, letras que se confunden (I l 1, O 0, rn m), trazo fino a 10 pt, contraformas abiertas, cifras para tablas y espaciado de texto WCAG 1.4.12.
- **Idiomas y uso**: una frase real por idioma y textos de producto (precios, fechas, correo, contraseñas), en minúsculas, mayúsculas y versalitas; ninguna letra encimada, ningún acento recortado, acentos sueltos y formas locales.
- **Entrega**: peso en la web, versión, licencia y estilos que aún no se revisan a mano.

Cada prueba termina en **OK**, **REVISAR** (lo decide la diseñadora) o **BLOQUEA** (no se publica). `mise run lanzamiento-estricto` termina con error si algo bloquea; lo usa GitHub Actions.

Una prueba automática no sustituye instalar la fuente: antes de la 1.000, abre un documento en Word (Windows y Mac) y la muestra en el teléfono.

### Medidas del brief

```python
BRIEF = [  # (nombre, medida, letra, mínimo, máximo[, dónde])
    ("Altura de x", "alto", "x", 495, 505),
    ("Asta de caja baja", "asta", "n", 100, 106, 200),
]
```

Medidas: `alto`, `fondo`, `ancho`, `asta` y `asta-salida` (a la altura «dónde»), `filete`, `contraste`, `punto` y `angulo` (itálicas).

## 3. Revisión del código

Se hace **una sola vez, al final**: cuando `mise run lanzamiento` ya no tiene nada en BLOQUEA y antes de publicar la versión. Los pull requests del día a día no pasan por DeepSeek (decisión de Citlalli, 02-01-2027).

1. **DeepSeek**: en `pipeline-tipografico`, **Actions › Revisión de DeepSeek › Run workflow**, con la fuente y la versión que se lanza. Revisa el código que cambió desde la última revisión (la primera vez, todo) y deja el resultado en un issue. Una etiqueta `revision-ia-…` marca hasta dónde llegó. Si falta la clave o queda algo sin revisar, termina en rojo, sin issue ni etiqueta; el detalle sale en el resumen de la corrida.
2. **Claude** comprueba cada observación antes de aplicarla y deja escrito en el issue cuáles se aplicaron, cuáles no y por qué. Las correcciones van por rama y PR; después se repite `mise run lanzamiento`.

Necesita el secreto `DEEPSEEK_API_KEY` del repositorio (**Settings › Secrets and variables › Actions**). DeepSeek solo recibe el código del pipeline: ni fuentes, ni hojas, ni datos de clientes.

Ninguna de las dos lanza nada: la versión la decide la diseñadora.
