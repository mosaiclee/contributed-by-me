package org.rhythmdesk.app;

import java.io.File;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.UUID;

/**
 * 1.74: checks the parts of SharedFiles that decide which file another app may read. They use only java.*,
 * so they run on a desktop JVM with android.jar on the class path (the Android classes are only loaded):
 *
 *   javac -d out -cp android.jar android/shell/src/org/rhythmdesk/app/*.java android/shell/test/org/rhythmdesk/app/SharedFilesTest.java
 *   LC_ALL=C.UTF-8 java -cp out:android.jar org.rhythmdesk.app.SharedFilesTest   (Android names files in UTF-8)
 */
public final class SharedFilesTest {
    private static int checks;

    private static void check(boolean ok, String what) {
        checks++;
        if (!ok) throw new AssertionError(what);
    }

    private static void name(String input, String expected) {
        String safe = SharedFiles.safeName(input);
        check(safe.equals(expected), "safeName(" + input + ") = " + safe + ", expected " + expected);
        check(SharedFiles.safeName(safe).equals(safe), "safeName is stable for " + safe);
    }

    public static void main(String[] args) throws IOException {
        name("鼓谱 A.rhythm.json", "鼓谱 A.rhythm.json");
        name("a/b\\c:d*e?f\"g<h>i|j.rhythm.json", "a_b_c_d_e_f_g_h_i_j.rhythm.json");
        name("tab\there\u0000.rhythm.json", "tab_here_.rhythm.json");
        name("..hidden.rhythm.json", "hidden.rhythm.json");
        name("  spaced  ", "spaced");
        name("", SharedFiles.DEFAULT_NAME);
        name(null, SharedFiles.DEFAULT_NAME);
        name("...", SharedFiles.DEFAULT_NAME);
        name("../../etc/passwd", "_.._etc_passwd");

        char[] han = new char[120];
        Arrays.fill(han, '鼓');                                   // 3 bytes each in UTF-8
        String long1 = SharedFiles.safeName(new String(han) + SharedFiles.SUFFIX);
        check(long1.getBytes(StandardCharsets.UTF_8).length <= SharedFiles.MAX_NAME_BYTES, "long name fits");
        check(long1.endsWith(SharedFiles.SUFFIX) && long1.startsWith("鼓鼓鼓"), "long name keeps its suffix: " + long1);
        check(SharedFiles.safeName(long1).equals(long1), "shortened name is stable");
        StringBuilder emoji = new StringBuilder();
        for (int i = 0; i < 80; i++) emoji.appendCodePoint(0x1F941);   // drum emoji, a surrogate pair
        String long2 = SharedFiles.safeName(emoji + SharedFiles.SUFFIX);
        check(long2.getBytes(StandardCharsets.UTF_8).length <= SharedFiles.MAX_NAME_BYTES, "emoji name fits");
        check(new String(long2.getBytes(StandardCharsets.UTF_8), StandardCharsets.UTF_8).equals(long2),
            "no character is cut in half");
        check(long2.endsWith(SharedFiles.SUFFIX), "emoji name keeps its suffix");
        char[] latin = new char[400];
        Arrays.fill(latin, 'x');
        String long3 = SharedFiles.safeName(new String(latin));
        check(long3.length() == SharedFiles.MAX_NAME_BYTES, "a name without the suffix is cut to the limit");

        File root = Files.createTempDirectory("shared").toFile();
        String id = UUID.randomUUID().toString();
        File folder = new File(root, id);
        check(folder.mkdirs(), "mkdirs");
        File score = new File(folder, "鼓谱 A.rhythm.json");
        Files.write(score.toPath(), "{}".getBytes(StandardCharsets.UTF_8));
        check(score.equals(SharedFiles.resolve(root, Arrays.asList(id, "鼓谱 A.rhythm.json"))), "a shared file resolves");
        check(SharedFiles.resolve(root, Arrays.asList(id, "other.rhythm.json")) == null, "a missing file does not");
        check(SharedFiles.resolve(root, Arrays.asList(id, "..")) == null, "..");
        check(SharedFiles.resolve(root, Arrays.asList(id, "../" + id + "/鼓谱 A.rhythm.json")) == null, "path in a name");
        check(SharedFiles.resolve(root, Arrays.asList("..", id)) == null, "parent as ID");
        check(SharedFiles.resolve(root, Arrays.asList(id.toUpperCase(), "鼓谱 A.rhythm.json")) == null, "ID format");
        check(SharedFiles.resolve(root, Arrays.asList(id)) == null, "one segment");
        check(SharedFiles.resolve(root, Arrays.asList(id, "鼓谱 A.rhythm.json", "x")) == null, "three segments");
        check(SharedFiles.resolve(root, null) == null, "no path");
        check(SharedFiles.resolve(root, Arrays.asList(id, "")) == null, "empty name");

        File old = new File(root, UUID.randomUUID().toString());
        check(old.mkdirs(), "mkdirs old");
        Files.write(new File(old, "old.rhythm.json").toPath(), "{}".getBytes(StandardCharsets.UTF_8));
        check(old.setLastModified(System.currentTimeMillis() - Share.KEEP_MS - 60000), "age the old folder");
        SharedFiles.clean(root, System.currentTimeMillis() - Share.KEEP_MS);
        check(!old.exists(), "a folder older than a day is deleted");
        check(score.isFile(), "a new share is kept");
        SharedFiles.clean(new File(root, "missing"), 0);
        check(score.delete() && folder.delete() && root.delete(), "clean up");
        System.out.println("PASS SharedFiles checks (" + checks + ").");
    }
}
