# hacer_msix.py
"""Hace la carpeta del paquete de la Microsoft Store de md-reader: Python, Tk y las librerias van dentro (no se baja
nada al instalar ni al usarlo). En Windows, con el mismo Python que PY:
    python tools/store/hacer_msix.py paquete md-reader.exe
Nombre, editor y autor salen de tools/store/identidad.json (los da Partner Center al reservar el nombre).
La version del paquete es la de md-reader: APP_VERSION 0.2.9 -> 0.2.9.0."""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import zipfile

PY = '3.12.10'                         # el Python del paquete; el que lo hace tiene que ser el mismo (de el sale Tk)
DEPS = ['markdown-it-py', 'pillow']
AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))


def tam(d):
    return sum(os.path.getsize(os.path.join(r, f)) for r, _d, fs in os.walk(d) for f in fs) / 1e6


def python(dst, lic):
    if sys.platform != 'win32' or '%d.%d.%d' % sys.version_info[:3] != PY:
        sys.exit('hace falta Python %s de Windows para hacer el paquete (de el sale Tk)' % PY)
    with urllib.request.urlopen('https://www.python.org/ftp/python/%s/python-%s-embed-amd64.zip' % (PY, PY), timeout=60) as r:
        zipfile.ZipFile(io.BytesIO(r.read())).extractall(dst)
    # Tk: el Python "embebido" no lo trae; sale del Python completo que hace el paquete (la misma version)
    base = sys.base_prefix
    for f in ('_tkinter.pyd', 'tcl86t.dll', 'tk86t.dll', 'zlib1.dll'):
        p = os.path.join(base, 'DLLs', f)
        if os.path.exists(p):
            shutil.copy(p, dst)
    shutil.copytree(os.path.join(base, 'Lib', 'tkinter'), os.path.join(dst, 'Lib', 'tkinter'),
                    ignore=shutil.ignore_patterns('test', '__pycache__'))
    shutil.copytree(os.path.join(base, 'tcl'), os.path.join(dst, 'tcl'),
                    ignore=shutil.ignore_patterns('tix*', '*.lib', 'demos', 'images', '__pycache__'))
    sp = os.path.join(dst, 'Lib', 'site-packages')
    subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-q', '--only-binary', ':all:', '--platform', 'win_amd64',
                           '--python-version', PY[:4], '--target', sp] + DEPS)
    pth = [f for f in os.listdir(dst) if f.endswith('._pth')][0]
    with open(os.path.join(dst, pth), 'w') as f:
        f.write('%s.zip\n.\nLib\nLib\\site-packages\n..\\app\nimport site\n' % pth[:-5])
    shutil.rmtree(os.path.join(sp, 'bin'), ignore_errors=True)
    # licencias de lo que va dentro: Python, Tcl/Tk y cada libreria
    os.makedirs(lic, exist_ok=True)
    shutil.copy(os.path.join(dst, 'LICENSE.txt'), os.path.join(lic, 'Python-LICENSE.txt'))
    for d in os.listdir(os.path.join(dst, 'tcl')):
        t = os.path.join(dst, 'tcl', d, 'license.terms')
        if os.path.exists(t):
            shutil.copy(t, os.path.join(lic, '%s-license.terms.txt' % d))
    for d in sorted(os.listdir(sp)):
        if d.endswith('.dist-info'):
            name = d.split('-')[0]
            for r, _ds, fs in os.walk(os.path.join(sp, d)):
                for f in fs:
                    if re.match(r'(LICEN[CS]E|COPYING|NOTICE|AUTHORS)', f, re.I):
                        shutil.copy(os.path.join(r, f), os.path.join(lic, '%s-%s%s' % (name, os.path.splitext(f)[0],
                                                                                         os.path.splitext(f)[1] or '.txt')))
    print('Python, Tk y librerias: %.0f MB' % tam(dst))


def dibujos(dst):
    from PIL import Image
    os.makedirs(dst)
    ico = Image.open(os.path.join(RAIZ, 'assets', 'icon.png')).convert('RGBA')

    def pon(nombre, w, h, k):
        im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        n = max(1, round(min(w, h) * k))
        im.alpha_composite(ico.resize((n, n), Image.LANCZOS), ((w - n) // 2, (h - n) // 2))
        im.save(os.path.join(dst, nombre))
    for e in (100, 200):
        pon('Square150x150Logo.scale-%d.png' % e, 150 * e // 100, 150 * e // 100, .62)
        pon('Square44x44Logo.scale-%d.png' % e, 44 * e // 100, 44 * e // 100, .9)
        pon('Wide310x150Logo.scale-%d.png' % e, 310 * e // 100, 150 * e // 100, .7)
        pon('StoreLogo.scale-%d.png' % e, 50 * e // 100, 50 * e // 100, 1)
    for n in (16, 24, 32, 48, 256):
        for x in ('', '_altform-unplated', '_altform-lightunplated'):
            pon('Square44x44Logo.targetsize-%d%s.png' % (n, x), n, n, 1)


def version():
    with open(os.path.join(RAIZ, 'md_reader.py'), encoding='utf-8') as f:
        v = re.search(r'^APP_VERSION = "(\d+)\.(\d+)\.(\d+)"', f.read(), re.M).groups()
    return '%s.%s.%s.0' % v              # la cuarta cifra la reserva la tienda (siempre 0)


def main():
    out, exe = sys.argv[1:3]
    shutil.rmtree(out, ignore_errors=True)
    os.makedirs(out)
    shutil.copy(exe, os.path.join(out, 'md-reader.exe'))
    app = os.path.join(out, 'app')
    os.makedirs(os.path.join(app, 'assets'))
    for f in ('md_reader.py', 'LICENSE', 'LICENCIAS.md', 'NOVEDADES.md'):
        shutil.copy(os.path.join(RAIZ, f), app)
    shutil.copy(os.path.join(RAIZ, 'assets', 'icon.png'), os.path.join(app, 'assets'))
    with open(os.path.join(app, 'store.txt'), 'w') as f:       # md_reader.STORE: sin actualizador ni registro
        f.write('Version de la Microsoft Store\n')
    python(os.path.join(out, 'python'), os.path.join(app, 'licencias'))
    dibujos(os.path.join(out, 'Assets'))
    with open(os.path.join(AQUI, 'identidad.json'), encoding='utf-8') as f:
        ide = json.load(f)
    with open(os.path.join(AQUI, 'AppxManifest.xml'), encoding='utf-8') as f:
        m = f.read()
    ver = version()
    for k, v in (('NOMBRE', ide['nombre']), ('EDITOR', ide['editor']), ('AUTOR', ide['autor']), ('TITULO', ide['titulo']),
                 ('VERSION', ver)):
        m = m.replace('@%s@' % k, v)
    with open(os.path.join(out, 'AppxManifest.xml'), 'w', encoding='utf-8') as f:
        f.write(m)
    print('paquete %s: %.0f MB sin comprimir' % (ver, tam(out)))


if __name__ == '__main__':
    main()
