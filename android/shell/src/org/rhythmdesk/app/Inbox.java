package org.rhythmdesk.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.database.Cursor;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.provider.OpenableColumns;
import android.util.Base64;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;

/**
 * 1.73: receives score files that other apps share with RhythmDesk ("Share") or open in it ("Open with").
 *
 * The editor activity (Main) is not changed. This activity reads each file the other app grants it,
 * hands the files to the editor page through a small IndexedDB database ("rhythmdesk-inbox") of the page's
 * own origin, announces them on a BroadcastChannel of the same name, and brings the editor forward the way
 * the launcher icon does. The page opens every waiting file like Import and then deletes it. A file that
 * cannot be read is passed on without data, so the page can say so in the user's language.
 */
public final class Inbox extends Activity {
    static final String ORIGIN = "https://rhythmdesk.invalid/";   // the editor page's base URL (see Main)
    static final long MAX_BYTES = 32L * 1024 * 1024;              // larger files are not scores
    static final long STORE_TIMEOUT_MS = 15000;

    /** The writer page: copies the files from the bridge into the inbox database, then reports back. */
    static final String PAGE = "<!doctype html><meta charset=utf-8><script>\n"
        + "const inbox = window.rhythmDeskInbox;\n"
        + "const request = indexedDB.open('rhythmdesk-inbox', 1);\n"
        + "request.onupgradeneeded = () => request.result.createObjectStore('files', {autoIncrement: true});\n"
        + "request.onerror = () => inbox.done(false);\n"
        + "request.onsuccess = () => {\n"
        + "  const db = request.result, tx = db.transaction('files', 'readwrite'), store = tx.objectStore('files');\n"
        + "  for (let i = 0; i < inbox.count(); i++)\n"
        + "    store.add({name: inbox.name(i), type: inbox.type(i), data: inbox.data(i), time: Date.now()});\n"
        + "  tx.oncomplete = () => {\n"
        + "    db.close();\n"
        + "    try { const channel = new BroadcastChannel('rhythmdesk-inbox'); channel.postMessage('files'); channel.close(); } catch (error) {}\n"
        + "    inbox.done(true);\n"
        + "  };\n"
        + "  tx.onerror = tx.onabort = () => inbox.done(false);\n"
        + "};\n"
        + "</script>";

    private final List<String[]> files = new ArrayList<>();   // {name, type, base64 or null}
    private final Handler main = new Handler(Looper.getMainLooper());
    private WebView writer;
    private boolean finished;
    private final Runnable openEditor = new Runnable() {
        @Override public void run() { openEditor(); }
    };

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        collect(getIntent());
        if (files.isEmpty()) {
            openEditor();
            return;
        }
        writer = new WebView(this);
        writer.setBackgroundColor(Color.TRANSPARENT);
        WebSettings settings = writer.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        writer.addJavascriptInterface(new Bridge(), "rhythmDeskInbox");
        setContentView(writer);
        writer.loadDataWithBaseURL(ORIGIN, PAGE, "text/html", "UTF-8", null);
        main.postDelayed(openEditor, STORE_TIMEOUT_MS);
    }

    /** VIEW (open with), SEND and SEND_MULTIPLE (share): a file stream, or the shared text itself. */
    @SuppressWarnings("deprecation")  // the typed getParcelable…Extra(name, Uri.class) needs API 33; minSdk is 26
    private void collect(Intent intent) {
        if (intent == null) return;
        String action = intent.getAction();
        Set<Uri> uris = new LinkedHashSet<>();
        if (Intent.ACTION_VIEW.equals(action)) {
            if (intent.getData() != null) uris.add(intent.getData());
        } else if (Intent.ACTION_SEND.equals(action)) {
            Uri stream = intent.getParcelableExtra(Intent.EXTRA_STREAM);
            if (stream != null) uris.add(stream);
        } else if (Intent.ACTION_SEND_MULTIPLE.equals(action)) {
            ArrayList<Uri> streams = intent.getParcelableArrayListExtra(Intent.EXTRA_STREAM);
            if (streams != null) for (Uri stream : streams) if (stream != null) uris.add(stream);
        } else {
            return;
        }
        // Some apps grant the files through ClipData only.
        ClipData clip = intent.getClipData();
        if (uris.isEmpty() && clip != null) {
            for (int i = 0; i < clip.getItemCount(); i++) {
                Uri uri = clip.getItemAt(i).getUri();
                if (uri != null) uris.add(uri);
            }
        }
        for (Uri uri : uris) read(uri, intent.getType());
        if (uris.isEmpty() && Intent.ACTION_SEND.equals(action)) {
            CharSequence text = intent.getCharSequenceExtra(Intent.EXTRA_TEXT);
            if (text != null && text.length() > 0) {
                byte[] bytes = text.toString().getBytes(StandardCharsets.UTF_8);
                if (bytes.length <= MAX_BYTES) {
                    files.add(new String[] {"shared.rhythm.json", "text/plain", Base64.encodeToString(bytes, Base64.NO_WRAP)});
                }
            }
        }
    }

    private void read(Uri uri, String type) {
        String name = displayName(uri);
        String data = null;
        try (InputStream in = getContentResolver().openInputStream(uri)) {
            if (in != null) {
                ByteArrayOutputStream out = new ByteArrayOutputStream();
                byte[] buffer = new byte[64 * 1024];
                long total = 0;
                for (int count; (count = in.read(buffer)) > 0; ) {
                    total += count;
                    if (total > MAX_BYTES) throw new IOException("too large");
                    out.write(buffer, 0, count);
                }
                data = Base64.encodeToString(out.toByteArray(), Base64.NO_WRAP);
            }
        } catch (IOException | RuntimeException error) {
            data = null;   // no permission, gone, or too large: the page reports it
        }
        files.add(new String[] {name, type == null ? "" : type, data});
    }

    private String displayName(Uri uri) {
        try (Cursor cursor = getContentResolver().query(uri, new String[] {OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            if (cursor != null && cursor.moveToFirst() && !cursor.isNull(0)) return cursor.getString(0);
        } catch (RuntimeException error) {
            // fall back to the path
        }
        String last = uri.getLastPathSegment();
        return last == null ? "" : last;
    }

    /** Bring the editor forward like the launcher icon: the running editor if there is one, else a new one. */
    private void openEditor() {
        if (finished) return;
        finished = true;
        main.removeCallbacksAndMessages(null);
        Intent editor = new Intent(Intent.ACTION_MAIN);
        editor.addCategory(Intent.CATEGORY_LAUNCHER);
        editor.setClassName(this, "org.rhythmdesk.app.Main");
        editor.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_RESET_TASK_IF_NEEDED);
        startActivity(editor);
        finish();
    }

    @Override
    protected void onDestroy() {
        main.removeCallbacksAndMessages(null);
        if (writer != null) {
            writer.removeJavascriptInterface("rhythmDeskInbox");
            writer.destroy();
            writer = null;
        }
        super.onDestroy();
    }

    /** Read by the writer page; its methods run on a WebView thread. */
    final class Bridge {
        @JavascriptInterface public int count() { return files.size(); }
        @JavascriptInterface public String name(int index) { return files.get(index)[0]; }
        @JavascriptInterface public String type(int index) { return files.get(index)[1]; }
        @JavascriptInterface public String data(int index) { return files.get(index)[2]; }
        @JavascriptInterface public void done(boolean stored) { main.post(openEditor); }
    }
}
