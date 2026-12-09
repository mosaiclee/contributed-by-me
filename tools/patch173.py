"""RhythmDesk 1.72 -> 1.73: Android receives score files that other apps share with it or open in it.

Usage: python3 patch173.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML [ANDROID_SOURCE_DIR]]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Shared edits (app.js, i18n.js)
must match in the Win11 source file and in the Android page; Android-only edits (the storage bridge and
the Android help entries) must match in the Android page and in ANDROID_SOURCE_DIR (android/source:
app.js, bridge.js, guide-entries.json), so the page rebuilt from android/source by build_android_page.py
equals the patched page. Each edit must match the stated number of times (default once) everywhere it
applies. Nothing is written unless every edit applies.

The Android shell part of 1.73 (the receiving activity and the manifest) is not a page edit: see
android/shell/src/org/rhythmdesk/app/Inbox.java, tools/build_inbox.py and tools/android_manifest.py.
"""
import json
import re
import sys
from pathlib import Path

OLD, NEW = '1.72', '1.73'
FILES = {
    'app': 'app.js', 'i18n': 'i18n.js',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}
# Android-only files in android/source (not in the Win11 package).
ANDROID_FILES = {'bridge': 'bridge.js', 'guide_android': 'guide-entries.json'}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'receive': '需求：其他应用分享或「用其他应用打开」鼓谱文件时，可以直接选择 RhythmDesk，打开并加入鼓谱',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Open a received score like Import
section('receive')
edit('app', """el.file.addEventListener('change', async () => {
  const file = el.file.files[0];
  el.file.value = '';
  if (!file) return;
  try {
    let data;
    try { data = JSON.parse(await file.text()); }
    catch { throw new Error(t('msg.fileNotJson')); }
    const project = readProject(data);
    openNewScore(project, t('msg.opened', {title: project.title}));
  } catch (error) { notify(error.message); }
});""", """// 1.73: Import, and on Android the score files other apps share with RhythmDesk (see the Android bridge),
// open a file the same way: as a new score in the library.
function openScoreText(text) {
  let data;
  try { data = JSON.parse(text); }
  catch { throw new Error(t('msg.fileNotJson')); }
  const project = readProject(data);
  openNewScore(project, t('msg.opened', {title: project.title}));
}
el.file.addEventListener('change', async () => {
  const file = el.file.files[0];
  el.file.value = '';
  if (!file) return;
  try { openScoreText(await file.text()); }
  catch (error) { notify(error.message); }
});""")
edit('bridge', """      notify(t('msg.exportFailed'));
      finish(false);
    }
  };
})();
""", """      notify(t('msg.exportFailed'));
      finish(false);
    }
  };
})();
// 1.73: score files other apps share with RhythmDesk or open in it ("Share", "Open with"). The shell's Inbox
// activity stores each file in the IndexedDB database rhythmdesk-inbox of this page's origin, announces it on
// the BroadcastChannel of that name and brings the editor forward. Each waiting file opens like Import and is
// then deleted. The page also looks when it loads and whenever it becomes visible, so a file stored while the
// editor was closed is not missed.
(() => {
  const INBOX = 'rhythmdesk-inbox';
  let running = null, again = false;
  const take = () => new Promise((resolve, reject) => {
    const request = indexedDB.open(INBOX, 1);
    request.onupgradeneeded = () => request.result.createObjectStore('files', {autoIncrement: true});
    request.onerror = () => reject(request.error);
    request.onsuccess = () => {
      const db = request.result, files = [];
      const tx = db.transaction('files', 'readwrite');
      tx.objectStore('files').openCursor().onsuccess = event => {
        const cursor = event.target.result;
        if (!cursor) return;
        files.push(cursor.value);
        cursor.delete();
        cursor.continue();
      };
      tx.oncomplete = () => { db.close(); resolve(files); };
      tx.onerror = tx.onabort = () => { db.close(); reject(tx.error); };
    };
  });
  const text = data => new TextDecoder().decode(Uint8Array.from(atob(data), char => char.charCodeAt(0)));
  const open = file => {
    try {
      if (typeof file.data !== 'string') throw new Error(t('msg.receiveFailed', {name: file.name || '?'}));
      const score = text(file.data);
      document.querySelectorAll('dialog[open]').forEach(dialog => dialog.close());
      openScoreText(score);
    } catch (error) { notify(error.message); }
  };
  const receive = async () => {
    if (running) { again = true; return running; }
    running = (async () => {
      do {
        again = false;
        let files;
        try { files = await take(); } catch { return; }
        files.forEach(open);
      } while (again);
    })();
    try { await running; } finally { running = null; }
  };
  globalThis.rhythmDeskReceiveFiles = receive;
  addEventListener('load', receive);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) receive(); });
  try { new BroadcastChannel(INBOX).onmessage = receive; } catch { /* the visibility check still finds the files */ }
})();
""")
edit('i18n', """    'msg.fileNotJson': '文件无法读取为节奏 JSON。',""",
     """    'msg.fileNotJson': '文件无法读取为节奏 JSON。',
    'msg.receiveFailed': '无法读取「{name}」：发送它的应用没有允许 RhythmDesk 打开，或文件超过 32 MB。',""")
