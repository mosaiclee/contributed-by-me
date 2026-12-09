package org.rhythmdesk.app;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.content.Context;
import android.database.Cursor;
import android.database.MatrixCursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import android.provider.OpenableColumns;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

/**
 * 1.74: serves the score files RhythmDesk shares (see Share) to the app the user sends them to.
 *
 * Each shared file is cache/shared/ID/NAME, named content://org.rhythmdesk.app.shared/ID/NAME. The provider is
 * not exported: another app can read a file only with the read grant of the share intent, and only that file.
 * Nothing can be written. Copies older than a day are deleted at the next share.
 */
public final class SharedFiles extends ContentProvider {
    static final String AUTHORITY = "org.rhythmdesk.app.shared";
    static final String FOLDER = "shared";
    static final String DEFAULT_NAME = "score.rhythm.json";
    static final String SUFFIX = ".rhythm.json";
    static final int MAX_NAME_BYTES = 200;                 // file systems allow 255 bytes per name
    private static final String[] COLUMNS = {OpenableColumns.DISPLAY_NAME, OpenableColumns.SIZE};

    /** Writes a score into a new share folder and returns its content URI. */
    static Uri write(Context context, String name, String text) throws IOException {
        File root = new File(context.getCacheDir(), FOLDER);
        clean(root, System.currentTimeMillis() - Share.KEEP_MS);
        String id = UUID.randomUUID().toString();
        File folder = new File(root, id);
        if (!folder.mkdirs()) throw new IOException("cannot create " + folder);
        String safe = safeName(name);
        try (OutputStream out = new FileOutputStream(new File(folder, safe))) {
            out.write(text.getBytes(StandardCharsets.UTF_8));
        }
        return new Uri.Builder().scheme("content").authority(AUTHORITY).appendPath(id).appendPath(safe).build();
    }

    /** A file name that every file system accepts; keeps the .rhythm.json suffix when it has to shorten it. */
    static String safeName(String name) {
        String safe = name == null ? "" : name.replaceAll("[\\\\/:*?\"<>|\\p{Cntrl}]", "_").trim();
        while (safe.startsWith(".")) safe = safe.substring(1);
        if (safe.isEmpty()) return DEFAULT_NAME;
        if (bytes(safe) <= MAX_NAME_BYTES) return safe;
        String suffix = safe.endsWith(SUFFIX) ? SUFFIX : "";
        String base = safe.substring(0, safe.length() - suffix.length());
        while (!base.isEmpty() && bytes(base + suffix) > MAX_NAME_BYTES) {
            base = base.substring(0, base.offsetByCodePoints(base.length(), -1));   // drop the last character
        }
        base = base.trim();
        return base.isEmpty() ? DEFAULT_NAME : base + suffix;
    }

    private static int bytes(String text) {
        return text.getBytes(StandardCharsets.UTF_8).length;
    }

    /** The shared file a URI's path names (ID/NAME), or null for anything else. */
    static File resolve(File root, List<String> segments) {
        if (segments == null || segments.size() != 2) return null;
        String id = segments.get(0), name = segments.get(1);
        if (!id.matches("[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")) return null;
        if (!name.equals(safeName(name)) || name.equals("..")) return null;
        File file = new File(new File(root, id), name);
        return file.isFile() ? file : null;
    }

    /** Deletes share folders last changed before the given time. */
    static void clean(File root, long before) {
        File[] folders = root.listFiles();
        if (folders == null) return;
        for (File folder : folders) {
            if (folder.lastModified() >= before) continue;
            File[] files = folder.listFiles();
            if (files != null) for (File file : files) file.delete();
            folder.delete();
        }
    }

    private File file(Uri uri) throws FileNotFoundException {
        Context context = getContext();
        File file = context == null ? null : resolve(new File(context.getCacheDir(), FOLDER), uri.getPathSegments());
        if (file == null) throw new FileNotFoundException(uri.toString());
        return file;
    }

    @Override
    public boolean onCreate() {
        return true;
    }

    @Override
    public ParcelFileDescriptor openFile(Uri uri, String mode) throws FileNotFoundException {
        if (!"r".equals(mode)) throw new FileNotFoundException("read only: " + uri);
        return ParcelFileDescriptor.open(file(uri), ParcelFileDescriptor.MODE_READ_ONLY);
    }

    @Override
    public Cursor query(Uri uri, String[] projection, String selection, String[] selectionArgs, String sortOrder) {
        File file;
        try {
            file = file(uri);
        } catch (FileNotFoundException error) {
            return null;
        }
        List<String> names = new ArrayList<>();
        List<Object> values = new ArrayList<>();
        for (String column : projection == null ? COLUMNS : projection) {
            if (OpenableColumns.DISPLAY_NAME.equals(column)) {
                names.add(column);
                values.add(file.getName());
            } else if (OpenableColumns.SIZE.equals(column)) {
                names.add(column);
                values.add(file.length());
            }
        }
        MatrixCursor cursor = new MatrixCursor(names.toArray(new String[0]), 1);
        cursor.addRow(values.toArray());
        return cursor;
    }

    @Override
    public String getType(Uri uri) {
        return Share.TYPE;
    }

    @Override
    public Uri insert(Uri uri, ContentValues values) {
        throw new UnsupportedOperationException("read only");
    }

    @Override
    public int delete(Uri uri, String selection, String[] selectionArgs) {
        return 0;
    }

    @Override
    public int update(Uri uri, ContentValues values, String selection, String[] selectionArgs) {
        return 0;
    }
}
