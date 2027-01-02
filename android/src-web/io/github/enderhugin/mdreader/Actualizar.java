// Actualizar.java
package io.github.enderhugin.mdreader;

import android.app.Activity;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.app.job.JobInfo;
import android.app.job.JobParameters;
import android.app.job.JobScheduler;
import android.app.job.JobService;
import android.content.BroadcastReceiver;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.PackageInstaller;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.provider.Settings;
import android.util.Log;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.security.MessageDigest;

/**
 * La app de la web se pone al dia sola (el mismo que Widget Arena y cam-ui). Al abrirla y un par de veces al dia mira en la web si hay
 * otra version, y la instala cuando no se esta usando: desde Android 12, sin preguntar (con el permiso de instalar, que se da una vez);
 * antes, Android siempre pide confirmarlo. Lo descargado se compara con su huella, y Android solo deja poner encima una app firmada con la
 * misma clave. Esta clase NO va en el paquete de Google Play (alli esta la de src-play).
 */
public final class Actualizar extends JobService {
    private static final String TAG = "md-reader", CANAL = "versiones";
    private static final int CADA_DIA = 1, AL_SALIR = 2, AVISO = 7;
    private static final int MAX = 32 << 20;

    private static volatile int hay;                     // la version nueva que hay en la web (0: ninguna, o no se sabe)
    private static volatile String nombre = "", estado = "";
    private static volatile boolean aLaVista, enMarcha;
    private static Activity quien;                       // (solo se toca en el hilo de la pantalla)
    private static LinearLayout barra;
    private static TextView texto;
    private static Button si, no;

    // ---------------------------------------------------------------- la pantalla

    /** La franja de abajo: sale solo si hay algo que decir. */
    static View barra(final Activity a) {
        int dp = Math.max(1, Math.round(a.getResources().getDisplayMetrics().density));
        LinearLayout l = new LinearLayout(a);
        l.setGravity(Gravity.CENTER_VERTICAL);
        l.setPadding(16 * dp, 8 * dp, 8 * dp, 8 * dp);
        l.setBackgroundColor(0xFF242830);
        l.setVisibility(View.GONE);
        texto = new TextView(a);
        texto.setTextColor(0xFFE8EAF0);
        texto.setTextSize(14);
        l.addView(texto, new LinearLayout.LayoutParams(0, LinearLayout.LayoutParams.WRAP_CONTENT, 1));
        no = boton(a, l, 0xFF9AA0AD);
        si = boton(a, l, 0xFF4AA3FF);
        barra = l;
        quien = a;
        return l;
    }

    private static Button boton(Activity a, LinearLayout l, int color) {
        Button b = new Button(a, null, android.R.attr.borderlessButtonStyle);
        b.setTextColor(color);
        b.setAllCaps(false);
        l.addView(b, new LinearLayout.LayoutParams(LinearLayout.LayoutParams.WRAP_CONTENT, LinearLayout.LayoutParams.WRAP_CONTENT));
        return b;
    }

    private static void pinta() {
        new Handler(Looper.getMainLooper()).post(() -> {
            final Activity a = quien;
            if (a == null || barra == null) return;
            boolean nueva = hay > version(a);
            si.setVisibility(View.GONE);
            no.setVisibility(View.GONE);
            barra.setVisibility(View.VISIBLE);
            if (enMarcha || !estado.isEmpty()) {
                texto.setText(estado);
                if (!enMarcha) pon(no, "Cerrar", () -> { estado = ""; pinta(); });
            } else if (nueva) {
                texto.setText("Hay una versión nueva (" + nombre + ")");
                pon(si, "Actualizar", () -> pedir(a));
            } else if (Build.VERSION.SDK_INT >= 31 && !permiso(a) && !ajustes(a).getBoolean("ahora-no", false)) {
                texto.setText("¿Dejas que la app se actualice sola?");
                pon(no, "Ahora no", () -> { ajustes(a).edit().putBoolean("ahora-no", true).apply(); pinta(); });
                pon(si, "Permitir", () -> pedirPermiso(a));
            } else barra.setVisibility(View.GONE);
        });
    }

    private static void pon(Button b, String t, final Runnable r) {
        b.setText(t);
        b.setVisibility(View.VISIBLE);
        b.setOnClickListener(v -> r.run());
    }

    private static void pedirPermiso(Activity a) {
        try {
            a.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:" + a.getPackageName())));
        } catch (Exception e) {
            estado = "Este Android no tiene ese ajuste: te preguntará al actualizar.";
            pinta();
        }
    }

