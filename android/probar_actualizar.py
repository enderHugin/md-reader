# probar_actualizar.py - la app de la web se actualiza sola (la misma prueba que Widget Arena): python3 android/probar_actualizar.py <carpeta para las capturas> <carpeta>
# En <carpeta>: esta.apk, nueva.apk (la misma clave, version mas alta) y otra.apk (mas alta aun, con otra clave), construidas con
# MDR_APP_WEB=http://10.0.2.2:8600/, que es esta prueba haciendo de web.
import hashlib, http.server, json, threading
from emulador import *

DIR = sys.argv[2]
apk = {n: open(os.path.join(DIR, n + '.apk'), 'rb').read() for n in ('esta', 'nueva', 'otra')}
web = {}
pedidos = []


class W(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        q = self.path.split('?')[0]
        pedidos.append(q)
        d = web.get(q)
        self.send_response(200 if d is not None else 404)
        self.send_header('Content-Length', str(len(d or b'')))
        self.end_headers()
        self.wfile.write(d or b'')

    def log_message(self, *a):
        pass


def pon(n, v, nombre, estropeada=False):
    d = apk[n]
    web['/md-reader.json'] = json.dumps({'version': v, 'nombre': nombre, 'tam': len(d), 'sha256': hashlib.sha256(d).hexdigest()}).encode()
    web['/md-reader.apk'] = d[:-9] + b'estropead' if estropeada else d


def version():
    m = re.search(r'versionCode=(\d+)', sh('dumpsys package ' + PK))
    return int(m.group(1)) if m else 0


def hasta(f, s=90):
    t = time.time()
    while time.time() - t < s:
        if f():
            return True
        time.sleep(2)
    return False


def rastro():
    print('      web:', pedidos[-6:])
    for l in adb('logcat', '-d', '-s', 'md-reader').splitlines()[-8:]:
        print('      ' + l[:200], flush=True)


def instala():
    adb('uninstall', PK)
    print('     ', adb('install', os.path.join(DIR, 'esta.apk')).strip())
    sh('input keyevent 3')


def abre():
    sh('am start -W -n %s/.MainActivity' % PK)


api = int(sh('getprop ro.build.version.sdk'))
threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', 8600), W).serve_forever, daemon=True).start()
sh('logcat -c')
sh('setprop log.tag.md-reader-prueba DEBUG')

# 1) sin nada nuevo: no molesta (salvo, desde Android 12, pedir una vez el permiso)
pon('esta', 9999, 'prueba')
instala()
bien(tras(lambda: enviar('view', 'prueba.md'), 60).get('nombre') == 'prueba.md', 'la version de ahora abre un documento')
bien(busca('Hay una versi') is None, 'sin version nueva, no dice que la haya')
if api >= 31:
    foto('a1-permiso')
    n = espera(r'^\s*Permitir', 20)
    bien(n is not None, 'pide una vez el permiso para actualizarse sola')
    if n is not None:
        toca(n)
        t = espera(r'Allow from this source', 20)
        foto('a2-ajustes')
        bien(t is not None, 'lleva al ajuste de Android')
        if t is not None:
            toca(t)
            time.sleep(2)
        sh('input keyevent 4')
        time.sleep(3)
    bien('allow' in sh('appops get %s REQUEST_INSTALL_PACKAGES' % PK), 'permiso dado')
    abre()
    time.sleep(3)
    foto('a3-con-permiso')
    bien(busca('actualice sola') is None, 'y con el permiso ya no lo pide')

    # 2) sola: hay otra en la web, se deja de usar la app y se pone al dia sin tocar nada
    pon('nueva', 10000, 'nueva')
    sh('input keyevent 3')
    time.sleep(2)
    abre()
    bien(espera(r'Hay una versi.n nueva', 30) is not None, 'al abrirla, avisa de la nueva')
    foto('a4-aviso')
    bien(version() == 9999, 'mientras se usa, no se cierra para actualizarse')
    sh('input keyevent 3')
    bien(hasta(lambda: version() == 10000, 120), 'al salir se actualiza sola, sin preguntar')
    rastro()
    bien(tras(lambda: enviar('view', 'prueba.md'), 60).get('nombre') == 'prueba.md', 'y la nueva abre documentos')
    foto('a5-actualizada')
    bien(busca('Hay una versi|actualice sola') is None, 'ya no avisa de nada')

    # 3) sin abrirla: la mirada de un par de veces al dia
    sh('am force-stop ' + PK)
    instala()
    sh('appops set %s REQUEST_INSTALL_PACKAGES allow' % PK)
    pon('esta', 9999, 'prueba')
    abre()
    time.sleep(35)          # (Android no deja dos actualizaciones calladas en menos de 30 segundos)
    sh('input keyevent 3')
    pon('nueva', 10000, 'nueva')
    time.sleep(3)
    print('     ', sh('cmd jobscheduler run -f %s 1' % PK).strip())
    bien(hasta(lambda: version() == 10000, 90), 'la revision de cada medio dia la actualiza sin abrirla')
    rastro()

# 4) con el boton
instala()
pon('nueva', 10000, 'nueva')
abre()
n = espera(r'^\s*Actualizar', 60)
foto('b1-boton')
bien(n is not None, 'sale el boton «Actualizar»')
if n is not None:
    toca(n)
    t = espera(r'Allow from this source', 20)          # sin el permiso, primero lo pide; al volver, sigue sola
    bien(t is not None, 'sin permiso, lleva al ajuste de Android')
    if t is not None:
        toca(t)
        time.sleep(2)
    sh('input keyevent 4')
    if api < 31:
        time.sleep(3)
        if not delante() and 'packageinstaller' not in sh('dumpsys activity activities | grep ResumedActivity'):
            abre()          # al dar el permiso, Android 11 cierra la app: se vuelve a abrir y sigue sola
        t = espera(r'^\s*(Update|Install)\s*$', 40, 'Button')
        foto('b2-confirmar')
        bien(t is not None, 'Android pide confirmarlo')
        if t is not None:
            toca(t)
    else:                                              # (si hace menos de 30 segundos de la anterior, Android tambien pregunta)
        t = espera(r'^\s*(Update|Install)\s*$', 15, 'Button')
        if t is not None:
            toca(t)
    bien(hasta(lambda: version() == 10000, 90), 'con el boton se actualiza')
    rastro()

# 5) lo que no es nuestro no entra
for que, n, v, mala in (('una descarga estropeada', 'nueva', 10000, True), ('una app firmada con otra clave', 'otra', 10001, False)):
    instala()
    sh('appops set %s REQUEST_INSTALL_PACKAGES allow' % PK)
    pon(n, v, 'mala', mala)
    abre()
    b = espera(r'^\s*Actualizar', 60)
    if b is not None:
        toca(b)
    if api < 31 and not mala:
        t = espera(r'^\s*(Update|Install)\s*$', 20, 'Button')
        if t is not None:
            toca(t)
    r = espera(r'No se ha podido|no ha dejado', 40)
    foto('c-' + n + ('-mala' if mala else ''))
    print('     ', r.get('text') if r is not None else None)
    bien(b is not None and version() == 9999, que + ' no se instala')
    bien(r is not None or api < 31, 'y lo dice')

log = adb('logcat', '-d', '-b', 'crash')
with open(os.path.join(OUT, 'logcat-actualizar.txt'), 'w') as f:
    f.write(adb('logcat', '-d'))
bien(PK not in log, 'sin ningun cierre inesperado')
if PK in log:
    print(log[-3000:])
print('fallos: %d' % len(mal))
sys.stdout.flush()
os._exit(1 if mal else 0)
