#!/usr/bin/env bash
# construir.sh
# La app de las pruebas que hace de correo y de «Compartir» (no se publica): bash android/prueba/emisor/construir.sh <salida.apk> <clave.p12> <contrasena>
# Lleva como adjuntos los documentos de android/prueba/docs y un archivo que no es texto.
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
BT="$ANDROID_HOME/build-tools/36.0.0"; JAR="$ANDROID_HOME/platforms/android-36/android.jar"
D8="$ANDROID_HOME/cmdline-tools/latest/bin/d8"; [ -x "$D8" ] || D8="$BT/d8"
T="$(mktemp -d)"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T/assets" "$T/gen" "$T/cls" "$T/dex"
cp "$AQUI"/../docs/*.md "$T/assets/"
head -c 4096 /dev/urandom > "$T/assets/foto.jpg"; printf '\0' >> "$T/assets/foto.jpg"
"$BT/aapt2" link -I "$JAR" --manifest "$AQUI/AndroidManifest.xml" --min-sdk-version 24 --target-sdk-version 36 -A "$T/assets" -o "$T/base.apk" --java "$T/gen"
javac -encoding UTF-8 --release 8 -nowarn -classpath "$JAR" -d "$T/cls" $(find "$AQUI/src" -name '*.java')
"$D8" --release --min-api 24 --lib "$JAR" --output "$T/dex" $(find "$T/cls" -name '*.class')
(cd "$T/dex" && zip -q -j "$T/base.apk" classes.dex)
"$BT/zipalign" -f -p 4 "$T/base.apk" "$T/a.apk"
"$BT/apksigner" sign --ks "$2" --ks-pass "pass:$3" --out "$1" "$T/a.apk"
echo "emisor: $1"
