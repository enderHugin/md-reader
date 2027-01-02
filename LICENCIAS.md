<!-- LICENCIAS.md -->
# Licencias de md-reader y de lo que lleva dentro

md-reader es de enderHugin, con licencia MIT (archivo `LICENSE`). El paquete de la Microsoft Store lleva dentro también estas piezas ajenas. Todas permiten venderlas dentro de un programa, siempre que vayan con su aviso de licencia. El paquete copia esos avisos en `app/licencias/`.

| Pieza | Para qué | Licencia | ¿Se puede vender? |
|---|---|---|---|
| Python 3.12 | ejecuta md-reader | PSF License | Sí, con su aviso |
| Tcl/Tk 8.6 | las ventanas (tkinter) | licencia BSD de Tcl/Tk (`license.terms`) | Sí, con su aviso |
| markdown-it-py | lee el Markdown | MIT | Sí, con su aviso |
| mdurl (la usa markdown-it-py) | enlaces dentro del Markdown | MIT | Sí, con su aviso |
| Pillow | el icono y las imágenes | MIT-CMU (HPND) | Sí, con su aviso |

**App de Android** (la de la página y la de Google Play): no lleva Python ni Tk. Lleva markdown-it, la misma forma de leer el Markdown en JavaScript, con las piezas que van dentro de su archivo `markdown-it.min.js`. Sus avisos van en la app (pantalla «Acerca de y licencias») y en `android/web/LICENCIAS-terceros.txt`.

| Pieza | Para qué | Licencia | ¿Se puede vender? |
|---|---|---|---|
| markdown-it 14.5 | lee el Markdown | MIT | Sí, con su aviso |
| entities 4.5 (dentro de markdown-it) | las entidades HTML (`&amp;`…) | BSD-2-Clause | Sí, con su aviso |
| linkify-it, mdurl, punycode.js, uc.micro (dentro de markdown-it) | enlaces y tablas de caracteres | MIT | Sí, con su aviso |

**Dibujos, letras y música:**
- El icono es propio de md-reader (también el de Android, hecho con el mismo dibujo).
- Las letras son las del sistema: no va ninguna dentro.
- No hay música ni sonidos.

**Cuándo se revisa esta lista:** al añadir una librería, una letra o un dibujo que no sea propio, antes de publicar.