edit('i18n', """    'msg.fileNotJson': 'This file cannot be read as rhythm JSON.',""",
     """    'msg.fileNotJson': 'This file cannot be read as rhythm JSON.',
    'msg.receiveFailed': 'Could not read “{name}”: the app that sent it did not let RhythmDesk open it, or it is larger than 32 MB.',""")

# ================================================================ Guide and about text
section('common')
edit('guide_android', """分享优先使用系统分享面板，不支持时保存文件；会尝试携带编号预设录音，超出采样预算时先请你确认。""",
     """分享优先使用系统分享面板，不支持时保存文件；会尝试携带编号预设录音，超出采样预算时先请你确认。收到鼓谱文件时（.rhythm.json），在微信、QQ、文件管理等应用里点「用其他应用打开」或「分享」，选择 RhythmDesk，鼓谱会作为新鼓谱加入本地谱库并打开；一次分享多个文件时全部加入，打开最后一个。文件不是鼓谱时会提示，不会加入谱库。""")
edit('guide_android', """It tries to include numbered-preset recordings and asks for confirmation if the sample budget would be exceeded.""",
     """It tries to include numbered-preset recordings and asks for confirmation if the sample budget would be exceeded. To open a .rhythm.json score you received, choose Open with or Share in the app that has it (a chat app or file manager, for example) and pick RhythmDesk: the score joins the local library as a new score and opens. Several shared files are all added and the last one opens. A file that is not a score is reported and not added.""")
edit('i18n', """    'help.aboutUpdate': '本版：在手机或平板上点速度弹窗的 BPM 数字输入时，弹窗自动移到屏幕上方，不再被输入键盘遮住。上一版（1.71）：手动调整的小节、轨道或横线组速度锁定与整谱的比例；新增「小数点后三位」精调；新增 8/8、12/8 拍号。',""",
     """    'help.aboutUpdate': '本版：Android 版可以从其他应用直接打开鼓谱文件：在「用其他应用打开」或「分享」中选择 RhythmDesk，鼓谱即加入本地谱库并打开。上一版（1.72）：在手机或平板上点速度弹窗的 BPM 数字输入时，弹窗自动移到屏幕上方，不被输入键盘遮住。',""")
edit('i18n', """    'help.aboutUpdate': 'This release moves a tempo dialog to the top of the screen when you touch its BPM number on a phone or tablet, so the on-screen keyboard no longer covers it. 1.71 locked the ratio of a tempo you adjust to the score tempo, added the Thousandths row, and added the 8/8 and 12/8 meters.',""",
     """    'help.aboutUpdate': 'In this release the Android app opens score files from other apps: choose RhythmDesk under Open with or Share, and the score joins your local library and opens. 1.72 moved a tempo dialog to the top of the screen when you touch its BPM number on a phone or tablet, so the on-screen keyboard no longer covers it.',""")

# ---------------------------------------------------------------- Version 1.72 -> 1.73 (2026-12-09)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
ANDROID_APP_VERSION_COUNT = 2
DATES = {'index': 2, 'guide': 3, 'guide_en': 1}  # "2026-12-04" -> "2026-12-09" (time datetime and text)
ANDROID_DATE_COUNT = 6
OLD_DATE, NEW_DATE = '2026-12-04', '2026-12-09'
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.73 更新：Android 版可以从其他应用直接打开鼓谱：在微信、QQ、文件管理等应用里对 .rhythm.json 文件点'
               '「用其他应用打开」或「分享」，选择 RhythmDesk，鼓谱即作为新鼓谱加入本地谱库并打开（一次分享多个文件时全部加入）。'
               'Windows 11 与 iPhone 版功能不变，导入代码与 Android 版共用。')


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
        results[android] = redate(page, ANDROID_DATE_COUNT, 'Android index.html')
    if android_source:
        app = (android_source / 'app.js').read_text(encoding='utf-8')
        app = apply(app, [e for e in EDITS if e[0] == 'app'], 'android/source/app.js')
        results[android_source / 'app.js'] = bump(app, ANDROID_APP_VERSION_COUNT, 'android/source/app.js')
        bridge = (android_source / 'bridge.js').read_text(encoding='utf-8')
        results[android_source / 'bridge.js'] = apply(bridge, [e for e in EDITS if e[0] == 'bridge'], 'android/source/bridge.js')
        entries = android_source / 'guide-entries.json'
        results[entries] = guide_entries(entries.read_text(encoding='utf-8'), 'android/source/guide-entries.json')
    for path, text in results.items():
        path.write_bytes(text.encode('utf-8'))
    print(f'Applied {len(EDITS)} edits' + (' to the Win11 sources, the Android page and android/source.' if android_source
                                          else ' and the Android page.' if android else ' to the Win11 sources.'))


if __name__ == '__main__':
    main()
