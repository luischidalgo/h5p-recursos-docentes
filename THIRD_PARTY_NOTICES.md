# Avisos de terceros — beta 0.3.0-beta.3

Este repositorio combina código propio con componentes de terceros. La licencia MIT del proyecto se limita a las rutas de `LICENSE_SCOPE.md`. Los avisos originales del runtime y de cada biblioteca permanecen con sus archivos.

## Runtime, visor y dependencias

- `@missing-elements/h5p-runtime` 1.0.1 — GPL-3.0-only. Se entrega su licencia, `NOTICE`, fuente versionada en `plugins/h5p-suite-docente/runtime/legal/source/missing-elements-h5p-runtime-v1.0.1/`, fuente completa del repositorio upstream comprimida y el código H5P core correspondiente (commit `cb64a1f3884408487c3178e31fc140f5d45ca165`). Las 21 entradas `dist/` coinciden byte a byte con el paquete npm 1.0.1 pinneado; 21/21.
- `@missing-elements/h5p-offline-player` 1.6.0 — MIT. Se conserva licencia/NOTICE y fuente upstream fijada; sus 8 archivos `dist/` coinciden byte a byte con npm 1.6.0; 8/8.
- H5P core — GPL-3.0. Se incluye el archivo de licencia, notice y archivo de fuente del commit exacto.
- zip.js 2.24.0 — BSD-3-Clause. Se conserva el aviso íntegro y el archivo fuente pinneado.
- Python embeddable 3.12.10 — Python Software Foundation License 2; el runtime incluye el archivo de licencia. El hash del archivo coincide con la declaración suministrada, pero no se completó verificación criptográfica de Sigstore.
- Inter y Open Sans — SIL Open Font License 1.1; los avisos acompañan las fuentes.
- FontAwesome: CSS MIT con su aviso, y fuentes tipográficas bajo SIL OFL 1.1 con el aviso OFL.

## Bibliotecas H5P activas

Los 18 archivos `.h5p` activos son byte a byte idénticos a los correspondientes archivos del paquete oficial `@missing-elements/h5p-libraries@1.1.0` fijado; SHA-256 del paquete fuente: `1b3b222dc8dbcb0aaf002e06e7ecb9314eb4be69b45fb261ac039eb683aab08f`. Según el catálogo de ese mismo paquete, las 18 selecciones activas son 17 MIT y una de dominio público (`H5P.TextUtilities`). El paquete incluye sus `libraries-LICENSE.txt` y `libraries-libraries.txt` originales. El catálogo íntegro enumera también bibliotecas no incluidas; la lista de abajo corresponde solo a los 18 archivos realmente presentes:

| FontAwesome-4.5  4.5.4  MIT (library.json)  — Dave Gandy
| H5P.AdvancedText-1.1  1.1.14  MIT (README of github.com/h5p/h5p-advanced-text)  — Joubel
| H5P.Audio-1.5  1.5.29  MIT (README of github.com/h5p/h5p-audio)  — Joubel
| H5P.Blanks-1.14  1.14.37  MIT (library.json)  — Joubel
| H5P.Column-1.22  1.22.0  MIT (library.json)  — Joubel
| H5P.Components-1.0  1.0.101  MIT (library.json)  — H5P Group
| H5P.FontIcons-1.0  1.0.6  MIT (README of github.com/h5p/h5p-font-icons)  — Joubel
| H5P.Image-1.1  1.1.33  MIT (README of github.com/h5p/h5p-image)  — Joubel
| H5P.InteractiveBook-1.15  1.15.1  MIT (library.json)  — Joubel
| H5P.JoubelUI-1.3  1.3.45  MIT (README of github.com/h5p/h5p-joubel-ui)  — Joubel
| H5P.MultiChoice-1.16  1.16.27  MIT (library.json)  — Joubel
| H5P.Question-1.5  1.5.53  MIT (library.json)  — Joubel
| H5P.Table-1.2  1.2.8  MIT (README of github.com/h5p/h5p-table)  — Joubel
| H5P.TextUtilities-1.3  1.3.0  pd (library.json)  — Oliver Tacke
| H5P.Transition-1.0  1.0.4  MIT (library.json)  — Joubel
| H5P.TrueFalse-1.8  1.8.21  MIT (library.json)  — Joubel
| H5P.Video-1.6  1.6.79  MIT (library.json)  — Joubel
| jQuery.ui-1.10  1.10.22  MIT (library.json)  — Jupiter

Cada `.h5p` conserva `library.json`, versión y metadata original. Los hashes exactos figuran en `LICENSE_INVENTORY.json` y `SBOM.cdx.json`. No se afirma que estas sean todas las bibliotecas instaladas en Moodle.

## Fuentes fijadas

Los archivos de fuente y licencias se encuentran bajo `plugins/h5p-suite-docente/runtime/legal/sources/`, `runtime/legal/source/` y `runtime/licenses/`. El archivo `LICENSE_INVENTORY.json` registra versiones, SHA-256, límites y correspondencia del dist. La publicación respeta las licencias incluidas; este documento no emite una opinión jurídica.

## Archivo de fuentes upstream

El archivo `plugins/h5p-suite-docente/runtime/legal/sources/h5p-toolkit-950f1521a52e57807c655cdab75b117192466667.tar.gz` es el snapshot upstream fijado que contiene el código fuente correspondiente del runtime y las fuentes completas de sus paquetes. Por ser el snapshot upstream completo también incluye el paquete fuente de bibliotecas H5P y entradas adicionales que el plugin no carga. Se conservan dentro de él `packages/libraries/LICENSE` y `packages/libraries/libraries.txt`; la copia del catálogo se distribuye junto al runtime. En ese catálogo aparecen licencias MIT, MPL-2.0, GPL-3.0 y dominio público. La licencia GPL-3.0 completa está en `runtime/licenses/runtime-LICENSE.txt`; la licencia MPL-2.0 y sus condiciones oficiales pueden consultarse en [Mozilla MPL 2.0](https://www.mozilla.org/en-US/MPL/2.0/). Las partes activas del plugin son exclusivamente las 18 enumeradas en la sección anterior.
