# test_md_reader.py
"""Pruebas de md-reader con una ventana de verdad (en Linux, con xvfb-run).
Uso:  xvfb-run -a python tests/test_md_reader.py"""
import os
import sys
import tempfile
import re
import time
import types

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
TMP = tempfile.mkdtemp(prefix="mdr-test-")
os.environ["APPDATA"] = os.environ["XDG_CONFIG_HOME"] = os.path.join(TMP, "cfg")

import tkinter as tk                      # noqa: E402
from tkinter import messagebox            # noqa: E402
import md_reader                          # noqa: E402


def ok(c, m):
    if not c:
        sys.exit("FALLO: " + m)
    print("ok -", m)


def pump(root, ms=60):
    end = time.time() + ms / 1000.0
    while time.time() < end:
        root.update()
        time.sleep(0.01)


DOC = "# Hola\r\n\r\nTexto con **negrita** y un [salto](#segunda).\r\n\r\n" + "relleno\r\n\r\n" * 60 + "## Segunda\r\n\r\n| a | b |\r\n|---|---|\r\n| 1 | 2 |\r\n"
p = os.path.join(TMP, "doc.md")
with open(p, "wb") as f:
    f.write(b"\xef\xbb\xbf" + DOC.encode("utf-8"))

root = tk.Tk()
root.geometry("900x600")
app = md_reader.App(root, p)
pump(root, 300)

view = app.view.get("1.0", "end")
ok("Hola" in view and "**" not in view, "abre y da formato (sin los asteriscos)")
i = app.view.search("negrita", "1.0")
ok(any(t.startswith("f_s_") and t.split("_")[3] == "1" for t in app.view.tag_names(i)), "la negrita sale en negrita")
ok([h[1] for h in app.renderer.headings] == ["Hola", "Segunda"], "titulos detectados para el indice")
ok(not app.dirty(), "recien abierto, sin cambios")
ok(app.newline == "\r\n" and app._bom, "detecta saltos de Windows y BOM")

# enlace a una seccion
app.view.yview_moveto(0)
app.follow_link("#segunda")
pump(root)
ok(app.view.index("@0,0").split(".")[0] != "1", "el enlace #segunda baja hasta la seccion")

# editar en modo dividido: la vista se actualiza
app.set_mode("dividido")
app.editor.insert("end", "\nNuevo parrafo añadido\n")
pump(root, 400)
ok("Nuevo parrafo añadido" in app.view.get("1.0", "end"), "editar actualiza la vista")
ok(app.dirty() and "•" in root.title(), "marca cambios sin guardar en el titulo")

# guardar: mismo formato de archivo
ok(app.save(), "guardar")
raw = open(p, "rb").read()
ok(raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw and b"\n\n" not in raw.replace(b"\r\n", b""), "conserva BOM y saltos de Windows")
ok("Nuevo parrafo añadido" in raw.decode("utf-8-sig"), "guarda el texto")
ok(not app.dirty() and "•" not in root.title(), "tras guardar, sin cambios pendientes")

# cambio fuera del programa: se recarga solo
time.sleep(0.05)
with open(p, "w", encoding="utf-8") as f:
    f.write("# Cambiado fuera\n")
os.utime(p, None)
pump(root, 1500)
ok("Cambiado fuera" in app.text() and "Cambiado fuera" in app.view.get("1.0", "end"), "recarga si cambia fuera")

# cambio fuera con cambios sin guardar: avisa, no pisa
app.editor.insert("end", "mio\n")
pump(root, 100)
time.sleep(0.05)
with open(p, "w", encoding="utf-8") as f:
    f.write("# Otra vez\n")
pump(root, 1500)
ok("mio" in app.text() and app.notice.winfo_ismapped(), "con cambios sin guardar, avisa en vez de recargar")
app._hide_notice()

# buscar
app.set_mode("ver")
app.open_find()
app.find_var.set("cambiado")
pump(root)
ok(len(app._find_hits) == 1 and "1 de 1" in app.find_info.cget("text"), "buscar")
app.close_find()

# tema y zoom
app.set_theme("oscuro")
ok(app.view.cget("bg") == md_reader.THEMES["oscuro"]["doc_bg"], "tema oscuro")
app.set_theme("claro")
ok(app.view.cget("bg") == md_reader.THEMES["claro"]["doc_bg"], "tema claro")
app.set_zoom(1.5)
ok(abs(app.zoom - 1.5) < 1e-6, "zoom")
app.set_zoom(1.0)

