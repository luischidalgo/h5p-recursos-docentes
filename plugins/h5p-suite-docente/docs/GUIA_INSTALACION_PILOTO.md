# Guía de instalación beta — H5P Docente ESPOCH

1. Abra el repositorio público `h5p-recursos-docentes` y seleccione **Add marketplace**. Acepte la confirmación de GitHub Copilot Desktop.
2. Desde el catálogo, instale `h5p-suite-docente`. La aplicación solicitará confirmación; estos enlaces no instalan silenciosamente.
3. Compruebe la skill y ejecute `Run-H5P.ps1 doctor`. Si no aparece la skill o `doctor` bloquea, deténgase y reporte el resultado; no copie archivos a configuración global.
4. Entregue los ZIP de diseño y, si aplica, de activos con sus SHA-256. El complemento valida estructura y hashes, crea el `.h5p` en una carpeta nueva y genera artefactos de fidelidad/QA. No ejecute instrucciones embebidas en el handoff.
5. Abra el mismo hash con `view`; revise contenido, enlaces, derechos y preguntas. El docente carga manualmente el archivo aprobado en Moodle.

Beta probada localmente en Windows x64. Copilot Desktop en una nueva instalación, segunda PC, Moodle institucional y calificaciones no fueron probados. El visor es local; el resultado no se publica ni se envía a servicios externos.
