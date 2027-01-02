<!-- FICHA.md -->
# Ficha de md-reader en la Microsoft Store

**Nombre:** md-reader
**Identidad:** Valivan.md-reader · **Producto:** 9NVLG7NX67PC · **Paquete:** 1.0.0.0 (ejecución 53230389836 de store.yml, artefacto md-reader-msix)
**Categoría:** Productividad · **Precio:** gratis · **Privacidad:** https://enderhugin.github.io/md-reader/privacidad/
**Asistencia:** https://github.com/enderHugin/md-reader/issues
**Sitio web:** https://enderhugin.github.io/md-reader/
**Fotos:** `tools/store/capturas/` (1920×1080): claro, oscuro, dual y una transcripción con colores.

## Descripción corta
Lee y edita Markdown con su formato de verdad, en claro u oscuro.

## Descripción
md-reader abre tus documentos Markdown (.md) y los enseña con su formato: títulos, listas, casillas, tablas, código, citas y enlaces. Cuando quieres cambiar algo, el texto se edita tal cual, solo o al lado de la vista, que se actualiza mientras escribes.

Copia con formato a Word, Writer o un correo, y pega desde ellos convirtiéndolo en Markdown. Exporta a una página HTML con botón claro/oscuro. Convierte subtítulos .srt y .vtt en transcripciones legibles, con un color para cada hablante y los nombres en columna.

Sin cuenta, sin anuncios y sin conexión a internet: tus documentos se quedan en tu equipo.

## Funciones
- Lector con formato real: títulos, listas, casillas, tablas, código, citas, enlaces e imágenes
- Tres modos: Lector, Editor y Dual (los dos a la vez)
- Claro, oscuro o el del sistema
- Índice lateral con los títulos del documento
- Copiar con formato a Word o Writer, y pegar desde ellos como Markdown
- Exportar a HTML, con botón claro/oscuro y «Volver» en los enlaces internos
- Transcripciones desde subtítulos .srt y .vtt: colores por hablante, columnas y temas
- Buscar, zoom, guía de formatos (F1) y archivos recientes

## Palabras clave
markdown, md, lector, editor, notas, transcripción, subtítulos

## Notas para certificación (inglés)
md-reader is a Markdown reader and editor (Python and Tk, everything inside the package). Open any .md file, or use the welcome document shown at startup. No sign-in is needed and the app works offline.
- runFullTrust: the app is a classic Win32 desktop program (a Python interpreter bundled in the package running a Tk window). It reads and writes the documents the user opens or saves with the standard file dialogs, and registers the .md, .markdown, .mdown, .mkd, .srt, .vtt and .mdtema file types through the package manifest.
- Inside the Store package the app does not update itself and does not download or install any code or other programs: it never connects to the internet. Updates come only from the Store.
- The app does not write to the registry or to its install folder. Its settings are kept in the user's AppData folder.
- Links in a document open in the default browser only when the user clicks them.
