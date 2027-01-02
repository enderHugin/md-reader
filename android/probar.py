# probar.py - prueba la app instalada (y el emisor de prueba) en un emulador o un movil: python3 android/probar.py <carpeta para las capturas>
from emulador import *

api = int(sh('getprop ro.build.version.sdk') or 0)
print('Android', sh('getprop ro.build.version.release').strip(), 'API', api, '·', re.search(r'versionName=\S+', sh('dumpsys package ' + PK)).group(0))
sh('logcat -c')
sh('settings put system accelerometer_rotation 0; settings put system user_rotation 0')
sh('cmd uimode night no')
time.sleep(2)


def abierto(pat, s=40):
    n = espera(pat, s)
    return n is not None and delante()


# 1) desde el icono: la bienvenida, con «Abrir un archivo»
sh('am start -W -n %s/.MainActivity' % PK)
bien(abierto(r'Abrir un archivo', 60), 'se abre desde el icono, con «Abrir un archivo»')
foto('1-inicio')
bien(not oscuro(color('1-inicio', 0.5, 0.75)), 'con el movil en claro, se ve en claro')
n = busca(r'Acerca de y licencias')
if n is not None:
    toca(n)
    bien(abierto(r'Licencias de terceros', 20) and busca('markdown-it') is not None, 'Acerca de: version y licencias de lo que lleva dentro')
    foto('2-acerca')
else:
    bien(False, 'esta el enlace «Acerca de y licencias»')

# 2) tocarlo en Archivos
for d in ('prueba.md', 'transcripcion.md'):
    adb('push', 'android/prueba/docs/' + d, '/sdcard/Download/' + d)
sh("content call --uri content://media --method scan_volume --arg external_primary >/dev/null 2>&1")
sh('am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE -d file:///sdcard/Download/prueba.md >/dev/null 2>&1')
sh('am force-stop ' + PK)
sh('am start -W -a android.intent.action.VIEW_DOWNLOADS')
f = espera(r'^prueba\.md$', 30)
foto('3-archivos')
if f is None:                                    # (si Descargas no lo enseña, se busca)
    for x in (r'Search|Buscar',):
        n = busca(x)
        if n is not None:
            toca(n); time.sleep(2); sh('input text prueba'); sh('input keyevent 66')
    f = espera(r'^prueba\.md$', 20)
if f is not None:
    toca(f)
    e = espera(r'^md-reader$', 8)                # (si Android pregunta con que abrirlo)
    if e is not None and not delante():
        toca(e)
        u = espera(r'^(Just once|Solo una vez|Una vez)$', 8, 'Button')
        if u is not None:
            toca(u)
    bien(abierto(r'Prueba de md-reader en el m', 30), 'al tocar un .md en Archivos, se abre con md-reader')
    foto('4-desde-archivos')
    print('      abierto como:', sh('dumpsys activity activities | grep -m1 "act=android.intent.action.VIEW"').strip()[:200])
else:
    bien(False, 'Archivos enseña el .md descargado')

# 3) un correo: el adjunto llega como «archivo cualquiera», sin extension en la direccion
sh('am force-stop ' + PK)
enviar('view', 'prueba.md')
bien(abierto(r'Prueba de md-reader en el m', 30), 'un adjunto de correo (application/octet-stream, sin extension) se abre')
bien(titulo() == 'prueba.md', 'con su nombre en la barra (%s)' % titulo())
foto('5-correo')
for pat, t in ((r'^Una tabla$', 'titulos'), (r'^Manzanas$', 'tablas'), (r'Una cita', 'citas'), (r'hola <mundo>', 'codigo'),
               (r'^HTML$|HTML dentro', 'HTML dentro del Markdown'), (r'FIN-DE-LA-PRUEBA', 'el documento entero')):
    bien(busca(pat) is not None, 'se leen %s' % t)
enviar('view', 'transcripcion.md', 'text/markdown')
bien(abierto(r'Transcripci.n de prueba', 30), 'un adjunto text/markdown tambien (y cambia al nuevo documento)')
bien(busca(r'^LUIS:$') is not None and busca(r'^\[00:00:06\]$') is not None, 'la transcripcion sale con sus tiempos y hablantes')
foto('6-transcripcion')
c = color('6-transcripcion', 0.5, 0.5)
enviar('view', 'foto.jpg')
bien(abierto(r'no es un documento de texto', 30), 'un adjunto que no es texto: lo dice, sin pintar basura')
foto('7-no-es-texto')

