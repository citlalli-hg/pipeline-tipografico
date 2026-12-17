# Hojas de corrección

Para corregir glifos a mano **sin tocar las hojas semilla**. Las semillas (`hojas/semilla/`) siguen siendo la única fuente: la hoja de corrección es una copia de trabajo con solo los glifos pendientes, sus guías y notas. Al terminar, `propagar` copia a las semillas únicamente los glifos que cambiaste.

Así las correcciones automáticas (que se aplican a las semillas) y las correcciones a mano (que se hacen en `correcciones/`) nunca se pisan.

## Ciclo

1. **Pruebas** → lista de pendientes (`proofs/pendientes.md`).
2. **Generar la ronda** con los glifos que se corrigen a mano:
   ```
   mise run correcciones a t f r
   mise run correcciones a t f r -- --notas notas.json --ronda 2026-12-16
   ```
   → `correcciones/<ronda>/C01-correcciones.svg` y su `manifiesto.json`. Sin `--ronda`, la carpeta lleva la fecha del día.
3. **Corregir en Affinity**: **File › Open** → `C01-correcciones.svg`. Corrige dentro de cada celda y exporta encima con **File › Export** → **SVG** (mismo nombre). Mismas reglas que las hojas de familia: no muevas las marcas de registro, dibuja con relleno.
4. **Commit** con «A mano:» y los glifos (`A mano: a, t, f, r`).
5. **Propagar** a las semillas:
   ```
   mise run propagar -- --simular     # solo informa
   mise run propagar
   ```
   → copia cada glifo que cambió a su celda en `hojas/semilla/` (o `hojas/`), conservando la escala y las transformaciones con que Affinity exportó esa hoja, y vuelve a leerlo para comprobar que quedó igual. Deja `correcciones/<ronda>/propagacion.md` y marca la ronda como aplicada.
6. **Pruebas** otra vez.

## Qué se copia y qué no

| Caso | Resultado |
| --- | --- |
| El glifo no cambió en la hoja de corrección | no se toca la semilla |
| La celda quedó vacía | no se toca la semilla |
| La semilla de ese glifo cambió después de generar la corrección | **conflicto**: no se toca; revisa y repite con `--forzar` si tu versión es la buena |
| Cambió y la semilla está igual que al generar | se copia |

Si hay conflictos, la ronda queda abierta; las demás letras sí se copian.

## Notas

`--notas` recibe un JSON con lo pendiente de cada glifo. Se dibuja en una capa `notas-correccion` (texto y líneas sin relleno), que se ignora al propagar:

```json
{
  "a": {"notas": ["Panza: lado 76 → 95–100", "Unión con el asta 52 → ≈ 35"]},
  "f": {"notas": ["Barra a la altura de la t"], "lineas": [[439, "barra t arriba"], [397, "barra t abajo"]]},
  "t": {"marcas": [[10, 397, 10, 421, "25 → 30"]]}
}
```

- `notas`: texto bajo la celda.
- `lineas`: `[y, etiqueta]` — línea horizontal punteada a la altura `y` (unidades de fuente).
- `marcas`: `[x1, y1, x2, y2, etiqueta]` — segmento en unidades del glifo (origen en la celda).

## Sugerencia en rojo

Con `--sugerencia CARPETA`, cada glifo lleva encima su **silueta corregida en rojo**, solo contorno, como guía para dibujar: tú decides cuánto seguirla. `CARPETA` tiene hojas con el mismo nombre y formato que las de origen; normalmente, una copia de `hojas/semilla/` a la que se aplicaron las correcciones propuestas:

```
mise run correcciones a t f r -- --notas notas.json --sugerencia propuestas/
```

Solo se dibuja la sugerencia de los glifos que de verdad cambian. La capa `sugerencia-correccion` se ignora al propagar; puedes ocultarla o borrarla en Affinity.

## Archivos de Affinity

El SVG es la fuente. Los `.afdesign` son archivos de trabajo locales y no van al repo (`.gitignore`); nunca exportes desde un `.afdesign` viejo encima de una hoja: pisarías las correcciones que llegaron después.
