"""Build the Android editor page (APK assets/index.html) from the shared Win11 sources.

Usage: python3 build_android_page.py WIN11_PACKAGE_DIR ANDROID_SOURCE_DIR OUT.html

The Android page is the Win11 page rendered by source/build_ui.py with
  - the Android app module (ANDROID_SOURCE_DIR/app.js) in place of source/ui/app.js,
  - six Android help entries (ANDROID_SOURCE_DIR/guide-entries.json: label -> HTML), and
  - the recorded samples (WIN11_PACKAGE_DIR/sounds/recorded-samples.js) inlined instead of loaded from a
    file, followed by the Android storage bridge (ANDROID_SOURCE_DIR/bridge.js).
This rebuilds the page of RhythmDesk-Android-1.70.apk byte for byte from the 1.70 sources (checked
when 1.71 was made), so later rounds can edit the shared sources once and build both platforms.
"""
import importlib.util
import json
import sys
from pathlib import Path

SAMPLES_TAG = '<script src="sounds/recorded-samples.js"></script>'
sys.dont_write_bytecode = True  # keep source/ free of __pycache__


def build(package, android):
    spec = importlib.util.spec_from_file_location('build_ui', package / 'source' / 'build_ui.py')
    build_ui = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_ui)
    page = build_ui.render(android_app=(android / 'app.js').read_text(encoding='utf-8'),
                           guide_entries=json.loads((android / 'guide-entries.json').read_text(encoding='utf-8')))
    if page.count(SAMPLES_TAG) != 1:
        raise SystemExit('expected one recorded-samples script tag')
    samples = (package / 'sounds' / 'recorded-samples.js').read_text(encoding='utf-8')
    bridge = (android / 'bridge.js').read_text(encoding='utf-8')
    return page.replace(SAMPLES_TAG, '<script>\n' + samples + bridge + '</script>')


if __name__ == '__main__':
    package, android, out = (Path(arg) for arg in sys.argv[1:4])
    out.write_bytes(build(package, android).encode('utf-8'))
    print(f'Wrote {out}')
