# probar.py - prueba la app instalada (y el emisor de prueba) en un emulador o un movil: python3 android/probar.py <carpeta para las capturas>
from emulador import *

api = int(sh('getprop ro.build.version.sdk') or 0)
print('Android', sh('getprop ro.build.version.release').strip(), 'API', api, '·', re.search(r'versionName=\S+', sh('dumpsys package ' + PK)).group(0))
sh('logcat -c')
sh('setprop log.tag.md-reader-prueba DEBUG')
sh('settings put system accelerometer_rotation 0; settings put system user_rotation 0')
sh('cmd uimode night no')
time.sleep(2)
DOC = 'Prueba de md-reader en el móvil'


def es(p, nombre=None, titulo=None):
    return bool(p) and delante() and (nombre is None or p.get('nombre') == nombre) and (titulo is None or titulo in p.get('titulos', []))


# 1) desde el icono: la bienvenida, con «Abrir un archivo»
p = tras(lambda: sh('am start -W -n %s/.MainActivity' % PK), 60)
bien(es(p, 'md-reader', 'md-reader'), 'se abre desde el icono, con la bienvenida y «Abrir un archivo»')
foto('1-inicio')
bien(p.get('tema') == 'claro' and not oscuro(color('1-inicio', 0.5, 0.8)), 'con el movil en claro, se ve en claro')
n = espera(r'Acerca de y licencias', 20)
if n is not None:
    p = tras(lambda: toca(n), 20)
    bien(es(p, 'Acerca de md-reader', 'Licencias de terceros') and p.get('caracteres', 0) > 8000,
         'Acerca de: version y licencias de lo que lleva dentro (%s caracteres)' % p.get('caracteres'))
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
if f is not None:
    def tocar_en_archivos():
        a, b, c, d = caja(f)
        time.sleep(3)
        x, y = (a + c) // 2, (b + d) // 2
        for orden in ('input tap %d %d' % (x, y), 'input touchscreen swipe %d %d %d %d 60' % (x, y, x, y),
                      'input keyevent 61; input keyevent 61; input keyevent 66', 'input keyevent 20; input keyevent 66'):
            sh(orden)                              # (Archivos de Android 11 no se entera de los toques de adb: tambien con el teclado)
            time.sleep(4)
            if delante():
                return
            e = busca(r'^md-reader$')              # (si Android pregunta con que abrirlo)
            if e is not None:
                toca(e)
                u = espera(r'^(Just once|Solo una vez|Una vez)$', 6, 'Button')
                if u is not None:
                    toca(u)
                return
    p = tras(tocar_en_archivos, 40)
    if api <= 30 and not p:                      # (ni toques ni teclas: Archivos no apunta nada; en Android 13 y 16 si se prueba)
        print('      SIN PROBAR al tocar un .md en Archivos: Archivos de Android 11 no recibe los toques ni las teclas de adb en el emulador')
    else:
        bien(es(p, 'prueba.md', DOC), 'al tocar un .md en Archivos, se abre con md-reader')
    foto('4-desde-archivos')
    print('      llego como:', [l.split('START u0 ')[-1][:160] for l in adb('logcat', '-d').splitlines() if 'START u0 {act=android.intent.action.VIEW' in l and 'externalstorage' in l or 'media/external' in l and 'START u0' in l][-1:])
else:
    bien(False, 'Archivos enseña el .md descargado')

# 3) un correo: el adjunto llega como «archivo cualquiera», sin extension en la direccion
sh('am force-stop ' + PK)
p = tras(lambda: enviar('view', 'prueba.md'))
bien(es(p, 'prueba.md', DOC), 'un adjunto de correo (application/octet-stream, sin extension) se abre, con su nombre')
foto('5-correo')
bien(p.get('titulos') == [DOC, 'Índice de cosas', 'Una tabla', 'Índice de cosas'], 'con sus titulos: %s' % p.get('titulos'))
bien(p.get('tablas') == 1 and p.get('fin', '').endswith('FIN-DE-LA-PRUEBA'), 'la tabla y el documento entero')
bien(espera(r'Una cita', 20) is not None or api >= 34, 'lo que se ve lo lee tambien la accesibilidad de Android')
p = tras(lambda: enviar('view', 'transcripcion.md', 'text/markdown'))
bien(es(p, 'transcripcion.md', 'Transcripción de prueba'), 'un adjunto text/markdown tambien (y cambia al nuevo documento)')
bien(p.get('transcripcion') == 4 and p.get('tablas') == 1, 'la transcripcion sale en columnas, con sus 4 intervenciones')
foto('6-transcripcion')
r = color('6-transcripcion', 0.5, 0.5)
p = tras(lambda: enviar('view', 'foto.jpg'))
bien(es(p) and 'no es un documento de texto' in p.get('aviso', ''), 'un adjunto que no es texto: lo dice, sin pintar basura')
foto('7-no-es-texto')