    /** El boton «Actualizar». */
    private static void pedir(Activity a) {
        if (enMarcha) return;
        if (!permiso(a)) {                               // primero el permiso; al volver con el, sigue solo
            ajustes(a).edit().putLong("al-volver", System.currentTimeMillis()).commit();          // (guardado: al darlo, Android cierra la app)
            pedirPermiso(a);
            return;
        }
        enMarcha = true;
        estado = "Descargando la versión nueva…";
        pinta();
        final Context c = a.getApplicationContext();
        new Thread(() -> {
            try {
                mirar(c, true);
            } catch (Exception e) {
                Log.w(TAG, "actualizar", e);
                estado = "No se ha podido actualizar: " + (e instanceof Fallo ? e.getMessage() : "no se llega a la web") + ".";
            }
            enMarcha = false;
            pinta();
        }, "actualizar").start();
    }

    static void alVerse(final Activity a) {
        aLaVista = true;
        quien = a;
        programar(a);
        long pedido = ajustes(a).getLong("al-volver", 0);
        if (pedido != 0) {
            ajustes(a).edit().remove("al-volver").apply();
            if (permiso(a) && Math.abs(System.currentTimeMillis() - pedido) < 300000) {
                pedir(a);
                return;
            }
        }
        pinta();
        final Context c = a.getApplicationContext();
        new Thread(() -> {
            try {
                queHay(c);
            } catch (Exception e) {
                Log.i(TAG, "¿hay otra version? " + e);
            }
            pinta();
        }, "version").start();
    }

    /** La app deja de verse: si hay una version nueva, dentro de un momento es buen momento. */
    static void alSalir(Activity a) {
        aLaVista = false;
        if (hay > version(a) && !enMarcha) {
            jobs(a).schedule(new JobInfo.Builder(AL_SALIR, new ComponentName(a, Actualizar.class))
                    .setMinimumLatency(10000).setOverrideDeadline(60000).build());
        }
    }

    // ---------------------------------------------------------------- cuando

    private static JobScheduler jobs(Context c) {
        return (JobScheduler) c.getSystemService(JOB_SCHEDULER_SERVICE);
    }

    private static void programar(Context c) {
        if (jobs(c).getPendingJob(CADA_DIA) != null) return;
        jobs(c).schedule(new JobInfo.Builder(CADA_DIA, new ComponentName(c, Actualizar.class)).setPeriodic(12 * 3600 * 1000L)
                .setRequiredNetworkType(JobInfo.NETWORK_TYPE_ANY).setPersisted(true).build());
    }

    @Override
    public boolean onStartJob(final JobParameters p) {
        new Thread(() -> {
            try {
                mirar(getApplicationContext(), false);
            } catch (Exception e) {
                Log.i(TAG, "actualizar: " + e);
            }
            jobFinished(p, false);
        }, "actualizar").start();
        return true;
    }

    @Override
    public boolean onStopJob(JobParameters p) {
        return false;
    }

    // ---------------------------------------------------------------- hacerlo

    private static final class Fallo extends IOException {
        Fallo(String m) { super(m); }
    }

    private static SharedPreferences ajustes(Context c) {
        return c.getSharedPreferences("actualizar", MODE_PRIVATE);
    }

    private static int version(Context c) {
        try {
            return c.getPackageManager().getPackageInfo(c.getPackageName(), 0).versionCode;
        } catch (Exception e) {
            return Integer.MAX_VALUE;
        }
    }

    private static boolean permiso(Context c) {
        return Build.VERSION.SDK_INT < 26 || c.getPackageManager().canRequestPackageInstalls();
    }

    /** (con el movil, una conexion puede perderse sin mas: tres intentos) */
    private static byte[] bajar(String que, int max) throws IOException {
        for (int k = 1; ; k++) {
            try {
                return bajar1(que, max);
            } catch (Fallo e) {
                throw e;
            } catch (IOException e) {
                if (k == 3) throw e;
                try { Thread.sleep(1000 * k); } catch (InterruptedException x) { throw e; }
            }
        }
    }

    private static byte[] bajar1(String que, int max) throws IOException {
        HttpURLConnection h = (HttpURLConnection) new URL(Web.APP + que + "?t=" + System.currentTimeMillis()).openConnection();
        h.setConnectTimeout(8000);
        h.setReadTimeout(20000);
        h.setUseCaches(false);
        try {
            if (h.getResponseCode() != 200) throw new IOException("la web contesta " + h.getResponseCode());
            ByteArrayOutputStream r = new ByteArrayOutputStream();
            try (InputStream in = h.getInputStream()) {
                byte[] b = new byte[16384];
                for (int n; (n = in.read(b)) >= 0; ) {
                    r.write(b, 0, n);
                    if (r.size() > max) throw new Fallo("lo descargado no es lo que tiene que ser");
                }
            }
            return r.toByteArray();
        } finally {
            h.disconnect();
        }
    }

    private static JSONObject queHay(Context c) throws Exception {
        JSONObject j = new JSONObject(new String(bajar("md-reader.json", 4096), "UTF-8"));
        nombre = j.optString("nombre").replaceAll("[^0-9A-Za-z. ]", "");
        hay = j.getInt("version") > version(c) ? j.getInt("version") : 0;
        return j;
    }

