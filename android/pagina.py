# pagina.py
"""Arma la pagina del lector del movil (assets/lector.html) con lo mismo que usa el PC para exportar a HTML: los estilos claro
y oscuro, el boton de tema y el «Volver» salen de md_reader.py tal cual (sin importarlo: se leen sus textos). La app rellena al
abrir cada documento @NONCE@ (los unicos scripts que corren son estos) y @DATOS@ (el documento).
Uso:  python3 android/pagina.py <archivo de salida>"""
import ast
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)


def del_pc(*nombres):
    arbol = ast.parse(open(os.path.join(RAIZ, 'md_reader.py'), encoding='utf-8').read())
    v = {}
    for n in arbol.body:
        if isinstance(n, ast.Assign) and len(n.targets) == 1 and isinstance(n.targets[0], ast.Name) and n.targets[0].id in nombres:
            v[n.targets[0].id] = ast.literal_eval(n.value)
    falta = [x for x in nombres if x not in v]
    assert not falta, 'md_reader.py ya no tiene %s' % falta
    return [v[x] for x in nombres]


def leer(n):
    return open(os.path.join(AQUI, 'web', n), encoding='utf-8').read()


css, css_volver, js_tema, js_volver = del_pc('EXPORT_CSS', 'EXPORT_BACK_CSS', 'EXPORT_JS', 'EXPORT_BACK_JS')
guiones = [leer('markdown-it.min.js'), leer('lector.js'),
           'var MDR_TEMA = function () {%s};\nvar MDR_VOLVER = function () {%s};\n' % (js_tema, js_volver) + leer('movil.js')]
for g in guiones:
    assert '</script' not in g.lower() and '@NONCE@' not in g and '@DATOS@' not in g
pagina = '''<!DOCTYPE html>
<!-- lector.html (hecho por android/pagina.py) -->
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'nonce-@NONCE@'; style-src 'unsafe-inline'; img-src data:; font-src data:; base-uri 'none'; form-action 'none'">
<title>md-reader</title>
<link rel="icon" href="data:,">
<style>%s%s%s</style>
<script nonce="@NONCE@">try{var t=localStorage.getItem("md-reader-theme");if(t)document.documentElement.setAttribute("data-theme",t);else if(matchMedia("(prefers-color-scheme: dark)").matches)document.documentElement.setAttribute("data-theme","dark")}catch(e){}</script>
</head>
<body>
<div id="mdr-barra">
<a class="mdr-b" id="mdr-abrir" href="mdr:abrir" aria-label="Abrir un archivo">Abrir</a>
<span id="mdr-nombre"></span>
<button class="mdr-b" id="mdr-indice" type="button" aria-label="Índice">&#9776;</button>
<button class="mdr-b" id="mdr-menos" type="button" aria-label="Letra más pequeña">A&minus;</button>
<button class="mdr-b" id="mdr-mas" type="button" aria-label="Letra más grande">A+</button>
<button id="theme" type="button" aria-label="Cambiar entre modo claro y oscuro"></button>
</div>
<div id="mdr-panel" hidden><nav id="mdr-lista" aria-label="Índice del documento"></nav></div>
<main id="mdr-doc"></main>
<script type="application/json" id="mdr-datos">@DATOS@</script>
%s
</body>
</html>
''' % (css, css_volver, leer('movil.css'), '\n'.join('<script nonce="@NONCE@">%s</script>' % g for g in guiones))
os.makedirs(os.path.dirname(os.path.abspath(sys.argv[1])), exist_ok=True)
open(sys.argv[1], 'w', encoding='utf-8').write(pagina)
print('pagina del lector: %d KB' % (len(pagina.encode()) // 1024))
