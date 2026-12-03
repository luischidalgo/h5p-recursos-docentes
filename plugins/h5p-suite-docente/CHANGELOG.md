# Changelog

## 0.3.0-beta.3 — F05, 2026-12-03

- Se fijan sin conversión EOL todos los archivos del runtime con hashes verificados y el adapter cuyo SHA-256 comprueba el lanzador.
- El resultado de la verificación del clon Windows con core.autocrlf=true se registra en el informe F05.

## 0.3.0-beta.2 — F05, 2026-12-03

- Se publica una beta docente portable con runtime local fijado; no requiere H5P Suite, Python o Node globales.
- Se admite retroalimentación Blanks en texto, mapa de orientaciones y lista; los formatos no admitidos se bloquean.
- Se completa el comportamiento predeterminado del botón de comprobación en MultiChoice cuando falta el campo, preservando valores explícitos.
- Se verificó el build sintético de seis capítulos en el reproductor local, audio, MP4, WebM, VTT funcional, teclado y cuatro tamaños.
- Se añadió alcance de licencia del código propio y avisos/fuentes correspondientes de terceros.
- No se habilitan publicación Moodle ni verificación institucional en vivo.

# F04 · 0.3.0-beta.1

Manifiesto único de integridad, bootstrap PowerShell, Python 3.14.10 y validación local del lanzador.

# Changelog

## 0.2.0-rc.1 — F02, 2026-12-02

- Runtime local y Python embebible integrados en el complemento.
- Entrypoints de build y visor conectados al constructor y reproductor H5P reutilizados.
- Piloto privado separado del gate de distribución mediante `PILOT_LOCK.json`.
- Integridad del runtime, tests de contrato, seguridad ZIP y reproducción sintética agregados.
- Catálogo y manifest de capacidades alineados con el plugin.
- No incluye instalación global, acceso Moodle ni publicación.

## 0.1.0-alpha.1 — F01

Prototipo inicial con gates de distribución que bloqueaban build/view, runtime incompleto y sin contrato real Copilot verificado.