"""RhythmDesk 1.71 -> 1.72: the tempo dialog moves above the on-screen keyboard when its BPM box is touched.

Usage: python3 patch172.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Every edit touches only the
shared sources (tempo-editor.js, i18n.js and the guides); app.js and index.html only get their version
strings. Each edit must match the stated number of times (default once) in the Win11 source file it
belongs to, and in the Android page when one is given (it carries the same scripts, style and guide in one
file), so both platforms stay in step. Nothing is written unless every edit applies.
"""
import re
import sys
from pathlib import Path

OLD, NEW = '1.71', '1.72'
FILES = {
    'app': 'app.js', 'tempo': 'tempo-editor.js', 'i18n': 'i18n.js',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'keyboard': '需求：点击小节速度弹窗的速度值输入时，弹出的输入键盘不再盖住速度弹窗，弹窗自动上移到键盘上方',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. The tempo dialog keeps above the keyboard
section('keyboard')
edit('tempo', """  if (box !== placed) Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', left: box.left + 'px', top: box.top + 'px'});
}

function setScoreTempo(bpm) {""",
     """  if (box !== placed) Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', left: box.left + 'px', top: box.top + 'px'});
  keepAboveKeyboard(panel, input, controls);
}

// 1.72: touching the BPM box brings up the on-screen keyboard over the lower part of the screen, and the
// Android app's window is not made smaller for it. So the dialog moves to the top of the screen and keeps
// itself above the keyboard: inside the visible area when the browser reports a smaller one (iPhone,
// Chrome), otherwise above a keyboard of usual size. It stays up until it closes; moving back when the
// keyboard hides could put another button under a finger that is tapping Done. Mouse clicks change nothing.
const KEYBOARD_GAP = 8;                                  // px kept free above the dialog and above the keyboard
const KEYBOARD_SHARE = {portrait: 0.45, landscape: 0.6}; // page height taken by a keyboard nobody reports
const KEYBOARD_REPORTED = 0.85;                          // a visible height below this share of the page is a keyboard
const KEYBOARD_MIN_ROOM = 96;                            // the dialog never gets shorter than this (px)

function keepAboveKeyboard(panel, input, keep = input) {
  const view = window.visualViewport;
  let fullWidth = innerWidth, fullHeight = innerHeight, lifted = false, room = null, touch = false;
  const fit = () => {
    // Turning the screen gives a new full page height.
    if (innerWidth !== fullWidth) { fullWidth = innerWidth; fullHeight = innerHeight; }
    if (!lifted || !panel.open) return;
    const top = view?.offsetTop ?? 0;
    const seen = Math.min(innerHeight - top, view?.height ?? innerHeight);
    const share = innerHeight > innerWidth ? KEYBOARD_SHARE.portrait : KEYBOARD_SHARE.landscape;
    const bottom = seen < fullHeight * KEYBOARD_REPORTED ? top + seen : Math.min(top + seen, fullHeight * (1 - share));
    const next = Math.max(KEYBOARD_MIN_ROOM, Math.floor(bottom - top - 2 * KEYBOARD_GAP));
    const left = (view?.offsetLeft ?? 0) + ((view?.width ?? innerWidth) - panel.offsetWidth) / 2;
    Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', maxHeight: next + 'px',
      left: Math.max(KEYBOARD_GAP, Math.round(left)) + 'px', top: Math.round(top + KEYBOARD_GAP) + 'px'});
    if (next === room) return;
    room = next;
    // A shortened dialog scrolls so the BPM box and its −/+ buttons stay in sight.
    const frame = panel.getBoundingClientRect(), row = keep.getBoundingClientRect();
    const shown = frame.top + panel.clientHeight;
    if (row.bottom > shown) panel.scrollTop += row.bottom - shown;
    else if (row.top < frame.top) panel.scrollTop -= frame.top - row.top;
  };
  const lift = () => { lifted = true; fit(); };
  input.addEventListener('pointerdown', event => { touch = event.pointerType !== 'mouse'; });
  // After the tap's own mouseup and click, so they still land on the box.
  input.addEventListener('focus', () => { if (touch || matchMedia('(pointer: coarse)').matches) setTimeout(lift); });
  // Touching the box again after the keyboard was put away brings the keyboard back without a new focus.
  input.addEventListener('click', () => { if (touch) lift(); });
  view?.addEventListener('resize', fit);
  view?.addEventListener('scroll', fit);
  addEventListener('resize', fit);
  panel.addEventListener('close', () => {
    view?.removeEventListener('resize', fit);
    view?.removeEventListener('scroll', fit);
    removeEventListener('resize', fit);
  }, {once: true});
}

function setScoreTempo(bpm) {""")

# ================================================================ Guide and about text
section('common')
edit('guide', """点「完成」或按回车保存，点「取消」放弃修改。</dd>""",
     """点「完成」或按回车保存，点「取消」放弃修改。在手机或平板上点 BPM 数字输入时，速度弹窗会自动移到屏幕上方，不被弹出的输入键盘遮住；屏幕太矮放不下时弹窗变短，可上下滑动，BPM 数字一行始终可见。</dd>""")
edit('guide_en', """Choose Done or press Enter to save, or Cancel to discard.</dd>""",
     """Choose Done or press Enter to save, or Cancel to discard. On a phone or tablet, touching the BPM number moves the tempo dialog to the top of the screen, clear of the on-screen keyboard. If the screen is too short, the dialog gets shorter and scrolls, keeping the BPM row in sight.</dd>""")
edit('i18n', """    'help.aboutUpdate': '本版：手动调整小节、轨道或横线组速度时锁定它与整谱速度的比例，之后调整整谱或其他小节都按此比例同步，反复调整不累积误差；律动面板与各速度弹窗新增「小数点后三位」精调（±0.001 按钮与滑轨）；新增 8/8、12/8 拍号，拍号按钮整体缩小排成一行。',""",
     """    'help.aboutUpdate': '本版：在手机或平板上点速度弹窗的 BPM 数字输入时，弹窗自动移到屏幕上方，不再被输入键盘遮住。上一版（1.71）：手动调整的小节、轨道或横线组速度锁定与整谱的比例；新增「小数点后三位」精调；新增 8/8、12/8 拍号。',""")
edit('i18n', """    'help.aboutUpdate': 'This release locks the ratio of a measure, track or group tempo to the score tempo when you adjust it, so later score or measure changes follow that ratio without rounding drift; adds a Thousandths row (±0.001 buttons and a slider) to the Swing panel and every tempo dialog; and adds the 8/8 and 12/8 meters, with all meter buttons shrunk to fit one row.',""",
     """    'help.aboutUpdate': 'This release moves a tempo dialog to the top of the screen when you touch its BPM number on a phone or tablet, so the on-screen keyboard no longer covers it. 1.71 locked the ratio of a tempo you adjust to the score tempo, added the Thousandths row, and added the 8/8 and 12/8 meters.',""")

# ---------------------------------------------------------------- Version 1.71 -> 1.72 (2026-12-04)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.72 更新：在手机或平板上点速度弹窗（整谱、轨道、小节、横线组）的 BPM 数字输入时，弹窗自动移到屏幕上方，'
               '不再被弹出的输入键盘遮住；屏幕太矮放不下时弹窗变短、可上下滑动，BPM 数字一行始终可见。弹窗关闭前保持在上方，'
               '收起键盘时不会移动，避免误点。电脑上用鼠标操作时不变。')


