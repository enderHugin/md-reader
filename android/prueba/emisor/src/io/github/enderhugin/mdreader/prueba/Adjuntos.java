// Adjuntos.java
package io.github.enderhugin.mdreader.prueba;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.InputStream;

/** Los adjuntos: los documentos de prueba (assets), con su nombre (DISPLAY_NAME) pero sin extension en la direccion, como Gmail. */
public class Adjuntos extends ContentProvider {
    @Override public boolean onCreate() { return true; }

    @Override
    public Cursor query(Uri u, String[] cols, String s, String[] a, String o) {
        MatrixCursor c = new MatrixCursor(new String[]{OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE});
        c.addRow(new Object[]{u.getQueryParameter("nombre"), archivo(u).length()});
        return c;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri u, String modo) throws FileNotFoundException {
        return ParcelFileDescriptor.open(archivo(u), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    private File archivo(Uri u) {
        String n = u.getQueryParameter("nombre");
        File f = new File(getContext().getCacheDir(), "adjunto");
        try (InputStream in = getContext().getAssets().open(n); FileOutputStream out = new FileOutputStream(f)) {
            byte[] b = new byte[16384];
            for (int k; (k = in.read(b)) >= 0; ) out.write(b, 0, k);
        } catch (Exception e) {
            throw new RuntimeException(e);
        }
        return f;
    }

    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
