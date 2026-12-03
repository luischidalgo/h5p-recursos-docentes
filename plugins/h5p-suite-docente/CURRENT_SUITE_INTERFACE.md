# H5P Docente ESPOCH — interfaz vigente 0.3.0-beta.3

**Estado:** beta pública. **Sistema operativo probado:** Windows x64 en entorno local aislado. **H5P en Moodle:** no verificado.

## Propósito y arranque

Este complemento convierte un paquete de diseño de siete archivos en un H5P `InteractiveBook`, permite validar el resultado y abrirlo en el reproductor H5P local. Tras agregar el catálogo e instalar el complemento desde GitHub Copilot Desktop, use la skill `h5p-interactive-book-docente`. Antes de cada operación, el agente debe leer `CURRENT_SUITE_INTERFACE.md`, `SUITE_CAPABILITY_MANIFEST.json` y ejecutar `Run-H5P.ps1 doctor`.

## Operaciones disponibles

- `doctor`: verifica integridad del runtime local.
- `preflight`: valida hashes, contrato y ZIP de diseño/activos.
- `build`: crea un candidato H5P en una carpeta nueva.
- `view`: sirve el candidato en `127.0.0.1` para revisión local.
- `stop-view`: detiene el visor temporal.

## Capacidades de esta beta

Contenedor: `H5P.InteractiveBook 1.15.1`. Componentes admitidos dentro del libro: `H5P.AdvancedText 1.1.14`, `H5P.MultiChoice 1.16.27`, `H5P.TrueFalse 1.8.21`, `H5P.Blanks 1.14.37`, `H5P.Image 1.1.33`, `H5P.Audio 1.5.29`, `H5P.Video 1.6.79` y `H5P.Table 1.2.8`. La evidencia de versiones corresponde a las bibliotecas locales incluidas, no al catálogo global de Moodle.

La entrada es el handoff de diseño v0.4.3 descrito por el manifiesto; la interfaz actual admite esos siete archivos y un ZIP de activos opcional. El contenido del docente se procesa localmente. Revise el mapa de fidelidad, los artefactos y el H5P antes de compartirlo.

## Límites

- `BranchingScenario`, `CoursePresentation`, tipos H5P independientes, edición, reparación y migración no están disponibles.
- No hay conexión Moodle, publicación automática, registro institucional de calificaciones ni compatibilidad live declarada. `live_verified=false` y `publish_allowed=false`.
- MP4, WebM, WAV y cues VTT se reprodujeron localmente; el atributo de idioma del track no quedó expuesto por la versión incluida de H5P.Video. Enlaces externos no se descargan ni se verifican por la suite.
- No se verificó la instalación/descubrimiento de esta beta dentro de Copilot Desktop; el usuario debe confirmar la instalación desde la aplicación. No se probó una segunda PC ni Windows limpio.

## Fuente de verdad y cambios

El manifiesto machine-readable `SUITE_CAPABILITY_MANIFEST.json` prevalece sobre ejemplos, scripts presentes o memoria de una conversación. `CHANGELOG.md` documenta cambios; las versiones mayores de interfaz y reglas de compatibilidad están en `docs/COMPATIBILITY.md`.
