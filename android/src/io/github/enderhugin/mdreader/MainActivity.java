// MainActivity.java
package io.github.enderhugin.mdreader;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.database.Cursor;
import android.graphics.Insets;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.util.Log;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.LinearLayout;
import android.widget.Toast;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.ByteBuffer;
import java.nio.charset.CharacterCodingException;
import java.nio.charset.Charset;
import java.nio.charset.CodingErrorAction;
import java.security.SecureRandom;

/**
 * md-reader en el movil: abre los .md que se tocan en Archivos, los adjuntos de un correo y lo que se comparte con la app, y
 * los pinta como el PC (android/web/lector.js es export_html() de md_reader.py). Solo lee: no escribe en ningun sitio, no entra
 * en internet por un documento y los scripts que pueda traer un documento no corren (la pagina solo deja correr los suyos).
 */
public class MainActivity extends Activity {
    static final String BASE = "https://md-reader.invalid/";
    static final int ABRIR = 3, MAX = 16 << 20;
    private WebView web;
    private LinearLayout marco;
    private String plantilla, uri, nombre;
    private boolean oscuro, limpiar;
    private Object atras;                                // (OnBackInvokedCallback; Object porque antes de Android 13 no existe)

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        oscuro = (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES;
        web = new WebView(this);
        marco = new LinearLayout(this);
        marco.setOrientation(LinearLayout.VERTICAL);
        marco.addView(web, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, 0, 1));
        View barra = Actualizar.barra(this);             // (la de la web se pone al dia sola; en la de Google Play no hay nada)
        if (barra != null) marco.addView(barra, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        setContentView(marco);
        colores(oscuro);
        if (Build.VERSION.SDK_INT >= 35) margenes(marco);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);                    // (solo los scripts de la app: la pagina no deja correr otros)
        s.setDomStorageEnabled(true);                    // claro u oscuro y el tamano de letra, como en la pagina exportada
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setBlockNetworkLoads(true);                    // un documento no hace que la app entre en internet
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSupportMultipleWindows(false);
        s.setTextZoom(100);
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return enlace(r.getUrl());
            }

            @Override
            public void onPageFinished(WebView v, String url) {
                if (limpiar) {                           // (un documento nuevo: atras ya no vuelve al anterior)
                    limpiar = false;
                    v.clearHistory();
                }
            }

            @Override
            public void doUpdateVisitedHistory(WebView v, String url, boolean otra) {
                if (Build.VERSION.SDK_INT >= 33) gestoAtras(v.canGoBack());
            }
        });
        if (b != null && b.getString("uri") != null) {
            nombre = b.getString("nombre");
            leer(Uri.parse(b.getString("uri")), nombre);
        } else abrir(getIntent());
    }

    @Override
    protected void onNewIntent(Intent i) {
        super.onNewIntent(i);
        setIntent(i);
        abrir(i);
    }

    @Override
    protected void onResume() {
        super.onResume();
        Actualizar.alVerse(this);
    }

    @Override
    protected void onStop() {
        super.onStop();
        Actualizar.alSalir(this);
    }

    @Override
    protected void onSaveInstanceState(Bundle b) {
        super.onSaveInstanceState(b);
        if (uri != null) {
            b.putString("uri", uri);
            b.putString("nombre", nombre);
        }
    }

    // ---------------------------------------------------------------- lo que llega

    /** Tocar un .md en Archivos o en un correo (VIEW), compartirlo con la app (SEND) o abrir la app desde su icono. */
    void abrir(Intent i) {
        String a = i == null ? null : i.getAction();
        if (Intent.ACTION_VIEW.equals(a) && i.getData() != null) {
            leer(i.getData(), null);
        } else if (Intent.ACTION_SEND.equals(a)) {
            Uri u = i.getParcelableExtra(Intent.EXTRA_STREAM);
            CharSequence t = i.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (u != null) leer(u, null);
            else if (t != null) {
                String asunto = i.getStringExtra(Intent.EXTRA_SUBJECT);
                uri = null;
                mostrar(asunto != null && !asunto.trim().isEmpty() ? asunto.trim() : "Texto compartido", t.toString(), null);
            } else bienvenida(null);
        } else if (uri == null) bienvenida(null);
    }

    void leer(final Uri u, final String dado) {
        new Thread(new Runnable() {
            @Override
            public void run() {
                String n = dado != null ? dado : nombreDe(u), t = null, aviso = null;
                try {
                    t = texto(u);
                } catch (SecurityException e) {
                    aviso = "Android ya no deja leer ese archivo desde aquí. Ábrelo otra vez desde Archivos o desde el correo.";
                } catch (IOException e) {
                    String m = e.getMessage() == null ? "" : e.getMessage();
                    aviso = m.equals("grande") ? "El archivo es demasiado grande para abrirlo aquí (más de 16 MB)."
                            : m.equals("binario") ? "«" + n + "» no es un documento de texto: md-reader solo abre Markdown y texto."
                            : "No se ha podido leer el archivo.";
                }
                final String nn = n, tt = t, av = aviso;
                runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        if (tt == null) {
                            uri = null;
                            bienvenida(av);
                        } else {
                            uri = u.toString();
                            nombre = nn;
                            mostrar(nn, tt, null);
                        }
                    }
                });
            }
        }, "leer").start();
    }

    String nombreDe(Uri u) {
        try (Cursor c = getContentResolver().query(u, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (c != null && c.moveToFirst() && !c.isNull(0)) return c.getString(0);
        } catch (Exception ignored) {
        }
        String p = u.getLastPathSegment();
        return p != null && !p.isEmpty() ? p.substring(p.lastIndexOf('/') + 1) : "Documento";
    }

    /** Como read_text() del PC: UTF-8 (con o sin BOM), si no Windows-1252, si no Latin-1; saltos de linea de Windows a \n. */
    String texto(Uri u) throws IOException {
        ByteArrayOutputStream o = new ByteArrayOutputStream();
        try (InputStream in = getContentResolver().openInputStream(u)) {
            if (in == null) throw new IOException("sin datos");
            byte[] b = new byte[65536];
            for (int n; (n = in.read(b)) >= 0; ) {
                o.write(b, 0, n);
                if (o.size() > MAX) throw new IOException("grande");
            }
        }
        byte[] d = o.toByteArray();
        for (int k = 0; k < Math.min(d.length, 8000); k++) if (d[k] == 0) throw new IOException("binario");
        int ini = d.length >= 3 && (d[0] & 255) == 0xEF && (d[1] & 255) == 0xBB && (d[2] & 255) == 0xBF ? 3 : 0;
        String t = null;
        for (String cs : new String[]{"UTF-8", "windows-1252"}) {
            try {
                t = Charset.forName(cs).newDecoder().onMalformedInput(CodingErrorAction.REPORT)
                        .onUnmappableCharacter(CodingErrorAction.REPORT).decode(ByteBuffer.wrap(d, ini, d.length - ini)).toString();
                break;
            } catch (CharacterCodingException ignored) {
            }
        }
        if (t == null) t = new String(d, ini, d.length - ini, Charset.forName("ISO-8859-1"));
        return t.replace("\r\n", "\n").replace('\r', '\n');
    }

    void bienvenida(String aviso) {
        nombre = null;
        mostrar("md-reader", "# md-reader\n\nLee documentos **Markdown** (`.md`) en el móvil, como en el PC: en claro u oscuro, con "
                + "índice, el tamaño de letra que quieras y las transcripciones con sus colores y columnas.\n\n"
                + "- **[Abrir un archivo](mdr:abrir)**\n"
                + "- O toca un `.md` en *Archivos* o en un correo, o compártelo con md-reader.\n\n"
                + "> md-reader solo lee: no cambia tus archivos ni los manda a ningún sitio.\n\n"
                + "---\n\nmd-reader " + version() + " · [Acerca de y licencias](mdr:acerca)\n", aviso);
    }

    void acerca() {
        String l;
        try {
            l = asset("LICENCIAS-terceros.txt");
        } catch (IOException e) {
            l = "";
        }
        nombre = null;
        uri = null;
        mostrar("Acerca de md-reader", "# md-reader " + version() + "\n\nLee y edita Markdown, en claro u oscuro. En el móvil, "
                + "el lector.\n\nHecho por Jaime Luis Olguín Mesina (enderHugin). Software libre, licencia MIT: "
                + "[el código](https://github.com/enderHugin/md-reader) · [la página](https://enderhugin.github.io/md-reader/)\n\n"
                + "[Volver al inicio](mdr:inicio)\n\n## Licencias de terceros\n\nLa app lleva dentro markdown-it (MIT), con entities "
                + "(BSD-2-Clause), linkify-it, mdurl, punycode.js y uc.micro (MIT). Sus avisos:\n\n```\n" + l.replace("```", "'''")
                + "\n```\n", null);
    }

    // ---------------------------------------------------------------- la pagina

    void mostrar(String titulo, String md, String aviso) {
        try {
            if (plantilla == null) plantilla = asset("lector.html");
            byte[] r = new byte[18];
            new SecureRandom().nextBytes(r);
            String nonce = Base64.encodeToString(r, Base64.NO_WRAP | Base64.NO_PADDING | Base64.URL_SAFE);
            JSONObject j = new JSONObject();
            j.put("nombre", titulo);
            j.put("texto", md);
            if (aviso != null) j.put("aviso", aviso);
            j.put("elegido", prefs().getString("tema", ""));
            j.put("letra", prefs().getString("letra", ""));
            j.put("oscuro", (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES);
            String datos = j.toString().replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029");
            String p = plantilla.replace("@NONCE@", nonce).replace("@DATOS@", datos);
            setTitle(titulo);
            limpiar = true;
            web.loadDataWithBaseURL(BASE + "doc", p, "text/html", "utf-8", null);
        } catch (Exception e) {
            Toast.makeText(this, "No se ha podido mostrar el documento", Toast.LENGTH_LONG).show();
        }
    }

    /** Claro u oscuro y el tamano de letra que se eligen en la pagina (la pagina los guarda tambien, pero con retraso). */
    SharedPreferences prefs() {
        return getSharedPreferences("lector", MODE_PRIVATE);
    }

    String asset(String n) throws IOException {
        try (InputStream in = getAssets().open(n)) {
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] b = new byte[65536];
            for (int k; (k = in.read(b)) >= 0; ) o.write(b, 0, k);
            return new String(o.toByteArray(), "UTF-8");
        }
    }

    /** Los enlaces: los de dentro del documento (#...) se siguen; las paginas y el correo, fuera; lo de la app (mdr:), aqui. */
    boolean enlace(Uri u) {
        String s = u.toString();
        if (s.startsWith(BASE + "doc#") || s.equals(BASE + "doc")) return false;
        if ("mdr".equals(u.getScheme())) {
            String q = u.getSchemeSpecificPart();
            if ("abrir".equals(q)) elegir();
            else if ("acerca".equals(q)) acerca();
            else if ("inicio".equals(q)) bienvenida(null);
            else if (q.startsWith("listo:")) listo(q.substring(6));
            else if (q.startsWith("tema:")) {
                colores(q.startsWith("tema:oscuro"));
                if (q.endsWith(":elegido")) prefs().edit().putString("tema", q.startsWith("tema:oscuro") ? "dark" : "light").commit();
            } else if (q.startsWith("letra:")) prefs().edit().putString("letra", q.substring(6)).commit();
            return true;
        }
        if (s.startsWith(BASE)) {
            Toast.makeText(this, "Ese enlace es a otro archivo: ábrelo desde Archivos.", Toast.LENGTH_LONG).show();
            return true;
        }
        String e = u.getScheme() == null ? "" : u.getScheme().toLowerCase();
        if (e.equals("http") || e.equals("https") || e.equals("mailto") || e.equals("tel")) {
            try {
                startActivity(new Intent(Intent.ACTION_VIEW, u).addCategory(Intent.CATEGORY_BROWSABLE));
            } catch (ActivityNotFoundException x) {
                Toast.makeText(this, "No hay ninguna app para abrir ese enlace", Toast.LENGTH_SHORT).show();
            }
        }
        return true;
    }

    /** La pagina ha pintado el documento. Lo que dice solo se apunta en el registro si lo pide la prueba
     *  (adb shell setprop log.tag.md-reader-prueba DEBUG): si no, no se apunta nada de los documentos. */
    void listo(String json) {
        try {
            JSONObject j = new JSONObject(json);
            colores("oscuro".equals(j.optString("tema")));
            if (Log.isLoggable("md-reader-prueba", Log.DEBUG)) Log.i("md-reader", "pintado " + json);
        } catch (Exception ignored) {
        }
    }

    void elegir() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                .putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"text/*", "application/octet-stream"});
        try {
            startActivityForResult(i, ABRIR);
        } catch (ActivityNotFoundException e) {
            Toast.makeText(this, "Este Android no tiene selector de archivos", Toast.LENGTH_LONG).show();
        }
    }

    @Override
    protected void onActivityResult(int pedido, int res, Intent i) {
        super.onActivityResult(pedido, res, i);
        if (pedido == ABRIR && res == RESULT_OK && i != null && i.getData() != null) leer(i.getData(), null);
    }

    // ---------------------------------------------------------------- la ventana

    /** El fondo y los iconos de las barras del sistema, a juego con el documento (claro u oscuro). */
    void colores(boolean o) {
        oscuro = o;
        int c = o ? 0xFF16181D : 0xFFFFFFFF;
        marco.setBackgroundColor(c);
        web.setBackgroundColor(c);
        getWindow().getDecorView().setBackgroundColor(c);
        if (Build.VERSION.SDK_INT < 35) {
            getWindow().setStatusBarColor(c);
            getWindow().setNavigationBarColor(c);
        }
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController w = getWindow().getInsetsController();
            if (w != null) {
                int claras = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
                w.setSystemBarsAppearance(o ? 0 : claras, claras);
            }
        } else if (Build.VERSION.SDK_INT >= 26) {
            View d = getWindow().getDecorView();
            int f = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR;
            d.setSystemUiVisibility(o ? d.getSystemUiVisibility() & ~f : d.getSystemUiVisibility() | f);
        }
    }

    /** Android 15 o mas dibuja la app hasta los bordes: el documento se queda entre las barras del sistema y la muesca. */
    static void margenes(View v) {
        v.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View w, WindowInsets i) {
                Insets m = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
                w.setPadding(m.left, m.top, m.right, m.bottom);
                return WindowInsets.CONSUMED;
            }
        });
    }

    /** Android 13 o mas: el gesto de atras es nuestro solo cuando se ha saltado a otra parte del documento (vuelve alli). */
    void gestoAtras(boolean nuestro) {
        if (nuestro == (atras != null)) return;
        if (nuestro) {
            OnBackInvokedCallback c = new OnBackInvokedCallback() {
                @Override
                public void onBackInvoked() {
                    if (web.canGoBack()) web.goBack();
                    else finish();
                }
            };
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, c);
            atras = c;
        } else {
            getOnBackInvokedDispatcher().unregisterOnBackInvokedCallback((OnBackInvokedCallback) atras);
            atras = null;
        }
    }

    /** Antes de Android 13. */
    @Override
    public void onBackPressed() {
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    String version() {
        try {
            return getPackageManager().getPackageInfo(getPackageName(), 0).versionName;
        } catch (Exception e) {
            return "";
        }
    }
}
