# Cambios del pipeline

Lo más reciente arriba. Cada fuente recibe estos cambios por un PR de Dependabot.

## 2027-01-02 — Correcciones recogidas en el dibujo por peso

- `16_publicar.py recoger <estilos>`: anota en `proyecto/recogidas.json` las correcciones a mano que ya se llevaron a `proyecto/pesos.py`. Sirve cuando las hojas de dos maestros quedan con distinto número de nodos y no se puede interpolar entre ellas. Ver `docs/familia.md`.
- Solo afecta a proyectos con `proyecto/pesos.py`.

## 2027-01-02 — Un dibujo por peso

- `proyecto/pesos.py` (opcional): cada peso puede salir de su propio dibujo paramétrico y no de engrosar el de otro. Lo corregido a mano en las hojas manda y llega a los demás pesos como siempre. Ver `docs/familia.md`.
- Sin el archivo nada cambia: Elocaso, Sterna y Apus no lo tienen.

## 2027-01-02 — La regla va sobre la corrección a mano

- `REGLA_CLAVES` (apagada si no se pide): en las hojas clave, un trazo corregido o arrastrado que se aleje de lo que toca en ese peso más de 6 % en el grueso o 15 % en el fino vuelve a su medida. La forma corregida se conserva. `mise run claves-estado` dice qué letra volvió y desde dónde. Método en `docs/claves.md`.

## 2027-01-02 — DeepSeek solo en el QA de lanzamiento

- La revisión de DeepSeek ya no corre en cada pull request. Se lanza a mano en el QA de lanzamiento (Actions › Revisión de DeepSeek › Run workflow), revisa lo cambiado desde la última vez y deja el resultado en un issue (`docs/qa.md`).
- `revision_ia.py` termina con error si falta la clave o queda algo sin revisar, para que una revisión incompleta no pase por buena.
- Sin efecto en las fuentes.

## 2027-01-02 — Sans y familias con nombre de dos palabras

- `CLASE` en `proyecto.py` (`"serif"` por defecto, o `"sans"`): elige con qué familias publicadas se comparan `familia-medir`, `micro` y `gris`. Nuevas referencias `referencias_micro_sans.json`: nueve sans humanistas de texto con licencia OFL. En PANOSE, una sans se declara sin remates.
- Familias con espacio en el nombre (p. ej. «Apus Sans»): el nombre PostScript y los archivos van sin espacio (`ApusSans-Regular.otf`) y el slug con guion (`sources/apus-sans.sfd`). Antes salían con espacio, que no es válido en PostScript.
- Plantilla de proyecto: trae de Apus las reglas de trabajo (el SVG es la única fuente, commits «A mano:», fuentes finales en git) y fija `OVERSHOOT`.
- Sin efecto en las fuentes existentes: son serif o no definen `CLASE`, y su nombre no lleva espacio.

## 2027-01-01 — Letra más abierta por peso

- `aire` en `ESTILOS` (opcional, con `SEPARADAS`): unidades que se suman a cada lado de las letras de un peso y de su itálica, sin tocar el dibujo ni el kerning. Las cifras conservan su avance. Sin `aire`, nada cambia.

## 2027-01-01 — El dibujo puede ser otro peso que la Regular

- `16_publicar.py`: con `SEPARADAS`, la fuente «Italic» toma el peso y el kerning de la Regular, no los de `ESTILO_DIBUJO`. Antes, con el dibujo en Medium, salía con `wght` 500. Si el dibujo es la Regular, nada cambia.
- `docs/familia.md`: qué cambiar en el proyecto al mover el dibujo de un peso a otro.
## 2027-01-01 — QA del gris: sobresalto de proyecto.py

- Los glifos corregidos en una ronda a mano propagada después de la última pasada automática ya no reciben automáticas, salvo los nodos en los extremos. Esas automáticas saltadas solo se listan en el informe, no en la hoja a mano. En Apus, la pasada siguiente habría engrosado 25 unidades el asta de la R de la Bold y 17 la de la k, que Citlalli adelgazó para quitar sus manchas.
- Si `proyecto.py` fija `OVERSHOOT` u `OVERSHOOT_MAY`, la QA del gris usa ese valor para las redondas y mide también la o y la O contra él. Antes tomaba siempre el de la o, así que un retoque a mano en la o arrastraba a las demás redondas: en la Bold de Apus, la o quedó con 6 y la prueba quería bajar a, c, e, g, m, n, p y s a 6. Si no están definidos, se mide en la o y la O, como antes.

