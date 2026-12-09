"""Compile the Android shell classes in android/shell/src into classes2.dex: the receiving activity Inbox (1.73)
and the share bridge App, Share and SharedFiles (1.74).

Usage: python3 build_inbox.py SHELL_SRC_DIR ANDROID_JAR R8_JAR OUT_classes2.dex

  ANDROID_JAR  android.jar of Android 14 (API 34), from the SDK package platform-34-ext7_r03.zip
               (https://dl.google.com/android/repository/, SHA-1 1f2e9478d6a7601425ceaa553311dc43191f103d)
  R8_JAR       com.android.tools:r8:8.13.25 from Google's Maven repository (contains d8)

The APK's own classes.dex (the editor activity Main and its WebChromeClient) is not rebuilt: these classes
are in a second dex file, which Android 8+ (minSdk 26) loads together with the first.
"""
import subprocess
import sys
import tempfile
from pathlib import Path


def build(src, android_jar, r8_jar, out):
    sources = sorted(str(path) for path in Path(src).rglob('*.java'))
    with tempfile.TemporaryDirectory() as work:
        classes, dex = Path(work) / 'classes', Path(work) / 'dex'
        classes.mkdir()
        dex.mkdir()
        subprocess.run(['javac', '-encoding', 'UTF-8', '-source', '8', '-target', '8', '-Xlint:-options', '-Xlint:all',
                        '-Werror', '-bootclasspath', str(android_jar), '-d', str(classes), *sources], check=True)
        subprocess.run(['java', '-cp', str(r8_jar), 'com.android.tools.r8.D8', '--release', '--min-api', '26',
                        '--lib', str(android_jar), '--output', str(dex),
                        *sorted(str(path) for path in classes.rglob('*.class'))], check=True)
        Path(out).write_bytes((dex / 'classes.dex').read_bytes())
    print(f'Wrote {out} ({Path(out).stat().st_size} bytes) from {len(sources)} source file(s)')


if __name__ == '__main__':
    build(*sys.argv[1:5])
