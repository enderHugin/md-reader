#!/usr/bin/env bash
# construir.sh
# Hace la app de Android sin Gradle, en sus dos formas:
#   - site/app/md-reader.apk y md-reader.json, para la web: se pone al dia sola (src-web)
#   - md-reader.aab, para Google Play: el mismo programa sin actualizador ni ningun permiso (src-play; fuera del repositorio:
#     en MDR_AAB o, si no se dice, junto a la clave)
# La pagina del lector (assets/lector.html) la arma pagina.py con los estilos de md_reader.py.
# Herramientas: aapt2 + javac + d8 + zipalign + apksigner del SDK de Android, y bundletool.jar (en ANDROID_HOME).
#   ANDROID_HOME=/ruta/al/sdk  MDR_APK_CLAVE=/ruta/fuera/del/repo/clave.p12  MDR_APK_PASS=...  bash android/construir.sh 1 1.0.0
# (1: versionCode, que tiene que subir en cada version; 2: versionName). La clave de firma NUNCA va en el repositorio: con otra
# clave, Android no deja actualizar la app (habria que desinstalarla).
# Para las pruebas: MDR_APK_SALIDA=carpeta deja ahi lo de la web y no la toca; MDR_APP_WEB=http://... es donde mira si hay otra version.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
RAIZ="$(dirname "$AQUI")"
VC="${1:?versionCode}"
VN="${2:?versionName}"
: "${ANDROID_HOME:?falta ANDROID_HOME}" "${MDR_APK_CLAVE:?falta MDR_APK_CLAVE}" "${MDR_APK_PASS:?falta MDR_APK_PASS}"
BT="$ANDROID_HOME/build-tools/36.0.0"
JAR="$ANDROID_HOME/platforms/android-36/android.jar"
SALIDA="${MDR_APK_SALIDA:-$RAIZ/site/app}"
AAB="${MDR_AAB:-$(dirname "$MDR_APK_CLAVE")/md-reader.aab}"
WEB="${MDR_APP_WEB:-https://enderhugin.github.io/md-reader/app/}"
[ -n "${MDR_APK_SALIDA:-}" ] || [ "$WEB" = "https://enderhugin.github.io/md-reader/app/" ] || { echo "MDR_APP_WEB es solo para pruebas"; exit 1; }
T="$(mktemp -d)"
trap 'rm -rf "$T"' EXIT
D8="$ANDROID_HOME/cmdline-tools/latest/bin/d8"; [ -x "$D8" ] || D8="$BT/d8"          # (el de cmdline-tools es mas nuevo: el de build-tools 34 se atasca con clases de javac 21)
mkdir -p "$T/res" "$SALIDA"
"$BT/aapt2" compile --dir "$AQUI/res" -o "$T/res/"
mkdir -p "$T/assets"
python3 "$AQUI/pagina.py" "$T/assets/lector.html"
cp "$AQUI/web/LICENCIAS-terceros.txt" "$T/assets/"