## 2027-01-01 — Retoques finos en las rondas de corrección

- `CORRECCION_AREA_MIN` (opcional, `None` por defecto): `propagar` también copia un glifo cuyos nodos se movieron 3 unidades o menos, si el área que difiere de su hoja de origen pasa ese valor. Con la opción apagada nada cambia. Se midió en Apus (hojas en pt): el ruido de exportar de Affinity da unos 50 u² (R sin tocar) y un retoque fino da de 1 200 a 2 800 u² (n, c, d, h, B).

## 2027-01-01 — QA del gris sin confirmación

- `mise run gris` aplica las correcciones automáticas directamente a la hoja de origen de cada glifo. Son alturas, astas, curvas, filetes, barras y nodos en los extremos. Ya no hay documento de pruebas ni `gris-aplicar`.
- Después vuelve a medir sobre una copia de la fuente con los cambios puestos. Lo que queda a mano va a una ronda abierta `correcciones/gris-<estilo>-<fecha>-a-mano/`, con la nota de cada glifo en la hoja.
- La hoja a mano lleva en rojo la silueta sugerida de cada glifo: grosor para el gris, cruce abierto para las manchas, filete o blanco interior en su sitio, ancho del grupo. Usa shapely, que se añade a `requirements-publicar.txt`.
- `proofs/gris/muestra-<estilo>.png` enseña el texto antes y después y los glifos cambiados superpuestos.
- `GRIS_EXCLUIR` en `proyecto.py`: propuestas que son decisión de diseño y nunca se aplican.
- `correcciones/gris-aplicadas.json` guarda la huella de la compilación medida, para que no se aplique dos veces antes de volver a publicar.
- `mise run gris-simular` da el informe y la muestra sin tocar las hojas.
- Corrige un caso de la versión anterior: una propuesta de 3 unidades o menos quedaba como «sin cambios» al propagar, porque la ronda compara con esa tolerancia. Ahora se escribe directo en la hoja y se verifica con tolerancia de 1.
- Sin efecto en otras fuentes hasta que corran `mise run gris`. `config.py` añade `GRIS_EXCLUIR = {}`.

## 2027-01-01 — QA del gris

- `mise run gris` (`scripts/20_gris.py`, con `scripts/gris_propuestas.py`): mide glifo a glifo lo que hace disparejo el gris aunque las líneas estén bien. Revisa alturas por forma (plana, redonda, punta), anchos por grupo, astas, sobrepeso de curvas, filetes, barras, contraformas, gris de letra frente a las familias de referencia, manchas con la imagen desenfocada y nodos en los extremos. Cada hallazgo trae su propuesta y queda en `proofs/gris/pruebas.md`, con la imagen antes/después y una casilla.
- `mise run gris-aplicar`: solo lo marcado `[x]`. Las propuestas automáticas pasan a su hoja (semilla u `hojas/familia/<estilo>/`) por una ronda de corrección que se propaga sola; las recomendaciones a mano van a una ronda abierta con su nota. Método y bibliografía en `docs/gris.md`.
- `GRIS` en `proyecto.py` cambia umbrales. `config.py` lo trae vacío: nada cambia en las fuentes que no corran la tarea.
- `CLAUDE.md`: las propuestas de morfología de esta prueba son la única excepción a «no corregir automáticamente», y solo con la casilla marcada por la diseñadora.

## 2027-01-01 — Hojas en puntos

- `11_hojas.py` (`escribir_hoja`) escribe las hojas con `width`/`height` en **pt** (antes en px): Affinity las abre en puntos y **1 unidad de fuente = 1 pt**, así que las medidas que se leen en Affinity (asta, filete, anchos) son las del maestro (UPM 1000). Vale para las hojas semilla, de corrección y de glifos clave; las de familia, idiomas y versalitas ya se pasaban a pt al escribirse. La importación no cambia: las marcas de registro calibran la escala, sean px o pt. Viene de la rama `hojas/unidades-en-puntos` (14-12-2026), que no se había fusionado.

## 2026-12-27 — Hojas de glifos clave

- `scripts/claves.py`: con `SEPARADAS`, `publicar` crea `hojas/claves/<Estilo>/` con 16 glifos para revisar a mano. Cada corrección pasa a las letras de su grupo (grueso, fino y ancho). Tareas `claves`, `claves-estado` y `claves-soltar`; `CLAVES` cambia los grupos. Método en `docs/claves.md`.
- Pesos prolongados (Black, Thin): cada letra se equilibra hacia el grueso y el fino que tocan en ese peso.
- Los puntos de i y j vuelven a ser círculos aunque el cambio sea grande; la QA compara también la itálica dibujada con la recta.

