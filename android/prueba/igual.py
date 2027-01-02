# igual.py
"""El movil pinta igual que el PC: para cada documento de prueba, lo que saca export_html() de md_reader.py (con botones de
volver) y lo que saca android/web/lector.js tienen que ser el mismo HTML, caracter por caracter.
Uso:  python android/prueba/igual.py      (necesita md_reader.py importable, con markdown-it-py, y node)"""
import glob
import json
import os
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, RAIZ)
import md_reader as m  # noqa: E402

MARCA = '<button id="theme" type="button" aria-label="Cambiar entre modo claro y oscuro"></button>\n'


def del_pc(src):
    p = m.export_html(src, base_dir=os.path.join(AQUI, "docs"), back_buttons=True)   # (las imagenes de al lado no llegan al movil)
    c = p[p.index(MARCA) + len(MARCA):]
    return c[:c.index('\n<script>')]


docs = {os.path.basename(f): open(f, encoding='utf-8').read() for f in sorted(glob.glob(os.path.join(AQUI, 'docs', '*.md')))}
docs['GUIDE (md_reader.py)'] = m.GUIDE
docs['WELCOME (md_reader.py)'] = m.WELCOME
for f in ('README.md', 'NOVEDADES.md', 'LICENCIAS.md'):
    docs[f] = open(os.path.join(RAIZ, f), encoding='utf-8').read()
js = r'''
const markdownit = require(process.argv[1]), L = require(process.argv[2]);
const docs = JSON.parse(require('fs').readFileSync(0, 'utf8')), out = {};
for (const k in docs) out[k] = L.pintar(markdownit, docs[k]);
process.stdout.write(JSON.stringify(out));
'''
web = os.path.join(RAIZ, 'android', 'web')
r = subprocess.run(['node', '-e', js, os.path.join(web, 'markdown-it.min.js'), os.path.join(web, 'lector.js')],
                   input=json.dumps(docs).encode(), capture_output=True, check=True)
movil = json.loads(r.stdout)
mal = 0
for k, src in docs.items():
    a, b = del_pc(src), movil[k]
    if a == b:
        print('igual   %s (%d caracteres)' % (k, len(a)))
        continue
    mal += 1
    i = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    print('DISTINTO %s, desde el caracter %d:\n   PC:    %r\n   movil: %r' % (k, i, a[max(0, i - 60):i + 80], b[max(0, i - 60):i + 80]))
print('fallos: %d' % mal)
sys.exit(1 if mal else 0)
