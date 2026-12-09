package org.rhythmdesk.app;

import android.app.Activity;
import android.content.ClipData;
import android.content.ComponentName;
import android.content.Intent;
import android.net.Uri;
import android.webkit.JavascriptInterface;

import java.io.IOException;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * 1.74: the JavaScript interface rhythmDeskShare of the editor page (App adds it to Main's WebView).
 *
 * share(name, text, title) writes the score file into the app's cache and opens the system share sheet
 * (ACTION_SEND with the file, read through SharedFiles), so the user can send it to a chat app, email,
 * a cloud drive and so on. The receiving app may read only that file. It returns true once the share sheet
 * is opening, and false when the file could not be written or the sheet could not be opened, so the page can
 * save the file instead.
 */
final class Share {
    static final String NAME = "rhythmDeskShare";
    static final String TYPE = "application/json";
    static final int MAX_CHARS = 32 * 1024 * 1024;          // the page's scores are far smaller
    static final long KEEP_MS = 24L * 60 * 60 * 1000;      // shared copies older than a day are deleted
    static final long OPEN_TIMEOUT_MS = 5000;

    private static final int WAITING = 0, OPENING = 1, ABANDONED = 2;

    private final Activity activity;

    Share(Activity activity) {
        this.activity = activity;
    }

    /** Called by the page on the WebView's bridge thread; the share sheet opens on the main thread. */
    @JavascriptInterface
    public boolean share(String name, String text, String title) {
        if (text == null || text.length() > MAX_CHARS) return false;
        final Uri uri;
        try {
            uri = SharedFiles.write(activity, name, text);
        } catch (IOException | RuntimeException error) {
            return false;
        }
        Intent send = new Intent(Intent.ACTION_SEND);
        send.setType(TYPE);
        send.putExtra(Intent.EXTRA_STREAM, uri);
        send.setClipData(new ClipData(uri.getLastPathSegment(), new String[] {TYPE}, new ClipData.Item(uri)));
        send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
        final Intent chooser = Intent.createChooser(send, title == null || title.isEmpty() ? null : title);
        // RhythmDesk itself accepts score files (Inbox); sending a score to itself is not useful.
        chooser.putExtra(Intent.EXTRA_EXCLUDE_COMPONENTS, new ComponentName[] {new ComponentName(activity, Inbox.class)});

        final AtomicInteger state = new AtomicInteger(WAITING);
        final AtomicBoolean opened = new AtomicBoolean();
        final CountDownLatch done = new CountDownLatch(1);
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (!state.compareAndSet(WAITING, OPENING) || activity.isFinishing()) return;
                    activity.startActivity(chooser);
                    opened.set(true);
                } catch (RuntimeException error) {
                    opened.set(false);
                } finally {
                    done.countDown();
                }
            }
        });
        try {
            if (!done.await(OPEN_TIMEOUT_MS, TimeUnit.MILLISECONDS) && state.compareAndSet(WAITING, ABANDONED)) {
                return false;   // the main thread did not get to it: the page saves the file instead
            }
            done.await();       // the sheet is being opened right now
        } catch (InterruptedException error) {
            Thread.currentThread().interrupt();
            return state.compareAndSet(WAITING, ABANDONED) ? false : opened.get();
        }
        return opened.get();
    }
}