## 2026-12-27 — QA de lanzamiento

- `mise run lanzamiento` (`scripts/19_qa.py`): seis bloques de pruebas sobre la familia compilada —glifos, reproducibilidad, coherencia con el brief, accesibilidad, idiomas y uso, y entrega— con informe y página de textos en 34 idiomas. `lanzamiento-estricto` se detiene si algo bloquea; corre en GitHub Actions. Método en `docs/qa.md`.
- `BRIEF` en `proyecto.py`: las medidas del brief que se comprueban.
- `scripts/pulir.py`: con `SEPARADAS`, corrige solo los defectos de los estilos calculados y quita los nodos que sobran en todos. Las hojas no se tocan.
- Uniones: si el motor de curvas devuelve un dibujo roto, se detecta por área y se repite con otro. fontmake ya no une contornos.
- `scripts/revision_ia.py` y su acción: DeepSeek comenta el código de cada PR si el repositorio tiene el secreto `DEEPSEEK_API_KEY`.

## 2026-12-27 — Idiomas por etapas

- `IDIOMAS` acepta una cadena con los caracteres que entran, además de `True`. Así se amplía el juego poco a poco y cada letra se revisa en todos los estilos. Ver `docs/idiomas.md`.

## 2026-12-27 — Familias de más pesos y página de muestra

- `ESTILOS`: con `SEPARADAS`, `desde` dice de qué estilo sale cada uno; con dos, interpola o prolonga nodo a nodo (contornos, lados y kerning). `cifras`: avance tabular por estilo. Ver `docs/familia.md`.
- `mise run muestra`: página HTML para cualquier fuente, con prueba de lectura y pestaña de todos los glifos. Ver `docs/muestra.md`.
- Fuentes separadas: la barra del − y del ÷ mide lo que la del +; nombres para que Office agrupe cada peso con su itálica; `ITALICA["kern"]` para pares que solo chocan en la itálica.

## 2026-12-27 — Todos los idiomas latinos

- `IDIOMAS = True` y `proyecto/idiomas.py`: letras base nuevas armadas con las piezas de cada fuente, marcas con anclas y todas las letras precompuestas, con versalitas y kerning. Hojas para corregir con `mise run idiomas-hojas`. Método en `docs/idiomas.md`. Sin la opción nada cambia.

## 2026-12-27 — Cuadritos en el menú de fuentes de Office

- `16_publicar.py`: griego y cirílico solo se declaran si la fuente cubre el alfabeto. Con Δ, Ω y π sueltas, Word mostraba □□□ junto al nombre. También se llena PANOSE. Los dibujos no cambian.

## 2026-12-27 — Fuentes separadas, itálicas y símbolos

- `SEPARADAS = True`: una fuente por estilo, con su dibujo y su kerning (`sources/kern-<estilo>.fea`), sin intermedios ni variable. `ITALICA`: Italic y Bold Italic con formas propias (`proyecto/italica.py`) y hojas para corregir. Método en `docs/italica.md`. Sin esas opciones nada cambia.
- Versalitas: el grosor sigue una curva (remates y astas delgadas suben, finos de redondas bajan), la N, M, W y S se aligeran, y cada peso sale de sus propias mayúsculas.
- Con fuentes separadas, ¡ y ¿ salen de ! y ? del mismo peso.
- Funciones `frac`, `sinf`, `subs`, `liga` y `sups` completa, si la fuente tiene esos glifos.
- Correcciones: un glifo con dos caracteres (— y ―) perdía uno; y lo corregido a mano en las hojas de un maestro se perdía al regenerarlas dos veces.

## 2026-12-27 — Glifos dados por corregidos sin serlo

- `16_publicar.pesar()`: los puntos sueltos (i, j, ¡, :) engrosan como círculos; en la i y la j salían aplanados por arriba.
- `11_hojas.same()` compara cada nodo con el más cercano, sin depender del orden. Antes, un redondeo distinto hacía pasar un glifo por corregido a mano y las hojas de un maestro se quedaban con el dibujo anterior.

## 2026-12-27 — Versalitas

- `VERSALITAS` en `proyecto.py`: `16_publicar.py` añade versalitas a todos los pesos, con acentos, cifras y signos, las funciones `smcp` y `c2sc`, anclas y kerning. Salen de las mayúsculas con el grosor compensado, o de `hojas/versalitas/` cuando se corrigen a mano (`mise run versalitas-hojas`). Sin la opción nada cambia. Método en `docs/versalitas.md`.
- `16_publicar.py`: las sustituciones de turco, rumano y catalán (`locl`) se aplicaban en todos los idiomas; ahora solo en el suyo (en turco, la ş conserva su cedilla).

