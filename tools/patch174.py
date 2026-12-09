"""RhythmDesk 1.73 -> 1.74: Android shares a score with other apps through the system share sheet.

Usage: python3 patch174.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML [ANDROID_SOURCE_DIR]]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Shared edits (app.js, i18n.js)
must match in the Win11 source file and in the Android page (and in android/source/app.js); Android-only
edits (the Android help entries) must match in the Android page and in ANDROID_SOURCE_DIR (android/source:
app.js, guide-entries.json), so the page rebuilt from android/source by build_android_page.py
equals the patched page. Each edit must match the stated number of times (default once) everywhere it
applies. Nothing is written unless every edit applies.

The Android shell part of 1.74 (the share bridge and the manifest) is not a page edit: see
android/shell/src/org/rhythmdesk/app/App.java, Share.java, SharedFiles.java, tools/build_inbox.py and
tools/android_manifest.py.
"""
import json
import re
import sys
from pathlib import Path

OLD, NEW = '1.73', '1.74'
FILES = {
    'app': 'app.js', 'i18n': 'i18n.js',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}
# Android-only files in android/source (not in the Win11 package).
ANDROID_FILES = {'guide_android': 'guide-entries.json'}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'share': '需求：从 RhythmDesk 直接把鼓谱分享到其他应用',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Share a score through the Android shell
section('share')
edit('app', """  const shared = portable;
  const name = safeFileName(shared.title) + '.rhythm.json';
  const file = new File([JSON.stringify(shared)], name, {type: 'application/json'});
  if (navigator.canShare?.({files: [file]})) {""", """  const shared = portable;
  const name = safeFileName(shared.title) + '.rhythm.json';
  const text = JSON.stringify(shared);
  // 1.74: the Android app opens the system share sheet through its shell (rhythmDeskShare, see android/shell);
  // when that is missing or cannot open, the file is saved as before.
  if (globalThis.rhythmDeskShare?.share) {
    try { if (globalThis.rhythmDeskShare.share(name, text, t('share.chooser'))) return; }
    catch { /* save the file below */ }
  }
  const file = new File([text], name, {type: 'application/json'});
  if (navigator.canShare?.({files: [file]})) {""")
edit('i18n', """    'share.menu': '分享鼓谱…',""", """    'share.menu': '分享鼓谱…',
    'share.chooser': '分享鼓谱',""")
edit('i18n', """    'share.menu': 'Share Rhythm…',""", """    'share.menu': 'Share Rhythm…',
    'share.chooser': 'Share score',""")

# ================================================================ Guide and about text
section('common')
edit('guide_android', """分享优先使用系统分享面板，不支持时保存文件；会尝试携带编号预设录音，超出采样预算时先请你确认。""",
     """「分享鼓谱…」打开系统分享面板，选择微信、QQ、邮件、网盘等应用即可发送鼓谱文件（.rhythm.json），对方用 RhythmDesk 打开即可加入谱库；分享面板无法打开时改为保存文件。分享会尝试携带编号预设录音，超出采样预算时先请你确认。""")
edit('guide_android', """Share uses the system share sheet where supported, otherwise it saves a file. It tries to include numbered-preset recordings and asks for confirmation if the sample budget would be exceeded.""",
     """Share Rhythm… opens the system share sheet: pick a chat app, email, a cloud drive and so on to send the .rhythm.json file, which the recipient opens in RhythmDesk. If the sheet cannot open, it saves a file instead. Sharing tries to include numbered-preset recordings and asks for confirmation if the sample budget would be exceeded.""")
edit('i18n', """    'help.aboutUpdate': '本版：Android 版可以从其他应用直接打开鼓谱文件：在「用其他应用打开」或「分享」中选择 RhythmDesk，鼓谱即加入本地谱库并打开。上一版（1.72）：在手机或平板上点速度弹窗的 BPM 数字输入时，弹窗自动移到屏幕上方，不被输入键盘遮住。',""",
     """    'help.aboutUpdate': '本版：Android 版的「分享鼓谱…」直接打开系统分享面板，可把鼓谱发到微信、QQ、邮件、网盘等应用。上一版（1.73）：Android 版可以从其他应用直接打开鼓谱文件：在「用其他应用打开」或「分享」中选择 RhythmDesk，鼓谱即加入本地谱库并打开。',""")
edit('i18n', """    'help.aboutUpdate': 'In this release the Android app opens score files from other apps: choose RhythmDesk under Open with or Share, and the score joins your local library and opens. 1.72 moved a tempo dialog to the top of the screen when you touch its BPM number on a phone or tablet, so the on-screen keyboard no longer covers it.',""",
     """    'help.aboutUpdate': 'In this release Share Rhythm… in the Android app opens the system share sheet, so you can send a score to a chat app, email, a cloud drive and so on. 1.73 let the Android app open score files from other apps: choose RhythmDesk under Open with or Share, and the score joins your local library and opens.',""")

