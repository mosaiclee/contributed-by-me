"""Write RhythmDesk's binary AndroidManifest.xml (Android binary XML) from the description below.

Usage: python3 android_manifest.py VERSION OUT.xml [CHECK_OLD_MANIFEST OLD_VERSION]

1.73 adds the activity .Inbox, which receives score files that other apps share with RhythmDesk or
open in it ("Open with" / "Share"). The launcher activity .Main is unchanged, so home-screen icons keep
working. With CHECK_OLD_MANIFEST the 1.72 manifest (without .Inbox) is encoded first and must equal that
file byte for byte, which shows the encoder writes the same format as the original build.
"""
import struct
import sys
from pathlib import Path

ANDROID = 'http://schemas.android.com/apk/res/android'
# android.R.attr and android.R.style values, read from the Android 14 (API 34) android.jar.
ATTR = {
    'theme': 0x01010000, 'label': 0x01010001, 'icon': 0x01010002, 'name': 0x01010003,
    'exported': 0x01010010, 'excludeFromRecents': 0x01010017, 'configChanges': 0x0101001f,
    'mimeType': 0x01010026, 'minSdkVersion': 0x0101020c, 'versionCode': 0x0101021b,
    'versionName': 0x0101021c, 'noHistory': 0x0101022d, 'targetSdkVersion': 0x01010270,
}
THEME_TRANSLUCENT_NO_TITLE_BAR = 0x01030010
APP_ICON = 0x7f010000            # the launcher icon in resources.arsc (unchanged)
CONFIG_CHANGES = 0x4a0           # keyboardHidden | orientation | screenSize, as before
# Attribute names with resource IDs, in string-pool order: the original nine first, then the 1.73 ones.
MAPPED = ['icon', 'label', 'name', 'exported', 'configChanges', 'minSdkVersion', 'versionCode', 'versionName',
          'targetSdkVersion', 'theme', 'excludeFromRecents', 'mimeType', 'noHistory']
# Score files are JSON (.rhythm.json, older .djjson). Apps label them differently, so accept the common labels.
OPEN_TYPES = ['application/json', 'text/json', 'application/octet-stream', 'text/plain']
SHARE_TYPES = ['application/json', 'text/json', 'application/octet-stream']  # not text/plain: every text share


class Str(str):
    """A string attribute value (type 0x03)."""


class Ref(int):
    """A resource reference (type 0x01)."""


class Hex(int):
    """An integer written in hex (type 0x11)."""


def filter_(action, types):
    return ('intent-filter', [], [('action', [('name', Str(action))], []),
                                  ('category', [('name', Str('android.intent.category.DEFAULT'))], [])]
            + [('data', [('mimeType', Str(kind))], []) for kind in types])


def manifest(version, inbox=True):
    main = ('activity', [('name', Str('.Main')), ('exported', True), ('configChanges', Hex(CONFIG_CHANGES))], [
        ('intent-filter', [], [('action', [('name', Str('android.intent.action.MAIN'))], []),
                               ('category', [('name', Str('android.intent.category.LAUNCHER'))], [])])])
    activities = [main]
    if inbox:
        activities.append(('activity', [
            ('theme', Ref(THEME_TRANSLUCENT_NO_TITLE_BAR)), ('name', Str('.Inbox')), ('exported', True),
            ('excludeFromRecents', True), ('configChanges', Hex(CONFIG_CHANGES)), ('noHistory', True)], [
            filter_('android.intent.action.VIEW', OPEN_TYPES),
            filter_('android.intent.action.SEND', SHARE_TYPES),
            filter_('android.intent.action.SEND_MULTIPLE', SHARE_TYPES)]))
    return ('manifest', [('package', Str('org.rhythmdesk.app')), ('versionCode', int(version.replace('.', ''))),
                         ('versionName', Str(version))], [
        ('uses-sdk', [('minSdkVersion', 26), ('targetSdkVersion', 34)], []),
        ('application', [('label', Str('RhythmDesk')), ('icon', Ref(APP_ICON))], activities)])