## 2026-12-27 — Correcciones de un maestro

- `14_correcciones.py generar … --maestro Bold`: la ronda corrige las hojas de ese maestro (`hojas/familia/Bold/`) en vez de las semillas, y `propagar` las devuelve ahí. Con `--propuesta` la hoja lleva un dibujo propuesto en negro y la silueta sugerida en rojo. Sin esas opciones nada cambia.

## 2026-12-27 — Lados por peso

- `17_microtipografia.py`: la cascada de la prueba en pantalla usa frases enteras; antes cortaba el texto a media palabra.
- `ESTILOS` acepta `lados`: cuánto se cierran los lados de un maestro al engrosar (`15_familia.py`, `16_publicar.py`). Sin él nada cambia.
- `16_publicar.py`: al cambiar de peso, los cortes de los vértices conservan su altura, las tildes engrosan sin perder la onda y la viñeta sigue redonda.

## 2026-12-27 — Microtipografía, última compuerta

- `scripts/17_microtipografia.py` y `scripts/micro.py`: gris por letra, blanco entre letras, efecto de rayas, justificado por párrafo (español e inglés), cuerpos mínimos y letras que se confunden en pantalla, comparados con nueve familias serif de texto (`scripts/referencias_micro.json`). Genera informe, PDF de impresión y página de prueba en pantalla. Tareas `micro`, `micro-medir`, `micro-espaciado` y `micro-estricto`; en Actions corre como informativa si hay `ESTILOS`.
- `config.py`: `MICRO` (umbrales; el proyecto cambia solo los que diga) y `AJUSTE_LADOS` (se suma a `ESPACIADO` en toda la familia). Vacíos no cambian nada: Elocaso, comprobada glifo por glifo, sale igual.
- `textos/`: textos de prueba en español e inglés. `docs/microtipografia.md`: método y bibliografía.

## 2026-12-27 — Familia lista para publicar

- `scripts/16_publicar.py`: arma UFO y designspace con todos los glifos en cada maestro, compila TTF, OTF, WOFF2 y variable, con anclas para marcas, `ccmp`, `locl`, `pnum`/`tnum`, `ordn`, `sups`, STAT y métricas iguales en la familia. Tareas `publicar` y `publicar-hojas`. Método y licencias en `docs/publicar.md`.
- `scripts/composicion.py`: qué piezas lleva cada letra con acento, común a `03_limpiar.py` y `16_publicar.py`. `03_limpiar.py` ya arma Europa central, el Báltico y Turquía (ogonek, coma, carón lateral) si la fuente tiene esos acentos.
- `15_familia.py`: una contraforma pequeña ya no se trata como punto (la a y el 4 se cerraban al aligerar), y las contraformas reciben los nodos que les falten en los extremos.
- `config.py`: `METRICAS_LINEA`, `LICENCIA`, `LICENCIA_URL`, `FUNDICION`, `URL`, `DESCRIPCION`, `AUTOHINT`. Con los valores por defecto nada cambia; Elocaso, comprobada glifo por glifo, sale igual.

## 2026-12-27 — Familia tipográfica por maestros

- `scripts/15_familia.py`: `medir` (qué peso es el dibujo, comparado con nueve familias serif publicadas), `maestros` (propuesta de los estilos extremos en `hojas/familia/<Estilo>/`, con los mismos nodos que el dibujo, para corregir a mano en Affinity) y `construir` (un OTF por estilo, fuente variable e informe en `proofs/familia/`). Tareas `familia-medir`, `familia-maestros` y `familia`.
- `config.py`: `ESTILOS`, `ESTILO_DIBUJO`, `FILETE_MIN`, `ARRASTRE_REMATE`, `ESPACIO_PALABRA`. Por defecto `ESTILOS` está vacío y nada cambia.
- `docs/familia.md`: el método.
- Ningún script existente cambia: la salida de las fuentes actuales es la misma.

## 2026-12-27 — Acentos de mayúscula y avance común de cifras