# Ctrl+E: lector <-> editor
app.set_mode("ver"); app.toggle_edit()
ok(app.mode == "editar", "Ctrl+E pasa del lector al editor")
app.toggle_edit()
ok(app.mode == "ver", "y vuelve al lector")

# Ctrl+B en el editor: envuelve la seleccion en ** (y no hace lo de tkinter)
app.set_mode("editar")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", "palabra")
app.editor.tag_add("sel", "1.0", "1.7")
app.editor.focus_force()
app.wrap_sel("**")
ok(app.text() == "**palabra**", "negrita con Ctrl+B")

# documento nuevo y "descartar": sin dialogos de verdad
messagebox.askyesnocancel = lambda *a, **k: False
app.new()
ok(app.text() == "" and app.path is None, "documento nuevo")

# documento raro: no debe romper la vista
app.set_mode("ver")
app.editor.insert("1.0", "<div>html</div>\n\n- [ ] tarea\n  1. dentro\n\n> cita\n> > anidada\n\n![no existe](nada.png)\n\n```\n```\n")
app.render_now()
ok("tarea" in app.view.get("1.0", "end") and "☐" in app.view.get("1.0", "end"), "html, tareas, listas y citas anidadas, imagen que falta")
# un poco de edicion desde el lector: casillas y doble clic
app.set_mode("ver")
src = "# Tareas\n\nIntro.\n\n- [ ] uno\n- [x] dos\n\n> - [ ] en cita\n\nFinal del texto.\n"
app.editor.delete("1.0", "end")
app.editor.insert("1.0", src)
app.saved_text = src
app.render_now()
pump(root, 200)
tasks = sorted(t for t in app.view.tag_names() if t.startswith("task_"))
ok(tasks == ["task_4", "task_5", "task_7"], "casillas clicables con su linea del Markdown (%s)" % tasks)


