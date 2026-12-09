"""Build the iOS app page (ios/index.html, bundled in the app as index.html) from the shared Win11 sources.

Usage: python3 build_ios_page.py WIN11_PACKAGE_DIR IOS_SOURCE_DIR OUT.html

The iOS page is the page rendered by source/build_ui.py with the shared app module (the one the iPhone web
edition uses), and
  - three iOS help entries in Chinese and English (IOS_SOURCE_DIR/guide-entries.json: label -> HTML),
  - the recorded samples (WIN11_PACKAGE_DIR/sounds/recorded-samples.js) inlined instead of loaded from a
    file, followed by the iOS bridge (IOS_SOURCE_DIR/bridge.js), and
  - without the two links to apple-touch-icon.png: the app has its own icon, and the page, loaded at
    https://rhythmdesk.invalid/, would otherwise ask the network for the file.
"""
import importlib.util
import json
import sys
from pathlib import Path

SAMPLES_TAG = '<script src="sounds/recorded-samples.js"></script>'
ICON_LINKS = ('<link rel="icon" type="image/png" href="apple-touch-icon.png">\n',
              '<link rel="apple-touch-icon" href="apple-touch-icon.png">\n')
sys.dont_write_bytecode = True  # keep source/ free of __pycache__


def build(package, ios):
    spec = importlib.util.spec_from_file_location('build_ui', package / 'source' / 'build_ui.py')
    build_ui = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(build_ui)
    page = build_ui.render(guide_entries=json.loads((ios / 'guide-entries.json').read_text(encoding='utf-8')))
    for tag in (SAMPLES_TAG,) + ICON_LINKS:
        if page.count(tag) != 1:
            raise SystemExit('expected exactly one ' + tag.strip())
    for link in ICON_LINKS:
        page = page.replace(link, '')
    samples = (package / 'sounds' / 'recorded-samples.js').read_text(encoding='utf-8')
    bridge = (ios / 'bridge.js').read_text(encoding='utf-8')
    return page.replace(SAMPLES_TAG, '<script>\n' + samples + bridge + '</script>')


if __name__ == '__main__':
    package, ios, out = (Path(arg) for arg in sys.argv[1:4])
    out.write_bytes(build(package, ios).encode('utf-8'))
    print(f'Wrote {out}')
