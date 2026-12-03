# h5p-suite-docente 0.3.0-beta.3

Plugin de GitHub Copilot Desktop para crear localmente libros H5P Interactive Book desde un handoff de diseño. Use `skills/h5p-interactive-book-docente/SKILL.md` para el flujo y `CURRENT_SUITE_INTERFACE.md` / `SUITE_CAPABILITY_MANIFEST.json` para capacidades actuales.

Todos los comandos públicos se ejecutan por `skills/h5p-interactive-book-docente/scripts/Run-H5P.ps1`. El runtime es portable y la vista utiliza un servidor de loopback. `doctor`, `preflight`, `build`, `view` y `stop-view` son las operaciones disponibles.

Esta beta no publica en Moodle y no registra calificaciones institucionales. La biblioteca de H5P empacada es un conjunto local de versiones fijadas; no representa las instalaciones globales de Moodle.