- `ACENTOS_MAYUSCULA` (por defecto `False`): hoja semilla `S15-acentos-mayusculas` con `acute.case` y `tilde.case`; `03_limpiar.py` arma con ellos las mayúsculas acentuadas, a la altura en que están dibujados. Las variantes con punto en el nombre se importan sin Unicode.
- `SEMILLA_EXTRA` (por defecto vacío): glifos que además se dibujan a mano; se añaden a la hoja `S14-especiales`.
- `AVANCE_CIFRAS` (por defecto `None`): avance común para las diez cifras, con la tinta centrada, al completar y al importar hojas.
- `03_limpiar.py`: si FontForge arma una acentuada con otra pieza (š con `^` invertido) y la fuente tiene ese acento, se rehace con el acento de la fuente.
- `06_completar_set.py`: `proyecto/completar.py` puede devolver `include(kern.fea);`; en la base se omite, porque aún no tiene las acentuadas, y se compila en `04_build.py`.
- Con los valores por defecto, la salida de las fuentes actuales es la misma.

## 2026-12-16 — Hojas de corrección a mano

- `scripts/14_correcciones.py` (`mise run correcciones <glifos>`, `mise run propagar`): una ronda de corrección en `correcciones/<ronda>/` con solo los glifos pendientes, copiados de las hojas semilla (o de las de familia), con guías, referencias de control en gris y una capa opcional de notas y marcas (`--notas`). Al propagar, solo los glifos que cambiaron vuelven a su hoja de origen, respetando la escala y las transformaciones de Affinity; si la hoja de origen cambió después de generar la corrección, se marca conflicto y no se toca (`--forzar` para pasar por encima, `--simular` para solo informar). Informe en `propagacion.md`.
- `docs/correcciones.md`: el ciclo pruebas → corrección → propagación, y los `.afdesign` como archivos locales.
- Plantilla de proyecto: carpeta `correcciones/` (va en el repo) y `*.afdesign` en `.gitignore`.
- Ningún script existente cambia: la salida de las fuentes actuales es la misma.

## 2026-12-10 — Sugerencia en gris en la plantilla del set semilla

- `11_hojas.py semilla [FUENTE.otf] --sugerencia`: cada glifo de la fuente sale **en gris dentro de su celda** y la celda editable queda vacía (`template/semilla/`), para redibujar a mano sobre la sugerencia del motor. Sin el flag nada cambia; la importación ignora el gris, igual que las referencias de control.
- `docs/set-semilla.md`: cómo se genera y para qué sirve.

## 2026-11-08 — Plantilla SVG del set semilla

- `11_hojas.py semilla [--vacias]` (`mise run plantilla-semilla`, `mise run hojas-semilla`): 14 hojas del set semilla para Affinity, vacías (`template/semilla/`) o con los glifos del maestro (`hojas/semilla/`). Se importan como las hojas de familia; si el glifo o el maestro no existen, se crean. Las celdas usan los anchos guardados en el manifiesto de cada carpeta.
- Guía de sobresalto de mayúsculas en las hojas cuando `ESTABILIZAR_MAYUSCULAS` está activo.
- Estabilizar e Importar (CI) regeneran `hojas/semilla/`; Importar acepta hojas de `hojas/semilla/` y `template/semilla/`; `13_control.py` revisa también esas carpetas.

## 2026-11-08 — Set semilla

- `docs/set-semilla.md`: los 68 glifos que conviene dibujar desde el inicio (controles, minúsculas y mayúsculas por familia, 16 no letras) y qué genera el pipeline con cada uno.
- `config.SEMILLA` y `DRAWN = "semilla"` en `proyecto.py`: la plantilla de dibujo sale con ese set y en ese orden. Por defecto (`DRAWN = None`) nada cambia; la plantilla de proyectos nuevos ya usa "semilla".

## 2026-11-08 — Armonizar toda la fuente y control de calidad

- `LIMPIAR_CURVAS = "todo"`: limpia los glifos de partida antes de construir el resto, y luego lo construido.
- `LIMPIAR_QUIEBRES`: `curvas.alisar_quiebres()` vuelve lisos los quiebres accidentales (< 8°), como **Point › Curve**.
- `ESTABILIZAR_MAYUSCULAS`, `OVERSHOOT_MAY`, `ZONA_MAY`: mayúsculas y cifras planas en la altura de mayúsculas y redondas con sobresalto; las asas acompañan a su nodo y los bordes interiores de filetes y contraformas (barra de la E, interior de O, B, Q) no se tocan. La altura de x no cambia de comportamiento.
- `scripts/13_control.py` (`mise run control`): contornos cerrados, sin degenerados ni puntos repetidos, dirección; SVG de `hojas/` y `glyphs-svg/` válidos, cerrados (Z), sin imágenes, con marcas de registro y todos sus glifos. En CI corre con `--estricto` y detiene el build si algo está abierto o roto.
- `03_limpiar.py`: el reporte de FontForge (contornos abiertos, autointersecciones, dirección, extremos) cubre todos los glifos.
- Verificado: la salida de Elocaso no cambia.

