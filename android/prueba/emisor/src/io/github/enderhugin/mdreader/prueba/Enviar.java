// Enviar.java
package io.github.enderhugin.mdreader.prueba;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.net.Uri;
import android.os.Bundle;
import android.util.Log;

/**
 * Manda a md-reader un adjunto como lo haria una app de correo (VIEW, direccion sin extension, permiso de lectura para esa vez)
 * o como «Compartir» (SEND con el archivo, o con un texto):
 *   am start -n io.github.enderhugin.mdreader.prueba/.Enviar --es modo view|send|texto --es doc prueba.md --es tipo text/markdown
 */
public class Enviar extends Activity {
    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        Intent e = getIntent();
        String modo = e.getStringExtra("modo"), doc = e.getStringExtra("doc"), tipo = e.getStringExtra("tipo");
        if (tipo == null) tipo = "application/octet-stream";
        Uri u = Uri.parse("content://io.github.enderhugin.mdreader.prueba.adjuntos/adjunto/" + System.currentTimeMillis()
                + "?nombre=" + Uri.encode(doc == null ? "" : doc));
        Intent i;
        if ("view".equals(modo)) {
            i = new Intent(Intent.ACTION_VIEW).setDataAndType(u, tipo);
        } else if ("send".equals(modo)) {
            i = new Intent(Intent.ACTION_SEND).setType(tipo).putExtra(Intent.EXTRA_STREAM, u);
            i.setClipData(ClipData.newRawUri(doc, u));
        } else {
            i = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_SUBJECT, "Nota compartida")
                    .putExtra(Intent.EXTRA_TEXT, "# Nota compartida\n\nTexto **compartido** desde otra app.\n\nCOMPARTIDO-OK\n");
        }
        i.setPackage("io.github.enderhugin.mdreader").addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        try {
            startActivity(i);
            Log.i("emisor", "enviado " + modo + " " + doc + " " + tipo);
        } catch (Exception x) {
            Log.w("emisor", "md-reader no lo acepta: " + x);
        }
        finish();
    }
}
