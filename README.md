# H5P Recursos Docentes — beta pública 0.3.0-beta.3

Complemento local para crear, validar y revisar libros H5P InteractiveBook desde paquetes de diseño. El catálogo publica únicamente el plugin docente, sus bibliotecas redistribuibles y las fuentes/avisos exigidos por sus licencias; no incluye H5P académicos privados ni otras suites.

## Instalar en GitHub Copilot Desktop

- [Agregar el catálogo h5p-recursos-docentes](https://github.com/copilot/app/launch?open=ghapp%3A%2F%2Fplugins%2Fmarketplace%2Fadd%3Fsource%3Dluischidalgo%252Fh5p-recursos-docentes)
- [Instalar el complemento h5p-suite-docente](https://github.com/copilot/app/launch?open=ghapp%3A%2F%2Fplugins%2Finstall%3Fsource%3Dh5p-suite-docente%2540h5p-recursos-docentes)
- [Descargar el paquete redistribuible completo de esta beta](https://github.com/luischidalgo/h5p-recursos-docentes/releases/download/v0.3.0-beta.3/h5p-recursos-docentes-0.3.0-beta.3.zip)

Los dos primeros enlaces requieren Copilot Desktop y confirmación del docente. La descarga ZIP es una alternativa para conservar o distribuir el mismo árbol; no instala nada globalmente.

## Uso

Lea GUIA_DOCENTE.md. Antes de construir, el complemento revisa su integridad; recibe el handoff de diseño y sus hashes, ejecuta preflight/build y abre el candidato exacto en el visor local. Revise contenidos, medios, derechos y fidelidad antes de compartirlo. La carga a Moodle es manual.

## Alcance y límites

Requiere Windows x64. Esta beta construye Interactive Book con los componentes declarados en plugins/h5p-suite-docente/SUITE_CAPABILITY_MANIFEST.json. No publica en Moodle ni declara compatibilidad institucional en vivo. El descubrimiento/instalación dentro de una instalación limpia de Copilot Desktop, una segunda PC y Moodle no se probaron. MP4, WebM y cues VTT sí se reprodujeron localmente; la biblioteca H5P.Video incluida no expuso el atributo de idioma del track en el DOM.

Consulte LICENSE, LICENSE_SCOPE.md y THIRD_PARTY_NOTICES.md antes de redistribuir. Las licencias de terceros prevalecen para sus archivos.
