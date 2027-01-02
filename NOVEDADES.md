<!-- NOVEDADES.md -->
# Novedades de md-reader

## 1.0.0 — 2027-01-02
- **App de Android**, para leer: abre los `.md` que tocas en *Archivos* o en un adjunto de correo, y lo que compartes con ella desde otra app, y los pinta igual que la exportación a HTML del PC (una prueba lo compara documento a documento). En claro u oscuro (sigue al móvil o lo eliges tú, y lo recuerda), con índice, botón «Volver» tras seguir un enlace, tamaño de letra y las transcripciones con sus colores y columnas. Solo lee: no pide permisos para tus archivos, no los cambia y no entra en internet por un documento. La de la página se actualiza sola; la de Google Play, cuando esté, la pone al día Google Play.
- **Versión 1.0.0**: la Microsoft Store no admite versiones que empiecen por 0. El paquete de la tienda ya lleva el nombre reservado (Valivan.md-reader).

## 0.3.0 — 2027-01-01
- **Preparado para la Microsoft Store.** El mismo programa sale también como paquete MSIX, que se instala y se prueba solo en un Windows. Dentro de la tienda no se actualiza solo (las versiones nuevas las reparte la tienda), no toca el registro (las asociaciones de `.md`, `.srt`, `.vtt` y `.mdtema` las declara el paquete), no escribe en la carpeta del programa y no enlaza donaciones.
- `LICENCIAS.md`: lo que va dentro del paquete (Python, Tcl/Tk, markdown-it-py, mdurl, Pillow) y sus licencias, todas compatibles con venderlo.

## 0.2.9 — 2026-12-21
- **Instalador para Linux** en la página: `bash md-reader-instalar.sh` (o la línea con `curl` que hay allí). Usa el Python de tu sistema con su paquete de Tk (`python3-tk`), que dibuja el texto con fuentes suavizadas, y deja md-reader en el menú de aplicaciones con su acceso `md-reader.desktop`, en el «Abrir con» de los `.md`, `.srt` y `.vtt`. Sin sudo; se quita con `bash ~/.local/share/md-reader/uninstall.sh`.

## 0.2.8 — 2026-12-01
- **Botón «↩ Volver a …» en el lector**: aparece arriba a la derecha al seguir un enlace interno, con el nombre de la sección de la que vienes, aunque el documento no tenga enlaces de vuelta. Si saltas varias veces, va deshaciendo el camino.
- **Exportar a HTML con botón «Volver»**: casilla en *Más* (puesta de serie). Si el documento tiene enlaces internos, la página exportada muestra ese mismo botón al seguir uno, y también funciona el «atrás» del navegador.

## 0.2.7 — 2026-12-01
- **Los enlaces a sitios marcados con HTML funcionan**: `[la vista](#vista)` lleva a `<a id="vista"></a>` (o a cualquier etiqueta con `id`), además de a los títulos.
- **Volver**: Alt+←, el botón «atrás» del ratón o un enlace `<a href="javascript:history.back()">↩ Volver</a>` regresan adonde estabas antes de seguir el enlace. Al llegar, la línea de destino se resalta un momento.

## 0.2.6 — 2026-11-30
- **Cada .srt con su .md**: al abrir `archivo.srt`, si ya existe `archivo.md` al lado se abre ese (con lo que hayas corregido); si no, se importa y se guarda ahí. Es una casilla en *Más*, puesta de serie.
- **Windows: «Crear Markdown con md-reader» en el botón derecho de los .srt y .vtt** del Explorador, aunque se abran con otro programa (un reproductor, por ejemplo). Se pone y se quita con su casilla en *Más*.

## 0.2.5 — 2026-11-30
- **Doble clic en un `.srt` o `.vtt`** abre md-reader importándolo como transcripción (con el tema que tengas por defecto). También desde *Abrir*.
- **Doble clic en un tema `.mdtema`** lo añade a tus temas y, si hay una transcripción abierta, ofrece aplicarlo.
- Para que Windows o el Mac asocien estos archivos hay que **volver a pasar el instalador** desde la página (no se pierde nada); las actualizaciones automáticas no cambian las asociaciones.

