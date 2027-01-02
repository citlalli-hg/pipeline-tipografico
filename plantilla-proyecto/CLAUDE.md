# Contexto para Claude

Repositorio de la fuente tipográfica {{FAMILIA}} (marca Citlallihg). Usa el pipeline común `citlalli-hg/pipeline-tipografico`, incluido como submódulo en `pipeline/`.

- **Qué va dónde.** Lo propio de esta fuente vive aquí: `proyecto.py` (métricas, set, espaciado, fuente de partida), `proyecto/completar.py` (construcciones propias), `sources/`, `brief/`. Scripts, tareas, acciones de CI y documentación del método viven en el pipeline: si el cambio sirve a cualquier fuente, se hace en `citlalli-hg/pipeline-tipografico` (rama + PR) y llega aquí por Dependabot o `mise run actualizar-pipeline`. No edites archivos dentro de `pipeline/` desde este repo.
- Instrucciones del método para Claude: `pipeline/CLAUDE.md`.
- Fuente de verdad: `sources/<slug>.sfd`. Nunca regenerar ni reemplazar glifos existentes sin que ella lo pida: pueden tener retoques manuales.
- Las decisiones de diseño se registran en `brief/bitacora.md`.
- Al dar instrucciones de apps, usar los nombres de menús y botones en inglés; el texto puede ir en español.
- Trabaja en dos equipos, uno con Windows: todo debe funcionar sin `make` ni comandos solo de Unix. Cambios por rama y pull request.
- **Hojas semilla: el SVG es la única fuente.** `hojas/semilla/*.svg` es lo que se edita, a mano (Affinity: File › Open el `.svg` y File › Export › SVG sobre el mismo archivo) o con correcciones automáticas. Los `.afdesign` son archivos de trabajo locales, fuera de git (`.gitignore`); nunca se exporta desde un `.afdesign` viejo.
- **Correcciones a mano:** los commits con cambios hechos a mano empiezan con «A mano:» y nombran los glifos (p. ej. `A mano: f, t, a`). Antes de corregir automáticamente una hoja, revisar el historial (`git log -- hojas/semilla/`) y la bitácora: no se pisan glifos retocados a mano sin que ella lo pida.
- **Fuentes finales en git:** `fonts/otf`, `fonts/ttf` y `fonts/webfonts` se versionan. Al regenerarlas (`mise run publicar`), se commitean junto con el cambio de dibujo. Lo demás de `fonts/` es borrador y queda fuera.