    private static synchronized void mirar(Context c, boolean pedido) throws Exception {
        JSONObject j = queHay(c);
        if (hay == 0) {
            if (pedido) estado = "Ya tienes la última versión.";
            return;
        }
        if (!pedido) {
            if (aLaVista) return;                        // (se vuelve a mirar al salir, y dentro de unas horas)
            if (Build.VERSION.SDK_INT < 31 || !permiso(c)) {
                avisar(c);
                return;
            }
        }
        int tam = j.getInt("tam");
        if (tam <= 0 || tam > MAX) throw new Fallo("lo descargado no es lo que tiene que ser");
        byte[] d = bajar("md-reader.apk", tam);
        if (d.length != tam || !huella(d).equals(j.getString("sha256"))) throw new Fallo("lo descargado no coincide con su huella");
        if (!pedido && aLaVista) return;
        if (pedido) {
            estado = "Instalando la versión " + nombre + "… La app se cerrará un momento: vuelve a abrirla.";
            pinta();
        }
        instalar(c, d);
    }

    private static String huella(byte[] d) throws Exception {
        StringBuilder s = new StringBuilder();
        for (byte b : MessageDigest.getInstance("SHA-256").digest(d)) s.append(String.format("%02x", b & 255));
        return s.toString();
    }

    private static void instalar(Context c, byte[] d) throws IOException {
        PackageInstaller pi = c.getPackageManager().getPackageInstaller();
        for (PackageInstaller.SessionInfo v : pi.getMySessions()) {
            try { pi.abandonSession(v.getSessionId()); } catch (Exception ignored) { }
        }
        PackageInstaller.SessionParams q = new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        q.setAppPackageName(c.getPackageName());
        q.setSize(d.length);
        if (Build.VERSION.SDK_INT >= 31) q.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        int id = pi.createSession(q);
        try (PackageInstaller.Session s = pi.openSession(id)) {
            try (OutputStream o = s.openWrite("app", 0, d.length)) {
                o.write(d);
                s.fsync(o);
            }
            // (Android rellena el aviso con lo que ha pasado: por eso tiene que poder cambiarse; es solo para esta clase)
            s.commit(PendingIntent.getBroadcast(c, id, new Intent(c, Resultado.class),
                    PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 31 ? PendingIntent.FLAG_MUTABLE : 0)).getIntentSender());
        }
    }

    /** Un aviso de Android, una vez por version (desde Android 13 no se ve sin permiso de avisos, que no se pide: alli lo dice la franja). */
    private static void avisar(Context c) {
        if (ajustes(c).getInt("avisada", 0) >= hay) return;
        ajustes(c).edit().putInt("avisada", hay).apply();
        NotificationManager nm = (NotificationManager) c.getSystemService(NOTIFICATION_SERVICE);
        Notification.Builder b;
        if (Build.VERSION.SDK_INT >= 26) {
            nm.createNotificationChannel(new NotificationChannel(CANAL, "Versiones nuevas", NotificationManager.IMPORTANCE_LOW));
            b = new Notification.Builder(c, CANAL);
        } else b = new Notification.Builder(c);
        nm.notify(AVISO, b.setSmallIcon(android.R.drawable.stat_sys_download_done).setContentTitle("Hay una versión nueva (" + nombre + ")")
                .setContentText("Toca para actualizar md-reader.").setAutoCancel(true)
                .setContentIntent(PendingIntent.getActivity(c, AVISO, new Intent(c, MainActivity.class),
                        PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE)).build());
    }

    /** Lo que contesta Android al instalar, y cuando la app ya es la nueva. */
    public static final class Resultado extends BroadcastReceiver {
        @Override
        public void onReceive(Context c, Intent i) {
            if (Intent.ACTION_MY_PACKAGE_REPLACED.equals(i.getAction())) {
                programar(c);
                ((NotificationManager) c.getSystemService(NOTIFICATION_SERVICE)).cancel(AVISO);
                return;
            }
            int r = i.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE);
            Log.i(TAG, "instalar: " + r + " " + i.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE));
            if (r == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                Intent p = i.getParcelableExtra(Intent.EXTRA_INTENT);
                if (aLaVista && p != null) {
                    estado = "";
                    c.startActivity(p.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));
                } else avisar(c);
            } else if (r == PackageInstaller.STATUS_FAILURE_ABORTED) estado = "";
            else if (r != PackageInstaller.STATUS_SUCCESS) {
                estado = r == PackageInstaller.STATUS_FAILURE_CONFLICT || r == PackageInstaller.STATUS_FAILURE_INVALID
                        ? "No se ha podido actualizar: la versión descargada no es de esta app."
                        : "Android no ha dejado instalar la versión nueva.";
            }
            pinta();
        }
    }
}