## 0.2.4 — 2026-11-27
- **Importar subtítulos ya no da a una persona lo que dijo otra.** Lo que no lleva nombre de hablante queda aparte y sin hablante, y nunca se junta con el párrafo de otro. Al importar se dice cuántos subtítulos no llevan nombre y se puede elegir dárselos a quien hablaba antes (para los SRT que solo ponen el nombre al cambiar de persona).
- **Arreglar a mano con el botón derecho** sobre una intervención: *Hablante de esta intervención* (otro, sin hablante o uno nuevo) y *Partir la intervención aquí*, para separar desde una palabra y dar esa parte a otra persona. Todo se deshace con Ctrl+Z.

## 0.2.3 — 2026-11-27
- **Exportar a HTML** (*Más → Exportar a HTML…*): una página web completa, con las imágenes dentro, y un **botón para cambiar entre modo claro y oscuro** (al principio sigue el del sistema y recuerda lo que elijas). Títulos con anclas, casillas, tablas, código y transcripciones con sus colores y columnas.

## 0.2.2 — 2026-11-26
- **Temas de transcripción**: guarda la colocación y los estilos de una transcripción como tema y úsalo en otras, o elígelo al importar subtítulos (y déjalo por defecto). Lo que es por hablante va por su nombre: si «JUEZA» era morada, en la próxima también.
- **Exportar e importar temas** como archivos `.mdtema`, para guardarlos o pasárselos a otra persona.

## 0.2.1 — 2026-11-26
- **Transcripciones en columnas**: el tiempo, el nombre y lo que dice, alineados. Los nombres pueden ir a la izquierda o a la derecha (con los «:» alineados), y el texto lleva sangría francesa: las líneas siguientes empiezan bajo el texto, no bajo el tiempo. La columna de los nombres se ajusta al más largo. Está en *Estilo de la transcripción → Colocación*, y es la colocación de las transcripciones nuevas.
- Al copiar con formato, una transcripción en columnas va a Word y Writer como una tabla sin bordes, para que las columnas se mantengan.

## 0.2.0 — 2026-11-26
- **Transcripciones desde subtítulos.** *Más → Importar subtítulos* lee `.srt`, `.vtt` o texto con `[hh:mm:ss] HABLANTE texto`, reconoce a los hablantes y puede juntar lo que alguien dice seguido y dejar margen.
- **Estilo de la transcripción**: tiempo, hablante y texto con su color, resaltado, fuente, tamaño, negrita, cursiva, subrayado y mayúsculas; cada opción **para todos o por hablante**. La colocación (salto tras el tiempo, sangría, separador, margen) es la misma para todas las intervenciones. Un cambio se ve al momento en toda la transcripción y se deshace con un solo Ctrl+Z.
- El lector entiende un bloque `<style>` con clases dentro del documento (color, fuente, tamaño, margen, ocultar, mayúsculas), y copiar con formato lleva también fuentes, tamaños y márgenes.

## 0.1.10 — 2026-11-24
- **Actualizador común de py-installer 1.3.0**, el mismo que cam-ui y widget-arena: misma ventana de Actualizaciones (con novedades, «volver a la versión anterior» y, abajo, la versión del actualizador), mismo «avisar al abrir», «actualizar sin preguntar» y «vigilar sola», y el mismo atajo secreto **Ctrl+Shift+Alt+F12** desde cualquier ventana.
- Nunca se reinicia para actualizarse con cambios sin guardar: espera a que guardes.

## 0.1.9 — 2026-11-24
- El atajo secreto de las actualizaciones, **Ctrl+Shift+Alt+F12** (con o sin la tecla Win), funciona desde la ventana principal: abre «Actualizaciones» con la casilla «Vigilar sola, sin avisos» ya visible. Antes solo valía con esa ventana delante.

## 0.1.8 — 2026-11-23
- En el lector, el **doble clic ya no cambia al editor**: selecciona la palabra, como en cualquier lector. Para editar en ese sitio, `Ctrl+E`.

## 0.1.7 — 2026-11-23
- Copiar con formato a Writer (y Word): la línea bajo los títulos y las líneas `---` salen finas, ya no dobles y gruesas.
- Los títulos copiados mantienen la negrita y su tamaño.

