<!-- LEEME.md -->
# md-reader para Android

La app lee documentos Markdown en el móvil, como el PC. Se abre:

- **al tocar un `.md` en Archivos** (llega como `text/markdown`, `text/plain` o «archivo cualquiera»);
- **al tocar un adjunto en un correo**: muchos llegan como `application/octet-stream` y sin extensión en la dirección. Se acepta, y si no es texto (tiene bytes 0) lo dice en vez de pintarlo;
- **con «Compartir» ▸ md-reader**, con un archivo o con un texto;
- desde su icono, con «Abrir un archivo».

Solo lee: no pide permisos para los archivos (Android le deja leer el que se le da), no escribe en ningún sitio y no entra en internet por un documento (`setBlockNetworkLoads`; las imágenes que no van dentro del documento salen como `[imagen: …]`, igual que en el PC cuando no las encuentra).

## Se pinta igual que en el PC

La página del lector (`assets/lector.html`) la arma `pagina.py` al construir. Los estilos claro y oscuro, el botón de tema y el «Volver» los saca tal cual de `md_reader.py` (`EXPORT_CSS`, `EXPORT_JS`, `EXPORT_BACK_CSS`, `EXPORT_BACK_JS`). `web/lector.js` es `export_html()` pasado a JavaScript, con markdown-it en vez de markdown-it-py. Lo propio del móvil (barra, índice, tamaño de letra) está en `web/movil.js` y `web/movil.css`.

`prueba/igual.py` compara, carácter por carácter, lo que sacan el PC y el móvil con los documentos de `prueba/docs`, la guía y la bienvenida de md-reader, el README, NOVEDADES y LICENCIAS. **Si se cambia cómo exporta el PC, hay que cambiar `lector.js` igual**: la prueba falla si no.

La página no deja correr más scripts que los suyos (CSP con un `nonce` nuevo para cada documento): el HTML que traiga un documento se ve, pero sus scripts, sus `onclick` y sus `javascript:` no hacen nada.

## Dos montajes del mismo código

- **La de la web** (`site/app/md-reader.apk`) se pone al día sola. Es el mismo actualizador que Widget Arena (`src-web/Actualizar.java`): al abrirla y dos veces al día mira `app/md-reader.json`, baja la nueva si el `versionCode` es más alto, comprueba su huella y la instala cuando no se está usando. Desde Android 12 lo hace sin preguntar, con el permiso de instalar, que se da una vez. Antes de Android 12, Android pide confirmarlo. Solo acepta una versión firmada con la misma clave.
- **La de Google Play** (`md-reader.aab`) lleva `src-play`, que está vacío. No pide ningún permiso, ni siquiera internet. `construir.sh` se para si queda algo del actualizador o algún permiso.

## Construirla

Sin Gradle: `aapt2`, `javac`, `d8`, `zipalign` y `apksigner` del SDK de Android (plataforma 36 y build-tools 36.0.0), [bundletool](https://github.com/google/bundletool/releases) como `bundletool.jar` en la carpeta del SDK, y `python3`.

```
ANDROID_HOME=/ruta/al/sdk MDR_APK_CLAVE=/ruta/fuera/del/repo/clave.p12 MDR_APK_PASS=... bash android/construir.sh <versionCode> <versionName>
```

- La versión es la de md-reader (`APP_VERSION`). Si la app cambia sin que cambie md-reader, se le añade un cuarto número: `1.0.0.1`.
- `versionCode` = (mayor·10000 + menor·100 + parche)·100 + ese cuarto número (1.0.0.1 → 1000001), y tiene que subir en cada versión. La primera que se publicó, la 1.0.0, llevaba 10000.
- Hace `site/app/md-reader.apk` con su `md-reader.json`, y pone su huella (`?v=`) en los enlaces de la página.
- Hace también `md-reader.aab`, que se guarda junto a la clave, fuera del repositorio (o donde diga `MDR_AAB`).

`.github/workflows/android.yml` las construye con una clave de usar y tirar y las prueba en emuladores de Android 16, 13 y 11 (en Android 16, las dos):

- `probar.py`: Archivos, correo, compartir, índice y atrás, claro / oscuro, letra y tumbado;
- `probar_actualizar.py`: que se actualiza sola.

El correo y «Compartir» los hace `prueba/emisor`, una app de prueba que no se publica. Entrega sus adjuntos como Gmail: «archivo cualquiera», sin extensión en la dirección y con permiso de lectura solo para esa vez.

Al darla de alta en Google Play hay que elegir **usar nuestra propia clave** como clave de firma de la app. Así, quien la instaló desde la web puede actualizarla desde Play sin desinstalar.

**La clave de firma no va nunca en el repositorio.** Android solo deja actualizar la app si la versión nueva está firmada con la misma clave; con otra, habría que desinstalarla.