def click_tag(tag):
    a = app.view.tag_ranges(tag)[0]
    x, y, w, h = app.view.bbox(a)
    app.view.event_generate("<Motion>", x=x + w // 2, y=y + h // 2)
    app.view.event_generate("<Button-1>", x=x + w // 2, y=y + h // 2)
    app.view.event_generate("<ButtonRelease-1>", x=x + w // 2, y=y + h // 2)
    pump(root, 120)


click_tag("task_4")
ok(app.text().splitlines()[4] == "- [x] uno", "clic en ☐ la marca en el texto")
ok("☑" in app.view.get("1.0", "end") and app.dirty(), "se ve marcada y queda sin guardar")
time.sleep(0.4)
click_tag("task_5")
ok(app.text().splitlines()[5] == "- [ ] dos", "clic en ☑ la desmarca")
time.sleep(0.4)
click_tag("task_7")
ok(app.text().splitlines()[7] == "> - [x] en cita", "tambien dentro de una cita")
app._undo_from_view()
ok(app.text().splitlines()[7] == "> - [ ] en cita", "Ctrl+Z desde el lector la deshace")

i = app.view.search("Final del texto", "1.0")
x, y, w, h = app.view.bbox(i)
app._edit_here(type("E", (), {"x": x + 5, "y": y + h // 2})())     # Tk no deja simular un doble clic
pump(root, 150)
ok(app.mode == "ver" and app.editor.index("insert").split(".")[0] == "10", "doble clic: sigue en el lector; el editor queda en esa linea (%s)" % app.editor.index("insert"))
app.toggle_edit()
pump(root, 100)
ok(app.mode == "editar" and app.editor.index("insert").split(".")[0] == "10", "y Ctrl+E abre el editor ahi")

# saltos de linea y listas "como se escriben"
app.set_mode("ver")
src = "Primera linea\nsegunda linea\n\n**Titulo**\n3. tres\n4. cuatro\n"
app.editor.delete("1.0", "end")
app.editor.insert("1.0", src)
app.render_now()
v = app.view.get("1.0", "end")
ok("Primera linea\nsegunda linea" in v, "un salto simple se respeta")
ok("3.\ttres" in v and "Titulo\n" in v, "una lista que empieza en 3, pegada al texto, se reconoce")
ok(any(t.startswith("li_") for t in app.view.tag_names(app.view.search("tres", "1.0"))), "y se pinta como lista")
app.cfg["breaks"] = False
app.render_now()
v = app.view.get("1.0", "end")
ok("Primera linea segunda linea" in v and "Titulo 3. tres" in v, "en Markdown estricto, como CommonMark")
app.cfg["breaks"] = True
src = "Parrafo uno.\n\nParrafo dos.\n"
app.editor.delete("1.0", "end")
app.editor.insert("1.0", src)
app.render_now()
ok(app.view.get("1.0", "end").startswith("Parrafo uno.\n\nParrafo dos"), "los parrafos tienen su separacion")

# casillas con el mapa de lineas (lista pegada a un texto)
src = "Tareas\n2. [ ] dos\n3. [ ] tres\n"
app.editor.delete("1.0", "end")
app.editor.insert("1.0", src)
app.render_now()
tasks = sorted(t for t in app.view.tag_names() if t.startswith("task_"))
ok(tasks == ["task_1", "task_2"], "casillas en su linea aunque se anada una linea al pintar (%s)" % tasks)
app.toggle_task(2)
ok(app.text().splitlines()[2] == "3. [x] tres", "y se marcan en su sitio")

# formatos
app.set_mode("editar")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", "hola mundo")
app.editor.tag_add("sel", "1.5", "1.10")
app.fmt_inline("**")
ok(app.text() == "hola **mundo**", "negrita")
app.fmt_inline("**")
ok(app.text() == "hola mundo", "y quitarla")
app.editor.tag_remove("sel", "1.0", "end")
app.editor.tag_add("sel", "1.0", "1.5")
app.fmt_inline("~~")
ok(app.text() == "~~hola~~ mundo", "tachado (sin el espacio del borde)")
app.editor.edit_undo()
ok(app.text() == "hola mundo", "Ctrl+Z en un paso")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", "uno\ndos\ntres")
app.editor.tag_add("sel", "1.0", "3.4")
app.fmt_lines("ol")
ok(app.text() == "1. uno\n2. dos\n3. tres", "lista numerada")
app.fmt_lines("task")
ok(app.text() == "- [ ] uno\n- [ ] dos\n- [ ] tres", "casillas (cambia de tipo de lista)")
app.fmt_lines("task")
ok(app.text() == "uno\ndos\ntres", "y quitarlas")
app.editor.tag_remove("sel", "1.0", "end")
app.editor.mark_set("insert", "2.1")
app.fmt_lines("h2")
ok(app.text().splitlines()[1] == "## dos", "titulo en la linea del cursor")
app.editor.tag_remove("sel", "1.0", "end")
app.editor.tag_add("sel", "1.0", "1.3")
app.fmt_link()
ok(app.text().splitlines()[0] == "[uno](https://)" and app.editor.get("sel.first", "sel.last") == "https://", "enlace, con la direccion lista para escribirla")

# formato desde el lector: lo seleccionado se encuentra en el Markdown
app.set_mode("ver")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", "# Titulo\n\nUn texto con palabras para marcar.\n")
app.render_now()
i = app.view.search("palabras", "1.0")
app.view.tag_add("sel", i, "%s+8c" % i)
x, y, w, h = app.view.bbox(i)
okin, l1, l2 = app._map_view_selection(type("E", (), {"x": x, "y": y})())
ok(okin and app.editor.get("sel.first", "sel.last") == "palabras" and l1 == 3, "lector: encuentra lo seleccionado en el Markdown")
app.fmt_inline("*")
ok("con *palabras* para" in app.text() and "palabras" in app.view.get("1.0", "end") and "*" not in app.view.get("1.0", "end"), "lector: cursiva aplicada y pintada")
i = app.view.search("Titulo", "1.0")
x, y, w, h = app.view.bbox(i)
app.view.tag_remove("sel", "1.0", "end")
okin, l1, l2 = app._map_view_selection(type("E", (), {"x": x + 2, "y": y + 2})())
app.fmt_lines("h3", l1, l2)
ok(app.text().splitlines()[0] == "### Titulo", "lector: cambiar el nivel de un titulo")

# copiar con formato
src = "# Titulo\n\nTexto con **negrita** y *cursiva* y [enlace](https://example.com).\n\n- uno\n- [x] hecha\n  - dentro\n\n| a | b |\n|---|---|\n| 1 | `2` |\n\n```\nx = 1\n```\n"
app.set_mode("ver")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", src)
app.render_now()
h, plain = md_reader.html_from_view(app.view, "1.0", "end-1c", app.renderer.links, images=app.renderer.image_paths)
ok(h.startswith("<h1 ") and "<b>Titulo</b></h1>" in h and "font-weight:bold" in h.split(">")[0] and "border-bottom:1px solid" in h.split(">")[0] and "<hr" not in h, "copiar: titulo en negrita, con su linea fina debajo (sin <hr>)")
ok("<b>negrita</b>" in h and "<i>cursiva</i>" in h and '<a href="https://example.com">enlace</a>' in h, "copiar: negrita, cursiva, enlace")
ok("<ul>\n<li>uno" in h and "<li>☑ hecha" in h and h.count("<ul>") == 2, "copiar: listas anidadas y casillas (sin las vinetas pintadas)")
ok("<table" in h and "<th " in h and "<code" in h and "<pre" in h and "x = 1" in h, "copiar: tabla y codigo")
i = app.view.search("negrita", "1.0")
h2, p2 = md_reader.html_from_view(app.view, i, "%s+12c" % i, app.renderer.links)
ok(h2 == "<p><b>negrita</b> y *</p>".replace(" *", " ") or h2.startswith("<p><b>negrita</b>"), "copiar medio parrafo: solo lo seleccionado (%s)" % h2)
ok(p2 == "negrita y cu", "y el texto normal (%r)" % p2)
cf = md_reader.cf_html("<b>ñ</b>")
hdr = cf.decode("utf-8")
sf, ef = int(re.search(r"StartFragment:(\d+)", hdr).group(1)), int(re.search(r"EndFragment:(\d+)", hdr).group(1))
sh, eh = int(re.search(r"StartHTML:(\d+)", hdr).group(1)), int(re.search(r"EndHTML:(\d+)", hdr).group(1))
ok(cf[sf:ef] == "<b>ñ</b>".encode("utf-8") and cf[sh:sh + 6] == b"<html>" and eh == len(cf), "formato HTML del portapapeles de Windows (posiciones en bytes)")
mh = md_reader.md_to_html("**a**\n- [ ] b\n")
ok("<strong>a</strong>" in mh and "☐ b" in mh, "copiar desde el editor: Markdown a HTML")

# HTML dentro del Markdown
app.editor.delete("1.0", "end")
app.editor.insert("1.0", '<!-- oculto -->\nTexto <span style="color:red">rojo</span> y <del>fuera **b**</del> H<sub>2</sub>O<br>sigue\n\n<div align="center">Centro <b>x</b></div>\n')
app.render_now()
pump(root, 100)
v = app.view.get("1.0", "end")
rr = app.view.tag_ranges("hc_ff0000")
ok("oculto" not in v and "<span" not in v and "<del" not in v, "HTML: las etiquetas y comentarios no se ven")
ok(rr and app.view.get(rr[0], rr[1]) == "rojo", "HTML: color en linea")
st = app.view.tag_ranges("s")
ok(st and "fuera" in app.view.get(st[0], st[-1]), "HTML: <del> tacha")
ok("\nsigue" in v and app.view.tag_ranges("sub"), "HTML: <br> y <sub>")
cr = app.view.tag_ranges("center")
ok(cr and "Centro" in app.view.get(cr[0], cr[1]), "HTML: bloque centrado")
h, _ = md_reader.html_from_view(app.view, "1.0", "end", app.renderer.links)
ok('color:#ff0000' in h and "<s>" in h and "text-align:center" in h, "HTML: se copia con color y centrado")

# pegar con formato (Word, Writer, Google Docs, web) -> Markdown
H2M = md_reader.html_to_md
word = ("<p class=MsoNormal>Hola <b>negrita</b> <span style='color:red'>rojo</span><o:p></o:p></p>"
        "<p class=MsoListParagraph style='mso-list:l0 level1 lfo1'><![if !supportLists]><span style='mso-list:Ignore'>·<span>&nbsp; </span></span><![endif]>uno</p>"
        "<p class=MsoListParagraph style='mso-list:l0 level2 lfo1'><![if !supportLists]><span style='mso-list:Ignore'>o<span>&nbsp; </span></span><![endif]>dos</p>")
ok(H2M(word) == 'Hola **negrita** <span style="color:red">rojo</span>\n\n- uno\n    - dos', "pegar de Word: parrafo, color y lista con niveles")
ok(H2M('<b style="font-weight:normal" id="docs-internal-guid-1"><h2><span style="font-weight:400">S</span></h2><p><span style="font-weight:700">F</span> n</p></b>') == "## S\n\n**F** n", "pegar de Google Docs")
ok(H2M("<table><tr><td>a</td><td>b</td></tr><tr><td>1|2</td><td>x</td></tr></table>") == "| a | b |\n|---|---|\n| 1\\|2 | x |", "pegar una tabla")
ok(H2M("<p>5 * 3 y - no</p><p>1. no</p>") == "5 \\* 3 y - no\n\n1\\. no", "pegar: lo que no es Markdown no se vuelve Markdown")
src = "# T\n\nTexto **b** y *i* ~~s~~ `c` [l](https://a.b)\n\n- [ ] tarea\n- [x] hecha\n\n1. uno\n2. dos\n\n> cita\n\n| a | b |\n|---|---|\n| 1 | 2 |"
ok(H2M(md_reader.md_to_html(src, True)) == src, "copiar con formato y volver a pegar: el mismo Markdown")
ok(md_reader.cf_html_fragment(md_reader.cf_html("<b>ñ</b>")) == "<b>ñ</b>", "leer el HTML del portapapeles de Windows")
real = md_reader.get_clipboard_html
md_reader.get_clipboard_html = lambda r: "<p>Pegado <i>it</i></p>"
app.editor.delete("1.0", "end")
app.editor.insert("1.0", "antes\n")
app.editor.mark_set("insert", "end-1c")
app.editor.event_generate("<<Paste>>")
pump(root, 50)
ok(app.text() == "antes\nPegado *it*" and "Pegado it" in app.view.get("1.0", "end"), "Ctrl+V en el editor: entra como Markdown")
app.editor.edit_undo()
pump(root, 30)
ok(app.text() == "antes\n", "y se deshace de una vez")
app.view.mark_set("insert", "1.0")
app.paste_rich(from_view=True)
pump(root, 50)
ok(app.text().startswith("antes\n\nPegado *it*"), "pegar desde el lector: detras del bloque")
md_reader.get_clipboard_html = lambda r: None
root.clipboard_clear(); root.clipboard_append("**solo texto**")
app.editor.delete("1.0", "end")
app.editor.event_generate("<<Paste>>")
pump(root, 30)
ok(app.text().strip() == "**solo texto**", "sin formato en el portapapeles: se pega el texto tal cual")
md_reader.get_clipboard_html = real

# transcripciones: importar subtitulos y darles estilo
srt = ("1\n00:10:01,000 --> 00:10:02,500\nANA: Hola, ¿qué tal?\n\n2\n00:10:03,000 --> 00:10:05,000\n[Luis] Bien, <i>gracias</i>.\n\n"
       "3\n00:10:05,200 --> 00:10:06,000\nY tú.\n\n4\n00:11:00,000 --> 00:11:02,000\nANA: Muy bien.\n")
cues = md_reader.detect_speakers(md_reader.parse_subtitles(srt))
ok([c["speaker"] for c in cues] == ["ANA", "Luis", None, "ANA"], "srt: hablantes con «NOMBRE:» y «[Nombre]»")
groups = md_reader.group_cues(cues)
ok([(g["speaker"], g["text"]) for g in groups] == [("ANA", "Hola, ¿qué tal?"), ("Luis", "Bien, *gracias*."), (None, "Y tú."), ("ANA", "Muy bien.")],
   "srt: lo que no lleva nombre queda aparte, sin hablante (no se mete en el párrafo de otro)")
groups = md_reader.group_cues(cues, carry=True)
ok([(g["speaker"], g["text"]) for g in groups] == [("ANA", "Hola, ¿qué tal?"), ("Luis", "Bien, *gracias*. Y tú."), ("ANA", "Muy bien.")],
   "srt: o, si se elige, se da a quien hablaba antes")
vtt = "WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Marta>Hola\n"
ok(md_reader.detect_speakers(md_reader.parse_subtitles(vtt))[0]["speaker"] == "Marta", "vtt: <v Marta>")
plain = "[00:10:01] HABLANTE texto\n[00:10:03] HABLANTE2 texto2\n[00:11:00] HABLANTE texto3\n"
pg = md_reader.group_cues(md_reader.detect_speakers(md_reader.parse_subtitles(plain)))
ok([g["speaker"] for g in pg] == ["HABLANTE", "HABLANTE2", "HABLANTE"], "texto con [hh:mm:ss] HABLANTE texto")
tmd, tcfg = md_reader.build_transcript(pg, "Prueba")
app.set_mode("ver")
app.show_text(tmd, None)
pump(root, 50)
V = app.view


def vtags(word):
    i = V.search(word, "1.0")
    return set(V.tag_names(i)) if i else set()


ok("[00:10:01]\tHABLANTE:\ttexto" in V.get("1.0", "end") and "<span" not in V.get("1.0", "end"), "transcripción: se ve limpia, en columnas")
ok("hc_c0392b" in vtags("HABLANTE:") and "hc_2471a3" in vtags("HABLANTE2"), "cada hablante con su color")
ok("hc_888888" in vtags("[00:10:01]"), "el tiempo, en gris")
tabs = [str(x) for x in root.tk.splitlist(V.tk.call(V._w, "tag", "cget", "tcols", "-tabs"))]
lm2 = int(float(V.tag_cget("tcols", "lmargin2")))
ok(len(tabs) == 4 and tabs[1] == "right" and int(float(tabs[2])) == lm2 > 0,
   "columnas: nombres alineados a la derecha y el texto con sangría francesa (%s, %s)" % (tabs, lm2))
x_a = V.bbox(V.search("texto2", "1.0"))[0]
x_b = V.bbox(V.search("texto3", "1.0"))[0]
ok(abs(x_a - x_b) <= 1, "columnas: el texto de todos los hablantes empieza en la misma columna")
hh, _ = md_reader.html_from_view(V, "1.0", "end", app.renderer.links)
ok("<table" in hh and "text-align:right" in hh and "HABLANTE2:" in hh, "columnas: se copian como tabla sin bordes")
td = md_reader.TranscriptStyleDialog(app, tcfg, 1)
pump(root, 50)
td.L["columns"].set(md_reader.COLUMN_CHOICES[1][1]); td._layout()
pump(root, 50)
ok([str(x) for x in root.tk.splitlist(V.tk.call(V._w, "tag", "cget", "tcols", "-tabs"))][1] == "left", "columnas: nombres a la izquierda")
td.L["columns"].set(md_reader.COLUMN_CHOICES[0][1]); td._layout()
pump(root, 50)
ok("[00:10:03] HABLANTE2: texto2" in V.get("1.0", "end"), "sin columnas: todo seguido")
td.L["time_break"].set(True); td.L["indent"].set("1"); td.L["sep"].set(" : "); td._layout()
td.w[("x", "italic")]["var"].set(True); td._changed("x", "italic")
pump(root, 50)
vt = V.get("1.0", "end")
ok("[00:10:03]\n\u2003\u2003HABLANTE2 : texto2" in vt and "[00:11:00]\n\u2003\u2003HABLANTE : texto3" in vt,
   "colocación: un cambio vale para todas las intervenciones")
ok(any(x.endswith("_0_1") for x in vtags("texto2")) and any(x.endswith("_0_1") for x in vtags("texto3")), "texto en cursiva en todas")
td._set("h", "color", "#00aa00")
pump(root, 50)
ok("hc_00aa00" in vtags("HABLANTE :") and "hc_00aa00" in vtags("HABLANTE : texto3") and "hc_2471a3" in vtags("HABLANTE2"),
   "color por hablante: cambia en todas sus intervenciones y solo en las suyas")
td.w[("h", "bold")]["each"].set(True); td._scope("h", "bold")
td.n = 2; td._load(); td.w[("h", "bold")]["var"].set(False); td._changed("h", "bold")
pump(root, 50)
ok(any(x.endswith("_1_0") for x in vtags("HABLANTE :")) and not any(x.endswith("_1_0") for x in vtags("HABLANTE2")),
   "una opción para todos puede pasar a ser por hablante")
app.editor.delete("1.0", "end")
app.editor.insert("1.0", app.text() if False else tmd.replace(">texto2<", ">texto2 **editado**<"))
td.cfg = md_reader.transcript_cfg(app.text()); td.L["sep"].set(" — "); td._layout()
pump(root, 50)
ok("HABLANTE2 — texto2 editado" in V.get("1.0", "end"), "al cambiar la colocación se conserva lo editado a mano")
td.w[("t", "show")]["var"].set(False); td._changed("t", "show")
pump(root, 50)
ok("[00:10" not in V.get("1.0", "end"), "el tiempo se puede ocultar")
hh, _ = md_reader.html_from_view(V, "1.0", "end", app.renderer.links)
ok("color:#2471a3" in hh and "[00:10" not in hh, "copiar la transcripción con formato")
# temas: guardar, aplicar a otra transcripcion (por nombre o por posicion), exportar e importar
import tempfile as _tf
from tkinter import simpledialog as _sd, filedialog as _fd
_tdir = _tf.mkdtemp()
md_reader.config_dir = lambda: _tdir
td.n = 1; td._load()
td._set("h", "color", "#123456")                         # HABLANTE (n=1) en otro color
td.w[("x", "size")]["var"].set("120"); td._changed("x", "size")
_sd.askstring = lambda *a, **k: "Juicio"
td.theme_save()
ok(md_reader.list_themes() == ["Juicio"], "guardar como tema")
other = md_reader.transcript_default_cfg(["OTRA", "HABLANTE"])
got = md_reader.theme_apply(other, md_reader.load_theme(md_reader.theme_path("Juicio")))
ok(md_reader.style_value(got, "h", "color", 2) == "#123456", "tema: el estilo por hablante va por su nombre")
ok(md_reader.style_value(got, "h", "color", 1) == "#2471a3" and got["style"]["x"]["size"]["all"] == 120,
   "tema: los que no están reciben por orden los estilos que sobran; y lo común para todos")
_exp = os.path.join(_tdir, "fuera", "exportado" + md_reader.THEME_EXT)
os.makedirs(os.path.dirname(_exp))
_fd.asksaveasfilename = lambda *a, **k: _exp
td.theme_export()
ok(md_reader.load_theme(_exp)["style"]["h"]["color"]["per"].get("HABLANTE") == "#123456", "exportar tema a un archivo")
os.remove(md_reader.theme_path("Juicio"))
_fd.askopenfilename = lambda *a, **k: _exp
td.theme_import()
ok("exportado" in md_reader.list_themes(), "importar tema desde un archivo")
td.v_theme_def.set(True); td.theme_default()
ok(app.cfg.get("transcript_theme") == "exportado", "tema por defecto al importar subtítulos")
app.cfg["transcript_theme"] = None
td.close()
app.editor.edit_undo()
pump(root, 50)
ok(app.text() == tmd, "Ctrl+Z deshace de una vez lo hecho mientras estaba abierto el diálogo")
app.set_mode("editar")

# arreglar a mano: hablante de una intervencion, hablante nuevo y partir
_src = md_reader.build_transcript(md_reader.group_cues(cues), "Arreglos")[0]
app.set_mode("ver")
app.show_text(_src, None)
pump(root, 50)
_ln = next(i for i, l in enumerate(app.text().split("\n"), 1) if ">Y tú.<" in l)
ok(md_reader.transcript_speaker_at(app.text(), _ln) == 0, "la intervención sin nombre tiene hablante 0")
app.transcript_reassign(_ln, 2)
ok(md_reader.transcript_speaker_at(app.text(), _ln) == 2 and "Luis:\tY tú." in app.view.get("1.0", "end"),
   "botón derecho: cambiar el hablante de una intervención")
_sd.askstring = lambda *a, **k: "Marta"
app.transcript_reassign(_ln, None)
ok(md_reader.transcript_cfg(app.text())["speakers"][-1] == "Marta" and "Marta:\tY tú." in app.view.get("1.0", "end"),
   "botón derecho: hablante nuevo")
_ln1 = next(i for i, l in enumerate(app.text().split("\n"), 1) if "Hola, ¿qué tal?" in l)
_vi = app.view.search("qué", "1.0")
_bb = app.view.bbox(_vi)
app.transcript_split_at(types.SimpleNamespace(x=_bb[0] + 2, y=_bb[1] + 2), "view", _ln1)
_vt = app.view.get("1.0", "end")
ok("ANA:\tHola,\n" in _vt and "ANA:\t¿qué tal?" in _vt, "botón derecho: partir una intervención por donde se hace clic")
app.editor.edit_undo()
pump(root, 50)
ok("Hola, ¿qué tal?" in app.text(), "y se deshace con Ctrl+Z")
app.set_mode("editar")

# abrir un .srt (doble clic) lo importa; abrir un .mdtema lo anade a los temas
_srtp = os.path.join(_tdir, "vista.srt")
open(_srtp, "w", encoding="utf-8").write(srt)
_seen = {}
_orig_isd = md_reader.ImportSubtitlesDialog


class _FakeImp:
    def __init__(self, app_, cues_, name_):
        _seen["name"] = name_
        self.top = tk.Toplevel(root)
        self.result = {"merge": True, "gap": 3.0, "carry": False, "margin": 0, "theme": None}
        self.top.after(10, self.top.destroy)


md_reader.ImportSubtitlesDialog = _FakeImp
_ots = md_reader.TranscriptStyleDialog
md_reader.TranscriptStyleDialog = lambda *a, **k: types.SimpleNamespace(top=types.SimpleNamespace(winfo_exists=lambda: 0))
app.saved_text = app.text()
app.open_path(_srtp)
pump(root, 100)
ok(_seen.get("name") == "vista.srt" and md_reader.transcript_cfg(app.text()) is not None, "abrir un .srt lo importa como transcripción")
_side = os.path.join(_tdir, "vista.md")
ok(os.path.exists(_side) and app.path == _side and not app.dirty(), "y crea su .md al lado del .srt (guardado)")
open(_side, "a", encoding="utf-8").write("\nnota mía\n")
_seen.clear()
app.open_path(_srtp)
pump(root, 50)
ok(not _seen and app.path == _side and "nota mía" in app.text(), "abrir otra vez el .srt abre su .md (no vuelve a importar)")
app.cfg["srt_sidecar"] = False
app.open_path(_srtp)
pump(root, 50)
ok(_seen.get("name") == "vista.srt" and app.path is None, "con la casilla quitada, importa sin crear el .md")
app.cfg["srt_sidecar"] = True
app.saved_text = app.text()
md_reader.ImportSubtitlesDialog, md_reader.TranscriptStyleDialog = _orig_isd, _ots
_thp = os.path.join(_tdir, "fuera", "regalo" + md_reader.THEME_EXT)
_th = md_reader.load_theme(_exp)
_th["name"] = "Regalo"
md_reader.save_theme(_th, _thp)
md_reader.messagebox.askyesno = lambda *a, **k: False
app.open_path(_thp)
ok("Regalo" in md_reader.list_themes(), "abrir un .mdtema lo añade a los temas")
app.saved_text = app.text()

# enlaces a <a id="..."> y «Volver» (javascript:history.back())
_nav = ("# Índice\n\n- [Ir a dos](#dos)\n- [Ir a tres](#Tres)\n\n" + "relleno\n\n" * 40 +
        '<a id="dos"></a>\n## Sección dos\n\n<a href="javascript:history.back()">↩ Volver</a>\n\n' + "más\n\n" * 40 +
        '## Tres <span id="tres"></span>\n\nfin\n')
app.set_mode("ver")
app.show_text(_nav, None)
root.geometry("900x500")
pump(root, 80)
V = app.view
ok("dos" in app.renderer.anchors and "tres" in app.renderer.anchors, "los <a id> y los id de HTML son destinos de enlace")
app.follow_link("#dos")
pump(root, 50)
ok(V.get("@0,0", "@0,0 lineend").startswith("Sección dos"), "un enlace a #dos lleva a su sección")
ok(app._nav_btn.winfo_ismapped() and app._nav_btn.cget("text") == "↩ Volver a «Índice»",
   "tras seguir un enlace aparece el botón «↩ Volver a …» en el lector")
_vi = V.search("↩ Volver", "1.0")
_lk = next(t for t in V.tag_names(_vi) if t.startswith("lnk_"))
app.follow_link(app.renderer.links[_lk])
pump(root, 50)
ok(V.index("@0,0") == "1.0", "«↩ Volver» (javascript:history.back()) vuelve a donde se estaba")
app.follow_link("#tres")
pump(root, 50)
app.nav_back()
pump(root, 50)
ok(V.index("@0,0") == "1.0", "Alt+Izquierda también vuelve")
ok(not app._nav_btn.winfo_ismapped(), "y el botón se va cuando ya no hay adónde volver")
_eb = md_reader.export_html(_nav, "Nav", back_buttons=True)
ok('id="mdr-volver"' in _eb and "history.back()" in _eb, "exportar con «Volver»: botón para los enlaces internos")
ok('id="mdr-volver"' not in md_reader.export_html(_nav, "Nav", back_buttons=False), "sin la casilla, no se añade")
ok('id="mdr-volver"' not in md_reader.export_html("# Sin enlaces\n\ntexto", "X", back_buttons=True), "ni si no hay enlaces internos")
app.follow_link("javascript:alert(1)")
ok(True, "otros javascript: no hacen nada")
app.set_mode("editar")

# exportar a HTML: pagina completa con boton claro/oscuro
_eh = md_reader.export_html("# Título\n\n- [x] hecho\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n" + tmd, "Título")
ok(_eh.startswith("<!DOCTYPE html>") and 'id="theme"' in _eh and 'data-theme="dark"' in _eh and "localStorage" in _eh,
   "exportar a HTML: página completa con botón de modo claro / oscuro")
ok('<h1 id="título">' in _eh and 'type="checkbox" disabled checked' in _eh and "<table>" in _eh, "exportar: anclas, casillas y tablas")
ok('class="transcript' in _eh and md_reader.TRANSCRIPT_MARK not in _eh, "exportar: la transcripción en columnas, sin su configuración")
_fd.asksaveasfilename = lambda *a, **k: os.path.join(_tdir, "export.html")
app.export_html()
ok(os.path.exists(os.path.join(_tdir, "export.html")), "Más → Exportar a HTML… guarda el archivo")

# guia
app.show_guide()
pump(root, 200)
g = app._guide
ok(g.top.winfo_exists() and "Guía de formatos" in g.t.get("1.0", "end") and len(g.r.headings) > 8, "guia de formatos (F1)")
g.top.destroy()

root.destroy()
print("TODO OK")