## 0.1.6 — 2026-11-23
- **Pegar desde Word, Writer, Google Docs o una web.** `Ctrl+V` convierte lo copiado en Markdown: títulos, negrita, cursiva, subrayado, tachado, colores, resaltado, listas (también las de Word, con sus niveles), casillas, tablas, citas, código y enlaces. Funciona en el editor y también en el lector (lo pegado va detrás del párrafo donde estás).
- `Ctrl+Shift+V` pega solo el texto, sin convertir.
- Copiar con formato y volver a pegar deja el mismo Markdown.

## 0.1.5 — 2026-11-23
- **HTML dentro del Markdown.** `<span style="color:red">`, `<del>`, `<u>`, `<mark>`, `<sub>`, `<sup>`, `<br>`, `<div align="center">`… ya se ven con su formato en lugar de las etiquetas. Los comentarios `<!-- -->` no se muestran. Nada se ejecuta (ni scripts ni estilos de página).
- Copiar con formato conserva los colores, el subrayado y el centrado.
- En el editor, las etiquetas HTML salen en gris.

## 0.1.4 — 2026-11-23
- **Copiar con formato** para pegar en Word, Writer, correo…:
  - En el lector, `Ctrl+C` copia lo seleccionado con su formato (títulos, negrita, cursiva, tachado, listas, casillas, tablas, código, citas, enlaces, imágenes y líneas). Donde no se admite formato (Bloc de notas…) se pega como texto normal.
  - En el editor, `Ctrl+C` sigue copiando el Markdown; con el botón derecho, *Copiar con formato*.
  - *Más ▸ Copiar todo con formato*: el documento entero, listo para pegar.

## 0.1.3 — 2026-11-22
- **Ya no se come saltos de línea.** Cada salto de línea del texto se respeta (como en Obsidian o en los comentarios de GitHub). Una lista numerada se reconoce aunque vaya pegada a una línea de texto o empiece por un número distinto de 1. Para el Markdown estricto: *Más ▸ Respetar los saltos de línea*.
- Los párrafos vuelven a tener su separación.
- **Guía de formatos** (`F1`, o *Más ▸ Guía de formatos*): cada formato con cómo se escribe y cómo se ve.
- **Botón derecho** sobre lo seleccionado, en el editor o en el lector: negrita, cursiva, tachado, código, enlace, títulos, listas, casillas, cita o bloque de código. Si ya lo tiene, lo quita. Se deshace con `Ctrl+Z`.
- `Ctrl+K` en el editor: enlace.

## 0.1.2 — 2026-11-22
- **Un poco de edición en el lector**:
  - Clic en una casilla de tarea (☐/☑) para marcarla o desmarcarla: cambia `[ ]` ↔ `[x]` en el texto, queda «sin guardar» como cualquier edición y se deshace con `Ctrl+Z`.
  - **Doble clic** en cualquier parte del lector: abre el editor con el cursor en esa línea del Markdown (en modo Dual, sin cambiar de modo).

## 0.1.1 — 2026-11-21
- **Abre los .md con doble clic**: el instalador añade md-reader al «Abrir con» de los .md y .markdown (Windows y macOS). En Windows, para que se abran siempre con él: clic derecho ▸ Abrir con ▸ Elegir otra aplicación ▸ md-reader ▸ «Usar siempre».
- En macOS, md-reader abre el archivo con el que lo lanzas (doble clic, «Abrir con» o arrastrándolo al icono).
- El instalador se llama ahora como el programa: md-reader-instalar.cmd / md-reader-instalar-macos.zip.

## 0.1.0 — 2026-11-21
- Primera versión: lee Markdown con formato (títulos, listas, tareas, tablas, código, citas, enlaces, imágenes), en modo claro u oscuro.
- Tres modos: lector, editor (el texto Markdown tal cual) y dual (los dos a la vez; lo que escribes se ve al momento). `Ctrl+E` cambia entre lector y editor.
- Índice lateral, buscar, zoom, recientes, recarga automática si el archivo cambia fuera.
- Instalador de un clic y actualizaciones automáticas (py-installer).
- «Acerca de» con una pequeña demo del modo Dual que se escribe sola, y apoyo en Ko-fi.
- Página propia con demo en vivo, descarga según tu sistema y ES/EN.