# ---------------------------------------------------------------- Version 1.73 -> 1.74 (same date as 1.73)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
ANDROID_APP_VERSION_COUNT = 2
DATES = {}  # 1.74 is released on 2026-12-09 like 1.73: no date changes
ANDROID_DATE_COUNT = 0
OLD_DATE, NEW_DATE = '2026-12-09', '2026-12-09'
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.74 更新：Android 版的「分享鼓谱…」（谱库卡片菜单和编辑器「⋯」菜单）直接打开系统分享面板，'
               '可把鼓谱文件发到微信、QQ、邮件、网盘等应用；对方用 RhythmDesk 打开即可加入谱库。'
               'Windows 11 与 iPhone 版功能不变。')


def apply(text, edits, label):
    for kind, old, new, _, count in edits:
        found = text.count(old)
        if found != count:
            raise SystemExit(f'{label}: [{kind}] expected {count} match(es), found {found}: {old[:90]!r}')
        text = text.replace(old, new)
    return text


def bump(text, expected, label):
    # Version strings only ("1.72 ·", '1.72', -1.72.json); code comments keep the version that introduced them.
    text, found = re.subn(re.escape(OLD) + r"(?= ·|'|\.json)", NEW, text)
    if found != expected:
        raise SystemExit(f'{label}: expected {expected} version strings, found {found}')
    return text


def redate(text, expected, label):
    found = text.count(OLD_DATE)
    if found != expected:
        raise SystemExit(f'{label}: expected {expected} × {OLD_DATE}, found {found}')
    return text.replace(OLD_DATE, NEW_DATE)


def readme(text, label):
    head = f'{OLD} · 鼓谱工作台'
    if text.count(head) != 1 or text.count(f'\n{OLD} 更新：') != 1:
        raise SystemExit(f'{label}: unexpected readme head')
    text = text.replace(head, f'{NEW} · 鼓谱工作台')
    return text.replace(f'\n{OLD} 更新：', '\n' + README_LINE + f'\n{OLD} 更新：')


def guide_entries(raw, label):
    entries = json.loads(raw)
    edits = [e for e in EDITS if e[0] == 'guide_android']
    for kind, old, new, _, count in edits:
        found = sum(value.count(old) for value in entries.values())
        if found != count:
            raise SystemExit(f'{label}: [{kind}] expected {count} match(es), found {found}: {old[:90]!r}')
        entries = {key: value.replace(old, new) for key, value in entries.items()}
    return json.dumps(entries, ensure_ascii=False, indent=1)


def main():
    package = Path(sys.argv[1])
    ui = package / 'source' / 'ui'
    android = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    android_source = Path(sys.argv[3]) if len(sys.argv) > 3 else None
    results = {}
    for kind, name in FILES.items():
        text = (ui / name).read_text(encoding='utf-8')
        text = apply(text, [e for e in EDITS if e[0] == kind], f'Win11 {name}')
        if kind in VERSION_FILES:
            text = bump(text, VERSION_FILES[kind], f'Win11 {name}')
        if kind in DATES:
            text = redate(text, DATES[kind], f'Win11 {name}')
        results[ui / name] = text
    for name, count in PACKAGE_FILES:
        path = package / name
        text = path.read_text(encoding='utf-8')
        if text.count(OLD) != count:
            raise SystemExit(f'{name}: expected {count} × {OLD}, found {text.count(OLD)}')
        results[path] = text.replace(OLD, NEW)
    for name in ['Readme.txt', 'source/Readme-Win11.txt']:
        path = package / name
        results[path] = readme(path.read_text(encoding='utf-8'), name)
    if android:
        page = android.read_text(encoding='utf-8')
        page = apply(page, [e for e in EDITS if e[0] != 'guide_android'], 'Android index.html')
        # The help entries sit in the page as written in guide-entries.json.
        page = apply(page, [e for e in EDITS if e[0] == 'guide_android'], 'Android index.html (help)')
        page = bump(page, ANDROID_VERSION_COUNT, 'Android index.html')
        results[android] = redate(page, ANDROID_DATE_COUNT, 'Android index.html') if ANDROID_DATE_COUNT else page
    if android_source:
        app = (android_source / 'app.js').read_text(encoding='utf-8')
        app = apply(app, [e for e in EDITS if e[0] == 'app'], 'android/source/app.js')
        results[android_source / 'app.js'] = bump(app, ANDROID_APP_VERSION_COUNT, 'android/source/app.js')
        entries = android_source / 'guide-entries.json'
        results[entries] = guide_entries(entries.read_text(encoding='utf-8'), 'android/source/guide-entries.json')
    for path, text in results.items():
        path.write_bytes(text.encode('utf-8'))
    print(f'Applied {len(EDITS)} edits' + (' to the Win11 sources, the Android page and android/source.' if android_source
                                          else ' and the Android page.' if android else ' to the Win11 sources.'))


if __name__ == '__main__':
    main()