# 4) compartir
enviar('send', 'prueba.md', 'text/markdown')
bien(abierto(r'Prueba de md-reader en el m', 30), '«Compartir» un .md con md-reader lo abre')
enviar('texto')
bien(abierto(r'COMPARTIDO-OK', 30) and titulo() == 'Nota compartida', '«Compartir» un texto lo enseña como documento')
foto('8-texto-compartido')

# 5) el indice, «Volver» y el gesto de atras
enviar('view', 'prueba.md')
abierto(r'Prueba de md-reader en el m', 30)
n = busca(r'^Índice$')
if n is not None:
    toca(n)
    time.sleep(2)
    foto('9-indice')
    e = [x for x in nodos() if re.match(r'^Una tabla$', x.get('text') or '')]
    bien(len(e) >= 2, 'el indice tiene los titulos')
    if e:
        toca(e[-1])                              # (el del panel, que esta encima)
        time.sleep(2)
        v = espera(r'Volver a', 10)
        foto('10-volver')
        bien(v is not None, 'al saltar desde el indice sale «Volver»')
        sh('input keyevent 4')
        time.sleep(3)
        bien(delante() and busca(r'Volver a') is None, 'atras vuelve adonde se estaba, sin salir de la app')
        sh('input keyevent 4')
        time.sleep(3)
        bien(not delante(), 'y otra vez atras sale de la app')
else:
    bien(False, 'esta el boton del indice')

# 6) claro / oscuro, y se recuerda
enviar('view', 'prueba.md')
abierto(r'Prueba de md-reader en el m', 30)
n = busca(r'Cambiar entre modo claro y oscuro')
if n is not None:
    toca(n)
    time.sleep(2)
    foto('11-oscuro')
    bien(oscuro(color('11-oscuro', 0.5, 0.6)), 'el boton lo pasa a oscuro')
    bien(oscuro(color('11-oscuro', 0.5, 0.01)), 'y la barra de estado tambien')
    sh('am force-stop ' + PK)
    enviar('view', 'transcripcion.md', 'text/markdown')
    abierto(r'Transcripci.n de prueba', 30)
    foto('12-oscuro-recordado')
    bien(oscuro(color('12-oscuro-recordado', 0.5, 0.6)), 'y se recuerda al volver a abrirla')
    toca(busca(r'Cambiar entre modo claro y oscuro'))
    time.sleep(2)
else:
    bien(False, 'esta el boton de claro / oscuro')

# 7) tamano de letra
n = busca(r'^Letra m.s grande$')
if n is not None:
    toca(n); toca(n)
    time.sleep(1)
    foto('13-letra')
    bien(delante(), 'el tamano de letra cambia sin problemas')

# 8) movil en modo oscuro (sin haber elegido nada en la app) y tumbado
sh('pm clear ' + PK)
sh('cmd uimode night yes')
time.sleep(3)
enviar('view', 'prueba.md')
abierto(r'Prueba de md-reader en el m', 30)
foto('14-movil-oscuro')
bien(oscuro(color('14-movil-oscuro', 0.5, 0.6)), 'con el movil en oscuro, se ve en oscuro')
sh('cmd uimode night no')
sh('settings put system user_rotation 1')
time.sleep(4)
foto('15-tumbado')
bien(delante() and busca(r'Prueba de md-reader en el m') is not None, 'tumbado sigue con el documento')
sh('settings put system user_rotation 0')

log = adb('logcat', '-d', '-b', 'crash') + '\n'.join(l for l in adb('logcat', '-d').splitlines() if 'FATAL EXCEPTION' in l)
with open(os.path.join(OUT, 'logcat.txt'), 'w') as f:
    f.write(adb('logcat', '-d'))
bien(PK not in log, 'sin ningun cierre inesperado')
if PK in log:
    print(log[-3000:])
print('fallos: %d' % len(mal))
sys.exit(1 if mal else 0)