def apply(text, edits, label):
    for kind, old, new, _, count in edits:
        found = text.count(old)
        if found != count:
            raise SystemExit(f'{label}: [{kind}] expected {count} match(es), found {found}: {old[:90]!r}')
        text = text.replace(old, new)
    return text


def bump(text, expected, label):
    # Version strings only ("1.71 ·", '1.71', -1.71.json); code comments keep the version that introduced them.
    text, found = re.subn(re.escape(OLD) + r"(?= ·|'|\.json)", NEW, text)
    if found != expected:
        raise SystemExit(f'{label}: expected {expected} version strings, found {found}')
    return text


def readme(text, label):
    head = f'{OLD} · 鼓谱工作台'
    if text.count(head) != 1 or text.count(f'\n{OLD} 更新：') != 1:
        raise SystemExit(f'{label}: unexpected readme head')
    text = text.replace(head, f'{NEW} · 鼓谱工作台')
    return text.replace(f'\n{OLD} 更新：', '\n' + README_LINE + f'\n{OLD} 更新：')


def main():
    package = Path(sys.argv[1])
    ui = package / 'source' / 'ui'
    android = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    results = {}
    for kind, name in FILES.items():
        text = (ui / name).read_text(encoding='utf-8')
        text = apply(text, [e for e in EDITS if e[0] == kind], f'Win11 {name}')
        if kind in VERSION_FILES:
            text = bump(text, VERSION_FILES[kind], f'Win11 {name}')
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
        page = apply(page, EDITS, 'Android index.html')
        results[android] = bump(page, ANDROID_VERSION_COUNT, 'Android index.html')
    for path, text in results.items():
        path.write_bytes(text.encode('utf-8'))
    print(f'Applied {len(EDITS)} edits to {len(FILES)} Win11 source files' + (' and the Android page.' if android else '.'))


if __name__ == '__main__':
    main()