def chunk(kind, header, body):
    return struct.pack('<HHI', kind, len(header) + 8, len(header) + 8 + len(body)) + header + body


def encode(root):
    pool = [name for name in MAPPED]
    index = {}

    def add(text):
        if text not in index:
            index[text] = len(pool)
            pool.append(text)
    for i, name in enumerate(MAPPED):
        index[name] = i
    add('android')
    add(ANDROID)

    def collect(node):
        tag, attrs, children = node
        add(tag)
        for name, value in attrs:
            if isinstance(value, Str):
                add(str(value))
            if name not in ATTR:
                add(name)
        for child in children:
            collect(child)
    collect(root)

    # String pool, UTF-8 (flag 0x100), as in the original manifest.
    data, offsets = b'', []
    for text in pool:
        raw = text.encode('utf-8')
        assert len(text) < 128 and len(raw) < 128, text
        offsets.append(len(data))
        data += bytes([len(text), len(raw)]) + raw + b'\0'
    data += b'\0' * (-len(data) % 4)
    start = 28 + 4 * len(pool)
    strings = chunk(0x0001, struct.pack('<IIIII', len(pool), 0, 0x100, start, 0),
                    struct.pack('<%dI' % len(pool), *offsets) + data)
    resources = chunk(0x0180, b'', struct.pack('<%dI' % len(MAPPED), *(ATTR[name] for name in MAPPED)))
    line = struct.pack('<Ii', 1, -1)
    ns = index[ANDROID]

    def value(v):
        if isinstance(v, Str):
            return index[str(v)], 0x03, index[str(v)]
        if isinstance(v, bool):
            return -1, 0x12, 0xffffffff if v else 0
        if isinstance(v, Ref):
            return -1, 0x01, int(v)
        if isinstance(v, Hex):
            return -1, 0x11, int(v)
        return -1, 0x10, int(v)

    def element(node):
        tag, attrs, children = node
        # Attributes without a resource ID first, then by resource ID: the framework's parser walks them in this order.
        ordered = sorted(attrs, key=lambda item: (item[0] in ATTR, ATTR.get(item[0], 0)))
        body = struct.pack('<iiHHHHHH', -1, index[tag], 20, 20, len(ordered), 0, 0, 0)
        for name, v in ordered:
            raw, kind, payload = value(v)
            body += struct.pack('<iiiHBBI', ns if name in ATTR else -1, index[name], raw, 8, 0, kind, payload)
        out = chunk(0x0102, line, body)
        for child in children:
            out += element(child)
        return out + chunk(0x0103, line, struct.pack('<ii', -1, index[tag]))

    namespace = struct.pack('<ii', index['android'], ns)
    body = strings + resources + chunk(0x0100, line, namespace) + element(root) + chunk(0x0101, line, namespace)
    return struct.pack('<HHI', 0x0003, 8, 8 + len(body)) + body


def encode_old(version):
    """The pre-1.73 manifest: same pool order, only the original nine mapped names."""
    global MAPPED
    saved, MAPPED = MAPPED, MAPPED[:9]
    try:
        return encode(manifest(version, inbox=False))
    finally:
        MAPPED = saved


if __name__ == '__main__':
    version, out = sys.argv[1], Path(sys.argv[2])
    if len(sys.argv) > 4:
        old, old_version = Path(sys.argv[3]).read_bytes(), sys.argv[4]
        if encode_old(old_version) != old:
            raise SystemExit('the encoder does not reproduce the old manifest')
        print(f'Re-encoded the {old_version} manifest byte for byte ({len(old)} bytes).')
    data = encode(manifest(version))
    out.write_bytes(data)
    print(f'Wrote {out} ({len(data)} bytes), versionCode {version.replace(".", "")}, versionName {version}')
