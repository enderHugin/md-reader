# capturas.py
"""Las fotos de la ficha de la Microsoft Store, en Windows: el programa en modo tienda (store.txt), con documentos inventados.
Cada foto, en un proceso aparte:  python capturas.py <carpeta con md_reader.py y store.txt> <salida> [una]
Deja 1920x1080: la ventana entera, con su barra de titulo, en una pantalla de 1920x1080 con la barra de tareas escondida."""
import ctypes
import os
import subprocess
import sys
import time

AQUI = os.path.dirname(os.path.abspath(__file__))
APP, SALE = sys.argv[1], sys.argv[2]
NOTAS = r"C:\Notas"                              # (asi la barra enseña una carpeta corta, sin datos de nadie)
PLAN = '# Ruta por la costa en bicicleta\n\nCuatro días de **ruta tranquila** junto al mar, con paradas para comer y dormir. Las distancias son *aproximadas* y se pueden acortar si hace viento.\n\n## Etapas\n\n| Día | Tramo | Kilómetros | Desnivel |\n|:--|:--|--:|--:|\n| 1 | Puerto viejo → Faro norte | 42 | 310 m |\n| 2 | Faro norte → Cala de las Dunas | 38 | 220 m |\n| 3 | Cala de las Dunas → Pueblo alto | 51 | 640 m |\n| 4 | Pueblo alto → Puerto viejo | 35 | 150 m |\n\n## Qué llevar\n\n- [x] Cámaras de repuesto y parches\n- [x] Bomba pequeña y llaves Allen\n- [ ] Luces delantera y trasera\n- [ ] Crema solar y gorra\n- Ropa de abrigo para la noche del día 3\n\n> Consejo: sal temprano el día 3. La subida al pueblo alto tiene poca sombra después de las doce.\n\n## Presupuesto\n\n1. Alojamiento: tres noches en albergues\n2. Comidas: menú del día en ruta\n3. Vuelta en tren si llueve\n\n```\nTotal estimado por persona: 180 €\n```\n\n## Enlaces útiles\n\n- [Volver a las etapas](#etapas)\n- Previsión del tiempo antes de salir\n'
FOTOS = {  # nombre: (documento, tema, modo, indice)
    "1 claro": ("Plan de viaje.md", "claro", "ver", True),
    "2 oscuro": ("Plan de viaje.md", "oscuro", "ver", True),
    "3 dual": ("Plan de viaje.md", "oscuro", "dividido", False),
    "4 transcripcion": ("Entrevista.md", "claro", "ver", False),
}

class MODO(ctypes.Structure):                  # DEVMODEW, para poner la pantalla a 1920x1200
    _fields_ = [("nombre", ctypes.c_wchar * 32), ("v1", ctypes.c_ushort), ("v2", ctypes.c_ushort), ("tam", ctypes.c_ushort),
                ("extra", ctypes.c_ushort), ("campos", ctypes.c_ulong), ("x", ctypes.c_long), ("y", ctypes.c_long),
                ("orient", ctypes.c_ulong), ("fijo", ctypes.c_ulong), ("color", ctypes.c_short), ("dup", ctypes.c_short),
                ("yres", ctypes.c_short), ("tt", ctypes.c_short), ("col", ctypes.c_short), ("forma", ctypes.c_wchar * 32),
                ("ppp", ctypes.c_ushort), ("bits", ctypes.c_ulong), ("ancho", ctypes.c_ulong), ("alto", ctypes.c_ulong),
                ("flags", ctypes.c_ulong), ("hz", ctypes.c_ulong), ("resto", ctypes.c_ulong * 8)]


def pantalla():
    u = ctypes.windll.user32
    modos, i, d = set(), 0, MODO()
    d.tam = ctypes.sizeof(MODO)
    while u.EnumDisplaySettingsW(None, i, ctypes.byref(d)):
        modos.add((d.ancho, d.alto))
        i += 1
    print("pantalla: modos", sorted(modos)[-8:], flush=True)
    for w, h in ((1920, 1080),):
        if (w, h) in modos:
            u.EnumDisplaySettingsW(None, -1, ctypes.byref(d))
            d.ancho, d.alto, d.campos = w, h, 0x80000 | 0x100000
            print("pantalla: %dx%d ->" % (w, h), u.ChangeDisplaySettingsW(ctypes.byref(d), 0), flush=True)
            break
    # la barra de tareas, escondida (se oculta sola): la ventana ocupa la pantalla entera

    class BARRA(ctypes.Structure):
        _fields_ = [("tam", ctypes.c_ulong), ("hwnd", ctypes.c_void_p), ("msg", ctypes.c_uint), ("borde", ctypes.c_uint),
                    ("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long), ("param", ctypes.c_ssize_t)]
    b = BARRA()
    b.tam = ctypes.sizeof(BARRA)
    b.hwnd = u.FindWindowW("Shell_TrayWnd", None)
    b.param = 1                                   # ABS_AUTOHIDE
    print("barra de tareas oculta:", ctypes.windll.shell32.SHAppBarMessage(10, ctypes.byref(b)), flush=True)
    time.sleep(3)


if len(sys.argv) < 4:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    pantalla()
    print("pantalla:", ctypes.windll.user32.GetSystemMetrics(0), "x", ctypes.windll.user32.GetSystemMetrics(1), flush=True)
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
os.makedirs(NOTAS, exist_ok=True)
open(os.path.join(NOTAS, "Plan de viaje.md"), "w", encoding="utf-8").write(PLAN)
if doc == "Entrevista.md":                      # la transcripcion, como la importa md-reader (colores y columnas de serie)
    srt = open(os.path.join(AQUI, "Entrevista.srt"), encoding="utf-8").read()
    md, _ = m.build_transcript(m.group_cues(m.detect_speakers(m.parse_subtitles(srt))), title="Entrevista: el reloj de la plaza")
    open(os.path.join(NOTAS, doc), "w", encoding="utf-8").write(md)
ruta = os.path.join(NOTAS, doc)

root = tk.Tk(className="md-reader")
app = m.App(root, ruta)
app.cfg["toc"] = indice
app.set_zoom(1.2)                               # (la tienda enseña las fotos en pequeño)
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