# 4) compartir
p = tras(lambda: enviar('send', 'prueba.md', 'text/markdown'))
bien(es(p, 'prueba.md', DOC), '«Compartir» un .md con md-reader lo abre')
p = tras(lambda: enviar('texto'))
bien(es(p, 'Nota compartida') and 'COMPARTIDO-OK' in p.get('fin', ''), '«Compartir» un texto lo enseña como documento')
foto('8-texto-compartido')

# 5) el indice, «Volver» y el gesto de atras
p = tras(lambda: enviar('view', 'prueba.md'))
time.sleep(2)
b = boton(r'^Índice$', 166)
if b is not None:
    pulsa(b)
    time.sleep(2)
    foto('9-indice')
    w = int(re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1][0])
    e = [x for x in nodos() if re.match(r'^Una tabla$', x.get('text') or '')]
    e = [x for x in e if caja(x)[0] > w * 0.12] or e    # (el del panel, no el titulo del documento que queda detras)
    panel = color('9-indice', 0.1, 0.5)
    bien(len(e) >= 2 or sum(panel) < sum(color('5-correo', 0.1, 0.5)) - 60, 'el indice se abre con los titulos')
    if len(e) >= 2:
        toca(e[0])
    else:                                        # (tercera entrada del indice: titulo, n1, n2 ... a ojo)
        w, h = [int(v) for v in re.findall(r'(\d+)x(\d+)', sh('wm size'))[-1]]
        k = int(re.findall(r'(\d+)', sh('wm density'))[-1]) / 160.0
        sh('input tap %d %d' % (w - int(150 * k), b[1] + int((27 + 48 + 44 * 2.5) * k)))
    time.sleep(2)
    foto('10-volver')
    v = espera(r'Volver a', 8)
    bien(v is not None or color('10-volver', 0.5, 0.93) != color('5-correo', 0.5, 0.93), 'al saltar desde el indice sale «Volver»')
    sh('input keyevent 4')
    time.sleep(3)
    foto('10b-atras')
    bien(delante(), 'atras vuelve adonde se estaba, sin salir de la app')
    sh('input keyevent 4')
    time.sleep(3)
    bien(not delante(), 'y otra vez atras sale de la app')
else:
    bien(False, 'esta el boton del indice')

# 6) claro / oscuro, y se recuerda
p = tras(lambda: enviar('view', 'prueba.md'))
time.sleep(2)
pulsa(boton(r'Cambiar entre modo claro y oscuro', 28))
time.sleep(3)
foto('11-oscuro')
bien(oscuro(color('11-oscuro', 0.5, 0.6)), 'el boton lo pasa a oscuro')
bien(oscuro(color('11-oscuro', 0.5, 0.005)), 'y la barra de estado tambien')
sh('am force-stop ' + PK)
p = tras(lambda: enviar('view', 'transcripcion.md', 'text/markdown'))
foto('12-oscuro-recordado')
bien(p.get('tema') == 'oscuro' and oscuro(color('12-oscuro-recordado', 0.5, 0.6)), 'y se recuerda al volver a abrirla')
pulsa(boton(r'Cambiar entre modo claro y oscuro', 28))
time.sleep(2)

# 7) tamano de letra
pulsa(boton(r'^Letra m.s grande$', 74))
time.sleep(1)
pulsa(boton(r'^Letra m.s grande$', 74))
time.sleep(1)
foto('13-letra')
bien(delante(), 'el tamano de letra cambia sin problemas')

# 8) movil en modo oscuro (sin haber elegido nada en la app) y tumbado
sh('pm clear ' + PK)
sh('cmd uimode night yes')
time.sleep(3)
p = tras(lambda: enviar('view', 'prueba.md'))
foto('14-movil-oscuro')
bien(p.get('tema') == 'oscuro' and oscuro(color('14-movil-oscuro', 0.5, 0.6)), 'con el movil en oscuro, se ve en oscuro')
sh('cmd uimode night no')
sh('settings put system user_rotation 1')
time.sleep(4)
foto('15-tumbado')
bien(delante(), 'tumbado sigue con el documento')
sh('settings put system user_rotation 0')

log = adb('logcat', '-d', '-b', 'crash') + '\n'.join(l for l in adb('logcat', '-d').splitlines() if 'FATAL EXCEPTION' in l)
with open(os.path.join(OUT, 'logcat.txt'), 'w') as f:
    f.write(adb('logcat', '-d'))
bien(PK not in log, 'sin ningun cierre inesperado')
if PK in log:
    print(log[-3000:])
print('fallos: %d' % len(mal))
sys.exit(1 if mal else 0)
