# Compatibilidad — 0.3.0-beta.3

## Verificado

- Plug-in descriptor y catálogo con nombre estable `h5p-suite-docente` / `h5p-recursos-docentes`.
- Runtime local portable en Windows x64, con verificaciones de integridad, preflight, build y visor loopback.
- H5P `InteractiveBook` y el cierre de bibliotecas/versions que enumera `SUITE_CAPABILITY_MANIFEST.json`.
- Un handoff de diseño v1.0.3 con el contrato de siete archivos, además de un paquete totalmente sintético; seis capítulos sintéticos reprodujeron interacciones, feedback/reintento, puntuación agregada, audio, MP4, WebM, VTT funcional, teclado y cuatro tamaños.

## Checkout Windows

- Clon Windows con core.autocrlf=true: las reglas de atributos excluyen conversión de los archivos con hashes fijados; el resultado concreto de checkout se documenta en el informe de la versión.

## No verificado

Instalación/descubrimiento en una versión nueva de GitHub Copilot Desktop; máquina limpia o segunda PC; Moodle ESPOCH, importación, compatibilidad global o persistencia de calificaciones. `H5P.Video` reprodujo los cues VTT, pero no expuso `srclang` en el DOM del navegador de prueba.

## Compatibilidad de interfaz

- **Compatible:** campos opcionales adicionales en request/manifest o nuevas capacidades sin retirar las existentes.
- **Incompatible:** cambiar nombres de operaciones, archivos requeridos, esquema de datos o fidelidad de contenido; exige una versión mayor de interfaz y migración documentada.
- **Deprecación:** anunciarla en el manifiesto y mantenerla durante un ciclo antes de retirar.
- **Legacy:** los consumidores deben volver a leer los archivos vigentes de interfaz y capacidades; los prompts no son el mecanismo de actualización.

El producto se ofrece como beta local. Los resultados siempre requieren revisión docente; el H5P resultante no se publica automáticamente.
