# capturas.py
"""Las fotos de la ficha de la Microsoft Store, en Windows: el programa en modo tienda (store.txt), con documentos inventados.
Cada foto, en un proceso aparte:  python capturas.py <carpeta con md_reader.py y store.txt> <salida> [una]
Deja 1920x1080: la ventana entera, con su barra de titulo (la pantalla tiene que ser mas grande: 1920x1200)."""
import ctypes
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
APP, SALE = sys.argv[1], sys.argv[2]
FOTOS = {  # nombre: (documento, tema, modo, indice)
    "1 claro": ("Plan de viaje.md", "claro", "ver", True),
    "2 oscuro": ("Plan de viaje.md", "oscuro", "ver", True),
    "3 dual": ("Plan de viaje.md", "oscuro", "dividido", False),
    "4 transcripcion": ("Entrevista.md", "claro", "ver", False),
}

if len(sys.argv) < 4:
    os.makedirs(SALE, exist_ok=True)
    for n in FOTOS:
        r = subprocess.run([sys.executable, __file__, APP, SALE, n], timeout=120)
        print(n, "->", "bien" if r.returncode == 0 else "MAL %d" % r.returncode, flush=True)
    sys.exit(0)

ctypes.windll.shcore.SetProcessDpiAwareness(2)
sys.path.insert(0, APP)
import tkinter as tk  # noqa: E402
import md_reader as m  # noqa: E402
from PIL import ImageGrab  # noqa: E402

assert m.STORE, "md_reader.py no se sabe de la tienda (falta store.txt)"
doc, tema, modo, indice = FOTOS[sys.argv[3]]
if doc == "Entrevista.md":                      # la transcripcion, como la importa md-reader (colores y columnas de serie)
    srt = open(os.path.join(AQUI, "Entrevista.srt"), encoding="utf-8").read()
    md, _ = m.build_transcript(m.group_cues(m.detect_speakers(m.parse_subtitles(srt))), title="Entrevista: el reloj de la plaza")
    open(os.path.join(SALE, doc), "w", encoding="utf-8").write(md)
    ruta = os.path.join(SALE, doc)
else:
    ruta = os.path.join(AQUI, doc)

root = tk.Tk(className="md-reader")
app = m.App(root, ruta)
app.cfg["toc"] = indice
app.set_theme(tema)
app.set_mode(modo)


def pump(s):
    t = time.time() + s
    while time.time() < t:
        root.update()
        time.sleep(0.02)


class R(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


def marco():
    """Lo que ocupa la ventana en pantalla, con su barra de titulo y sin la sombra."""
    root.update()
    h = ctypes.windll.user32.GetAncestor(root.winfo_id(), 2)
    r = R()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(h, 9, ctypes.byref(r), ctypes.sizeof(r))
    return r.l, r.t, r.r, r.b


w, h, x, y = 1920, 1080, 0, 0
for _ in range(5):                              # la ventana por fuera, exactamente 1920x1080, en la esquina de arriba a la izquierda
    root.geometry("%dx%d+%d+%d" % (w, h, x, y))
    pump(0.6)
    l, t, r_, b = marco()
    if (r_ - l, b - t, l, t) == (1920, 1080, 0, 0):
        break
    w += 1920 - (r_ - l)
    h += 1080 - (b - t)
    x -= l
    y -= t
root.lift()
root.attributes("-topmost", True)
pump(3)
l, t, r_, b = marco()
im = ImageGrab.grab(bbox=(l, t, l + 1920, t + 1080), all_screens=True)
im.save(os.path.join(SALE, "md-reader %s.png" % sys.argv[3]))
print("   ventana", (l, t, r_, b), "foto", im.size)
root.destroy()