enlaza() {          # enlaza web|play ...
    local que=$1; shift
    "$BT/aapt2" link -I "$JAR" --manifest "$T/$que/AndroidManifest.xml" \
        --min-sdk-version 24 --target-sdk-version 36 --version-code "$VC" --version-name "$VN" -A "$T/assets" "$@" "$T"/res/*.flat
}
compila() {         # compila web|play
    local que=$1 d="$T/$1"
    mkdir -p "$d/gen/io/github/enderhugin/mdreader" "$d/cls" "$d/dex"
    python3 - "$que" "$AQUI/AndroidManifest.xml" "$d/AndroidManifest.xml" "$WEB" <<'PY'
import re, sys
que, de, a, web = sys.argv[1:]
s = open(de, encoding='utf-8').read()
if que == 'play':
    s, n = re.subn(r'[ \t]*<!-- SOLO WEB.*?<!-- FIN SOLO WEB -->\n', '', s, flags=re.S)
    assert n == 2 and 'Actualizar' not in s and 'INSTALL' not in s and 'uses-permission' not in s
elif web.startswith('http://'):                  # (solo las pruebas)
    s = s.replace('<application\n', '<application\n        android:usesCleartextTraffic="true"\n', 1)
open(a, 'w', encoding='utf-8').write(s)
PY
    enlaza "$que" -o "$d/base.apk" --java "$d/gen"
    if [ "$que" = web ]; then
        printf '// Web.java\npackage io.github.enderhugin.mdreader;\nfinal class Web { static final String APP = "%s"; }\n' "$WEB" > "$d/gen/io/github/enderhugin/mdreader/Web.java"
    fi
    javac -encoding UTF-8 --release 8 -nowarn -classpath "$JAR" -d "$d/cls" $(find "$AQUI/src" "$AQUI/src-$que" "$d/gen" -name '*.java') 2> "$d/javac.log" || { cat "$d/javac.log"; exit 1; }
    "$D8" --release --min-api 24 --lib "$JAR" --output "$d/dex" $(find "$d/cls" -name '*.class')
}

# ---- la de la web
compila web
cp "$T/web/base.apk" "$T/sin.apk"
(cd "$T/web/dex" && zip -q -j "$T/sin.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$T/sin.apk" "$T/alineada.apk"
"$BT/apksigner" sign --v4-signing-enabled false --ks "$MDR_APK_CLAVE" --ks-pass "env:MDR_APK_PASS" --ks-key-alias mdr --out "$SALIDA/md-reader.apk" "$T/alineada.apk"
"$BT/apksigner" verify --print-certs "$SALIDA/md-reader.apk" | grep -i "SHA-256" | head -1
# lo que mira la app instalada para saber si hay otra version
python3 - "$SALIDA" "$VC" "$VN" <<'PY'
import hashlib, json, sys
d = open(sys.argv[1] + '/md-reader.apk', 'rb').read()
with open(sys.argv[1] + '/md-reader.json', 'w') as f:
    json.dump({'version': int(sys.argv[2]), 'nombre': sys.argv[3], 'tam': len(d), 'sha256': hashlib.sha256(d).hexdigest()}, f)
    f.write('\n')
PY
ls -la "$SALIDA/md-reader.apk"; cat "$SALIDA/md-reader.json"

# ---- la de Google Play
compila play
if grep -rqaE "PackageInstaller|REQUEST_INSTALL|JobService|HttpURLConnection" "$T/play/dex" "$T/play/AndroidManifest.xml"; then echo "el paquete de Google Play lleva el actualizador"; exit 1; fi
enlaza play --proto-format -o "$T/proto.apk"
mkdir -p "$T/mod/manifest" "$T/mod/dex"
(cd "$T/mod" && unzip -q "$T/proto.apk" && mv AndroidManifest.xml manifest/ && cp "$T/play/dex/classes.dex" dex/ && zip -q -r "$T/base.zip" manifest dex res assets resources.pb)
rm -f "$AAB"
java -jar "$ANDROID_HOME/bundletool.jar" build-bundle --modules="$T/base.zip" --output="$AAB"
jarsigner -keystore "$MDR_APK_CLAVE" -storetype PKCS12 -storepass:env MDR_APK_PASS -sigalg SHA256withRSA -digestalg SHA-256 "$AAB" mdr >/dev/null
java -jar "$ANDROID_HOME/bundletool.jar" validate --bundle="$AAB" >/dev/null
jarsigner -verify "$AAB" | grep -m1 "jar verified"
ls -la "$AAB"
[ -z "${MDR_APK_SALIDA:-}" ] || exit 0

# la web pide la app con su huella (?v=...): asi nadie descarga la version de antes guardada en su navegador
python3 - "$RAIZ" <<'PY'
import hashlib, re, sys
raiz = sys.argv[1]
d = open(raiz + '/site/app/md-reader.apk', 'rb').read()
h = hashlib.sha1(d).hexdigest()[:10]
kb = max(1, round(len(d) / 1024))
p = raiz + '/site/index.html'
s = open(p, encoding='utf-8').read()
n = re.sub(r'app/md-reader\.apk(?:\?v=[0-9a-f]+)?(["\'])', lambda m: 'app/md-reader.apk?v=%s%s' % (h, m.group(1)), s)
n = re.sub(r'\.apk · \d+ KB', '.apk · %d KB' % kb, n)
if n != s:
    open(p, 'w', encoding='utf-8').write(n)
print('huella de la app en la web:', h, kb, 'KB')
PY
