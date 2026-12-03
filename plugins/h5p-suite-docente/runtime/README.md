# Runtime local portable

La beta contiene el constructor reutilizado, Python embebible x64, el runtime oficial H5P fijado, el reproductor local y el cierre de 18 bibliotecas. No requiere que el docente instale Python, Node, H5P CLI ni otros paquetes globales.

## Uso

El lanzador del skill es `skills/h5p-interactive-book-docente/scripts/Run-H5P.ps1`.

- `doctor`: comprueba la integridad de los archivos del runtime mediante `RUNTIME_MANIFEST.json`.
- `preflight`: verifica hashes, contrato de siete archivos, CRC y rutas seguras.
- `build`: crea un candidato `.h5p` en una carpeta nueva e informa hashes y fidelidad.
- `view`: sirve el candidato en `127.0.0.1` en modo untrusted; `stop-view` detiene el servidor temporal.

Python queda aislado con `-I -B` y el path local del runtime. El complemento no cambia PATH ni instala software.

## Estado y límites

Runtime probado en Windows x64 local y con fixtures sintéticos; esta no es una prueba limpia en segunda PC. El visor no se conecta a Moodle ni envía resultados a servicios externos. No hay publicación Moodle, sincronización de puntuación institucional ni declaración de compatibilidad en vivo. Consulte `../LICENSE_INVENTORY.json` y `licenses/` para licencias y fuentes. La síntesis ampliada está en el `THIRD_PARTY_NOTICES.md` del repositorio.