## 2026-11-08 — Calidad de curvas y vectorización

- `scripts/curvas.py`: diagnóstico (extremo sin nodo, quiebre, asa casi H/V, salto de curvatura G2), puntos en extremos, asas H/V y armonización G2 (algoritmo de Simon Cozens).
- `scripts/12_curvas.py` (`mise run curvas`): `proofs/curvas.md` y peines de curvatura por familia en `proofs/curvatura/`, como en el modelado clase A del diseño industrial. Se genera en cada build de CI.
- `LIMPIAR_CURVAS` en `proyecto.py`: limpia curvas al completar solo en los glifos indicados (`"bocetos"` o lista). Por defecto no toca nada.
- `POTRACE` en `proyecto.py`: parámetros de Potrace (mismos valores por defecto que antes).
- `11_hojas.py importar` avisa si una hoja trae trazos sin relleno (usar **Layer › Expand Stroke**).
- `docs/vectorizacion.md`: reglas de contorno, peines, armonización (con validación en Sterna), Otsu, Potrace, ajuste de curvas de Schneider, exportación SVG desde Affinity y bibliografía.
- Verificado: la salida de Elocaso no cambia.

## 2026-11-08 — Hojas de revisión en el pipeline

- **Estabilizar** exporta las hojas de revisión desde la fuente compilada y las sube con el maestro.
- **Estabilizar** se detiene si el maestro tiene commits hechos a mano (para no perder correcciones); entrada `forzar` para reemplazarlo a propósito. Requiere `fetch-depth: 0` en el workflow del proyecto (plantilla actualizada).
- Hojas: nueva `13-acentos`, `14-otros` automática (todo glifo con contorno que no esté en otra hoja), ‹ › ‚ „ … en signos, * / en especiales; cada hoja muestra solo los glifos que existen.
- `docs/pipeline.md`: etapa 7b, ciclo de revisión con las hojas.

## 2026-11-08 — Construir glifos con partes de otros

- `contornos.py`: `recortar` (corte por una recta, con curvas), `recortar_x`, `recortar_y`, `caja`, `estrechar` y `achatar` (quitan una franja sin cambiar grosores), `estirar` y `ensanchar` (agregan una franja rellenando los trazos rectos que cruzan el corte), `tramos_y` y `tramos_x`, `rotate`, `scale`, `mirror_x`. Sirven en `proyecto/completar.py` para armar cifras y signos con astas, panzas y terminales de las letras de la propia fuente. Sterna los usa en su primera revisión.
## 2026-11-08 — Hojas: iteraciones e importación en CI

- `11_hojas.py importar` conserva los márgenes laterales (o el ancho con `--conservar-ancho`), recentra los acentos y acepta hojas con sufijo (`01-redondas-iteracion-2.svg`). Viene del PR #8 de Elocaso.
- `03_limpiar.py`: si FontForge no puede armar una acentuada (**Element › Build › Build Accented Glyph**), la arma como base + acento por referencias, con el acento centrado sobre la tinta; usa ı/ȷ para i/j.
- Acción `importar` y workflow de plantilla `importar.yml` (ramas `importar/…`).

## 2026-11-08 — Pipeline común

- El pipeline sale de Elocaso y se vuelve compartido: submódulo `pipeline/` en cada fuente.
- `proyecto.py` en cada fuente reemplaza a `scripts/config.py`; `config.py` solo tiene valores por defecto y rutas derivadas (`sources/<slug>.sfd`, `<slug>-base.otf`, `<slug>-estable.otf`).
- `06_completar_set.py` es genérico: copia `FUENTE_BASE`, corrige la línea base, llama a `proyecto/completar.py` si existe y aplica el espaciado por lados (`ESPACIADO`).
- Utilidades de contornos en `scripts/contornos.py`.
- `10_estabilizar.py`: sobresalto fijo opcional (`OVERSHOOT`) y kerning solo con los glifos que existen.
- `07_a_sfd.py --estable`; `qa.py`; `nuevo_proyecto.py`.
- Tareas de Mise en `tareas.toml`; CI en acciones compuestas (`.github/actions/*`); Dependabot para actualizar.
- Verificado: Elocaso produce exactamente la misma base, altura de x y kerning que antes.
