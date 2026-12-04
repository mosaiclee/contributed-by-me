"""RhythmDesk 1.70 -> 1.71: locked tempo ratios, 0.001 BPM fine controls, 8/8 and 12/8, one-row meter picker.

Usage: python3 patch171.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Every edit touches only the
shared sources (model.js, tempo-editor.js, i18n.js, style.css, index.html and the guides); app.js only
gets its version strings. Each edit must match the stated number of times (default once) in the Win11
source file it belongs to, and in the Android page when one is given (it carries the same scripts,
style and guide in one file), so both platforms stay in step. Nothing is written unless every edit applies.
"""
import re
import sys
from pathlib import Path

FILES = {
    'app': 'app.js', 'model': 'model.js', 'tempo': 'tempo-editor.js', 'i18n': 'i18n.js', 'style': 'style.css',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'lock': '需求 1：小节（及轨道、横线组）速度在手动调节时锁定与整谱速度的比例，此后调整整谱或其他小节都按该比例同步，直到再次手动调节它（防止反复调节累积误差）',
    'fine': '需求 2：增加专门调节小数点后三位的 ±0.001 按钮（按住连续调整）和滑轨',
    'meters': '需求 3：新增 8/8、12/8 两个拍号',
    'fit': '需求 4：拍号按钮增加后整体缩小，保证全部排在一行',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Locked ratios: a confirmed readout is not an edit
section('lock')
edit('tempo', """    if (!input.reportValidity() || !validTempoPrecision(bpm) || !inRange(bpm, min, max)) return;
    if (!track) {
      setScoreTempo(bpm);
    } else {
      // Keep the exact stored ratio when a rounded readout was simply confirmed.
      const editedRatio = !mixed && bpm === initial ? ratio :
        clamp(bpm / doc.bpm, MIN_TEMPO_RATIO, MAX_TEMPO_RATIO);""",
     """    if (!input.reportValidity() || !validTempoPrecision(bpm) || !inRange(bpm, min, max)) return;
    // 1.71: confirming the value shown is not an adjustment. A measure, group or track that follows another
    // tempo keeps following it, and a locked ratio is never re-derived from its rounded readout.
    if (!mixed && bpm === initial) { panel.close(); return; }
    if (!track) {
      setScoreTempo(bpm);
    } else {
      // A manual edit locks a fresh ratio to the score tempo of this moment. Later score or other local edits
      // never change it, so the local BPM always follows that first ratio and rounding never accumulates.
      const editedRatio = clamp(bpm / doc.bpm, MIN_TEMPO_RATIO, MAX_TEMPO_RATIO);""")

# ================================================================ 2. Fine controls for the three decimals
section('fine')
edit('tempo', """  if (mixed) input.placeholder = t('tempo.mixed');
  else input.value = initial;
  const bump = delta => {
    const value = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial;
    input.value = roundedTempo(clamp(value + delta, min, max));
  };""", """  if (mixed) input.placeholder = t('tempo.mixed');
  else input.value = initial;
  // 1.71: ±0.001 buttons and a slider for the three decimals; they edit the box, Done saves.
  const fine = fineTempoControls({
    read: () => Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial,
    write: value => { input.value = value; }, min, max
  });
  input.addEventListener('input', fine.sync);
  const bump = delta => {
    const value = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial;
    input.value = roundedTempo(clamp(value + delta, min, max));
    fine.sync();
  };""")
edit('tempo', """  form.append(title, controls, actions);""", """  form.append(title, controls, fine.node, actions);""")
edit('tempo', """bindRange(el.swingBpm, value => {
  doc.bpm = value;
  syncTempo();
}, () => syncVersion(doc));
""", """// 1.71: fine tempo controls. Two ±0.001 BPM buttons (hold to repeat) around a slider for the three decimals
// (0–999 thousandths); the whole BPM stays. Used in the Swing panel and in every tempo dialog.
const FINE_TEMPO_DELAY_MS = 400;
const FINE_TEMPO_REPEAT_MS = 60;
const tempoThousandths = value => Math.round((value - Math.floor(value)) * 1000) % 1000;

function fineStepButton(text, labelKey, step, start, end) {
  const node = document.createElement('button');
  node.type = 'button';
  node.className = 'tempo-fine-step';
  node.textContent = text;
  node.title = t(labelKey);
  node.dataset.i18nTitle = labelKey;
  node.setAttribute('aria-label', t(labelKey));
  node.dataset.i18nAria = labelKey;
  let delay, repeat;
  const stop = () => {
    if (delay === undefined) return;
    clearTimeout(delay);
    clearInterval(repeat);
    delay = repeat = undefined;
    end();
  };
  node.addEventListener('pointerdown', event => {
    if (event.button !== 0 || delay !== undefined) return;
    start();
    step();
    delay = setTimeout(() => { repeat = setInterval(step, FINE_TEMPO_REPEAT_MS); }, FINE_TEMPO_DELAY_MS);
  });
  for (const type of ['pointerup', 'pointercancel', 'pointerleave']) node.addEventListener(type, stop);
  // Enter, Space and assistive technology click without a pointer: one step each.
  node.addEventListener('click', event => {
    if (event.detail !== 0) return;
    start();
    step();
    end();
  });
  node.addEventListener('contextmenu', event => event.preventDefault());
  return node;
}

function fineTempoControls({read, write, min, max, start = () => {}, end = () => {}}) {
  const node = document.createElement('div');
  node.className = 'tempo-fine';
  const label = document.createElement('div');
  label.className = 'tempo-fine-label';
  const name = document.createElement('span');
  name.dataset.i18n = 'tempo.fine';
  name.textContent = t('tempo.fine');
  const shown = document.createElement('output');
  label.append(name, ' ', shown);
  const range = document.createElement('input');
  range.type = 'range';
  range.className = 'tempo-fine-range';
  range.min = '0';
  range.max = '999';
  range.step = '1';
  range.dataset.i18nAria = 'tempo.fineRange';
  range.setAttribute('aria-label', t('tempo.fineRange'));
  const sync = () => {
    const part = tempoThousandths(read());
    if (range.valueAsNumber !== part) range.value = part;
    shown.textContent = '.' + String(part).padStart(3, '0');
  };
  const set = value => {
    const next = roundedTempo(clamp(value, min, max));
    if (next !== read()) write(next);
    sync();
  };
  const step = delta => () => set(read() + delta);
  range.addEventListener('input', () => {
    start();
    set(Math.floor(read()) + range.valueAsNumber / 1000);
  });
  range.addEventListener('change', end);
  const row = document.createElement('div');
  row.className = 'tempo-fine-row';
  row.append(fineStepButton('−0.001', 'tempo.fineMinus', step(-.001), start, end), range,
    fineStepButton('+0.001', 'tempo.finePlus', step(.001), start, end));
  node.append(label, row);
  sync();
  return {node, sync};
}

// 1.71: the Swing panel slider moves whole BPM and keeps the decimals (within one drag, also past 360 and back).
let swingDrag;
bindRange(el.swingBpm, value => {
  if (swingDrag?.bpm !== doc.bpm) swingDrag = {fraction: roundedTempo(doc.bpm - Math.floor(doc.bpm))};
  doc.bpm = swingDrag.bpm = roundedTempo(clamp(value + swingDrag.fraction, BPM_MIN, BPM_MAX));
  syncTempo();
}, () => {
  swingDrag = undefined;
  syncVersion(doc);
});

// The fine row below it: a hold or a slider drag is one undo step.
let fineTempoBefore;
const scoreFineTempo = fineTempoControls({
  read: () => doc.bpm,
  write: value => { doc.bpm = value; syncTempo(); },
  min: BPM_MIN, max: BPM_MAX,
  start: () => { fineTempoBefore ??= structuredClone(doc); },
  end: () => {
    const previous = fineTempoBefore;
    fineTempoBefore = undefined;
    if (!previous || previous.bpm === doc.bpm) return;
    record(previous);
    syncVersion(doc);
    persist();
  }
});
el.swingBpm.after(scoreFineTempo.node);
// syncTempo() (in app.js, which each platform has its own copy of) rewrites the BPM readout whenever the
// score tempo changes: dragging, −/+, the dialog, undo, opening a score. Follow it here: the slider shows
// the whole BPM (a range input would round 120.6 up to 121) and the fine row shows the decimals.
const showScoreTempoParts = () => {
  const whole = Math.floor(doc.bpm);
  if (el.swingBpm.valueAsNumber !== whole) el.swingBpm.value = whole;
  scoreFineTempo.sync();
};
new MutationObserver(showScoreTempoParts).observe(el.swingBpmLabel, {childList: true, characterData: true, subtree: true});
showScoreTempoParts();
""")
edit('index', """<input type="range" min="20" max="360" step="0.001" id="swingBpm" aria-label="速度 BPM" data-i18n-aria="tempo.range">""",
     """<input type="range" min="20" max="360" step="1" id="swingBpm" aria-label="速度 BPM（整数部分）" data-i18n-aria="tempo.range">""")
edit('i18n', """    'tempo.range': '速度 BPM',""", """    'tempo.range': '速度 BPM（整数部分）',
    'tempo.fine': '小数点后三位',
    'tempo.fineRange': '速度小数点后三位（0–999，单位 0.001 BPM）',
    'tempo.fineMinus': '减少 0.001 BPM（按住连续调整）',
    'tempo.finePlus': '增加 0.001 BPM（按住连续调整）',""")
edit('i18n', """    'tempo.range': 'Tempo BPM',""", """    'tempo.range': 'Tempo BPM (whole number)',
    'tempo.fine': 'Thousandths',
    'tempo.fineRange': 'Tempo decimals (0–999 thousandths of a BPM)',
    'tempo.fineMinus': '−0.001 BPM (hold to repeat)',
    'tempo.finePlus': '+0.001 BPM (hold to repeat)',""")
edit('style', """.tempo-editor .tempo-controls input { width: 8ch; font-variant-numeric: tabular-nums; }""",
     """.tempo-editor .tempo-controls input { width: 8ch; font-variant-numeric: tabular-nums; }

/* 1.71: fine tempo row: −0.001 / +0.001 buttons (hold to repeat) around a slider for the three decimals. */
.tempo-fine { display: grid; gap: 6px; margin-top: 4px; }
.swing-tempo .tempo-fine { margin-top: 14px; }
.tempo-fine-label { color: #53575f; font-size: 13px; text-align: center; }
.tempo-fine-label output { display: inline; margin: 0; font-size: 13px; font-weight: 650; color: #162433; font-variant-numeric: tabular-nums; }
.tempo-fine-row { display: grid; grid-template-columns: auto minmax(0, 1fr) auto; align-items: center; gap: 8px; }
.tempo-fine-step { min-width: 58px; min-height: 36px; padding: 4px 6px; border: 1px solid #cddaea; border-radius: 8px; background: #f2f6fc; color: var(--blue); font-size: 13px; font-weight: 650; font-variant-numeric: tabular-nums; touch-action: none; user-select: none; -webkit-user-select: none; -webkit-touch-callout: none; }
.tempo-fine-step:active { background: #e4efff; }""")

# ================================================================ 3. 8/8 and 12/8
section('meters')
edit('model', """const DECIMAL_TEMPO_VERSION = 11;""", """const DECIMAL_TEMPO_VERSION = 11;
// 1.71: scores that use 8/8 or 12/8 anywhere are saved as version 12, so older versions report an unknown
// version instead of an unknown meter.
const LATE_METER_VERSION = 12;
const LATE_METERS = ['8/8', '12/8'];""")
edit('model', """  '7/8': { groups: 2, subdivision: 3, plain: 7 },
  '9/8': { groups: 3, subdivision: 3 },
  '11/8': { groups: 2, subdivision: 3, plain: 11 },""", """  '7/8': { groups: 2, subdivision: 3, plain: 7 },
  '8/8': { groups: 2, subdivision: 3, plain: 8 }, // 1.71: groups of 8 equal cells, like 7/8
  '9/8': { groups: 3, subdivision: 3 },
  '11/8': { groups: 2, subdivision: 3, plain: 11 },
  '12/8': { groups: 4, subdivision: 3 }, // 1.71: four groups of 3, like 6/8 and 9/8""")
edit('model', """DECIMAL_TEMPO_VERSION].includes(input.version)) throw new Error(t('err.version'));""",
     """DECIMAL_TEMPO_VERSION, LATE_METER_VERSION].includes(input.version)) throw new Error(t('err.version'));""")
edit('model', """function syncVersion(doc) {
  if (!Number.isInteger(doc.bpm)) { doc.version = DECIMAL_TEMPO_VERSION; return; }""", """// Whether a score uses 8/8 or 12/8 (score meter, measure meters, group meters or timed groups).
function usesLateMeter(doc) {
  const meters = [doc.meter];
  for (const track of doc.tracks) for (const measure of track.measures ?? []) {
    meters.push(measure.meter, ...(measure.groupMeters ?? []));
    for (const layout of measure.beats) if (layout?.steps) meters.push(...layout.steps.map(step => step.meter));
  }
  return meters.some(meter => LATE_METERS.includes(meter));
}

function syncVersion(doc) {
  if (usesLateMeter(doc)) { doc.version = LATE_METER_VERSION; return; }
  if (!Number.isInteger(doc.bpm)) { doc.version = DECIMAL_TEMPO_VERSION; return; }""")


def meter_button(meter, wide):
    numerator, denominator = meter.split('/')
    klass = 'meter-numerator meter-numerator-wide' if wide else 'meter-numerator'
    return (f'        <button type="button" data-meter="{meter}" aria-label="{meter} 拍，重置整谱" aria-pressed="false" '
            f'title="重置为 {meter} 拍"><span class="meter-label" aria-hidden="true"><span class="{klass}">{numerator}</span>'
            f'<span class="meter-slash">/</span><span class="meter-denominator">{denominator}</span></span></button>')


edit('index', meter_button('7/8', False) + '\n', meter_button('7/8', False) + '\n' + meter_button('8/8', False) + '\n')
edit('index', meter_button('11/8', True) + '\n', meter_button('11/8', True) + '\n' + meter_button('12/8', True) + '\n')
edit('index', """<span data-i18n="swing.compound">6/8 和 9/8 也使用 Swing 时值</span>""",
     """<span data-i18n="swing.compound">6/8、9/8 和 12/8 也使用 Swing 时值</span>""")
edit('i18n', """    'swing.compound': '6/8 和 9/8 也使用 Swing 时值',""", """    'swing.compound': '6/8、9/8 和 12/8 也使用 Swing 时值',""")
edit('i18n', """    'swing.compound': 'Use swing timing in 6/8 and 9/8',""", """    'swing.compound': 'Use swing timing in 6/8, 9/8 and 12/8',""")

# ================================================================ 4. Twelve meter buttons on one row
section('fit')
edit('style', """.meter-picker button[aria-pressed="true"] { background: #e4effe; border-color: #8db6ed; color: #174b91; }""",
     """.meter-picker button[aria-pressed="true"] { background: #e4effe; border-color: #8db6ed; color: #174b91; }
/* 1.71: twelve meters stay on one row. Each button is a size container, so the numbers and the slash shrink
   with the button once it is narrower than the label needs (phones in portrait); wider buttons look as before. */
.meter-picker button { container-type: inline-size; }
.meter-picker .meter-label { font-size: min(12px, 46cqi); }
.meter-picker .meter-numerator-wide { font-size: .83em; }
.meter-picker .meter-slash { width: min(23px, 88cqi); }
@media (max-width: 480px) {
  .meter-picker .meter-label { font-size: min(11px, 46cqi); }
  .meter-picker .meter-slash { width: min(18px, 75cqi); }
}""")
edit('style', """  #editorNav .meter-label { font-size: 11px; }
  #editorNav .meter-slash { width: 18px; }""", """  #editorNav .meter-label { font-size: min(11px, 46cqi); }
  #editorNav .meter-slash { width: min(18px, 75cqi); }""")

# ================================================================ Guide and about text
section('common')
edit('guide', """支持 4/4、5/8、6/8、7/8、9/8、11/8、13/8、17/8、19/8、23/8。""",
     """支持 4/4、5/8、6/8、7/8、8/8、9/8、11/8、12/8、13/8、17/8、19/8、23/8；8/8 每组 8 格，12/8 每小节 4 组、每组 3 格。拍号按钮始终排成一行，屏幕较窄时整体缩小。""")
edit('guide_en', """reset the score to 4/4, 5/8, 6/8, 7/8, 9/8, 11/8, 13/8, 17/8, 19/8 or 23/8.""",
     """reset the score to 4/4, 5/8, 6/8, 7/8, 8/8, 9/8, 11/8, 12/8, 13/8, 17/8, 19/8 or 23/8. An 8/8 group has 8 cells; a 12/8 measure has four groups of 3. The meter buttons always stay on one row and shrink on narrow screens.""")
edit('guide', """<dd>在底部「律动」面板调节整谱速度（20–360 BPM）。点 BPM 数字可输入最多三位小数，−／＋ 每次调整 1 BPM。轨道和小节菜单可设置相应速度，双击或长按 0.3 秒横线组拍号旁的速度可单独调整该组。局部速度始终与整谱保持原比例。例如整谱 120、小节 180，整谱升到 360 时该小节为 540 BPM。""",
     """<dd>在底部「律动」面板调节整谱速度（20–360 BPM）。滑轨按整数 BPM 调整并保留小数部分；下方「小数点后三位」一行专门调整小数：−0.001／+0.001 按钮每次调整 0.001 BPM，按住连续调整，中间滑轨直接选择 .000–.999。点 BPM 数字可输入最多三位小数，−／＋ 每次调整 1 BPM。轨道和小节菜单可设置相应速度，双击或长按 0.3 秒横线组拍号旁的速度可单独调整该组，这些速度弹窗同样带「小数点后三位」精调。手动调整某个小节（或轨道、横线组）的速度时，即按当时的整谱速度锁定它与整谱的比例；之后调整整谱或其他小节，它都按这一比例同步变化，直到再次手动调整它才重新锁定。比例按原值保存、不经四舍五入，反复调整不会累积误差；打开弹窗后不改数值直接点「完成」不会重新锁定。例如整谱 120、小节 180，整谱升到 360 时该小节为 540 BPM，调回 120 时仍为 180 BPM。""")
edit('guide_en', """<dd>Set the score tempo (20–360 BPM) in the Swing panel. Tap the BPM number to enter up to three decimal places. The −/+ buttons change it by 1 BPM. Track and measure menus set local tempos. Double-tap or hold the BPM beside a group meter for 0.3 seconds to set that group. Local tempos keep their ratio to the score. A measure at 180 BPM with a score tempo of 120 reaches 540 BPM when the score reaches 360.""",
     """<dd>Set the score tempo (20–360 BPM) in the Swing panel. Its slider moves whole BPM and keeps the decimals. The Thousandths row below sets the decimals alone: −0.001 and +0.001 change the tempo by 0.001 BPM (hold to repeat), and its slider picks .000–.999. Tap the BPM number to enter up to three decimal places. The −/+ buttons change it by 1 BPM. Track and measure menus set local tempos. Double-tap or hold the BPM beside a group meter for 0.3 seconds to set that group. These tempo dialogs have the same Thousandths row. Adjusting a measure (or a track or group) by hand locks its ratio to the score tempo of that moment. Later changes to the score or to other measures move it by that ratio until you adjust it by hand again. The ratio is stored exactly, so repeated changes never add rounding error. Choosing Done without changing the value does not lock a new ratio. A measure at 180 BPM with a score tempo of 120 reaches 540 BPM when the score reaches 360, and is 180 BPM again at 120.""")
edit('i18n', """    'help.aboutUpdate': '本版：音符键盘的「休止」键加长；「点按输入」键缩短一半，文字改为手指点按图标（先点它再点音符键即可点按输入，再点该音符或此键取消）。',""",
     """    'help.aboutUpdate': '本版：手动调整小节、轨道或横线组速度时锁定它与整谱速度的比例，之后调整整谱或其他小节都按此比例同步，反复调整不累积误差；律动面板与各速度弹窗新增「小数点后三位」精调（±0.001 按钮与滑轨）；新增 8/8、12/8 拍号，拍号按钮整体缩小排成一行。',""")
edit('i18n', """    'help.aboutUpdate': 'This release widens the Rest key again and makes the Tap entry key half as wide, showing a tapping-finger icon instead of words (press it, then a note key, to enter that note by tapping stems; press either again to stop).',""",
     """    'help.aboutUpdate': 'This release locks the ratio of a measure, track or group tempo to the score tempo when you adjust it, so later score or measure changes follow that ratio without rounding drift; adds a Thousandths row (±0.001 buttons and a slider) to the Swing panel and every tempo dialog; and adds the 8/8 and 12/8 meters, with all meter buttons shrunk to fit one row.',""")

# ---------------------------------------------------------------- Version 1.70 -> 1.71 (2026-12-04)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
# Package files outside source/ui: (path, occurrences of "1.70").
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.71 更新：手动调整小节（或轨道、横线组）速度时，按当时的整谱速度锁定它与整谱的比例；之后调整整谱或其他小节，'
               '它都按这一比例同步变化，直到再次手动调整它才重新锁定，比例按原值保存，反复调整不会累积误差。律动面板和各速度弹窗新增'
               '「小数点后三位」一行：−0.001／+0.001 按钮（按住连续调整）和 .000–.999 滑轨；律动面板主滑轨改为按整数 BPM 调整并保留小数。'
               '新增 8/8、12/8 拍号，拍号按钮整体缩小，始终排成一行。')


def apply(text, edits, label):
    for kind, old, new, _, count in edits:
        found = text.count(old)
        if found != count:
            raise SystemExit(f'{label}: [{kind}] expected {count} match(es), found {found}: {old[:90]!r}')
        text = text.replace(old, new)
    return text


def bump(text, expected, label):
    # Version strings only ("1.70 ·", '1.70', -1.70.json); code comments keep the version that introduced them.
    text, found = re.subn(r"1\.70(?= ·|'|\.json)", '1.71', text)
    if found != expected:
        raise SystemExit(f'{label}: expected {expected} version strings, found {found}')
    return text


def readme(text, label):
    head = '1.70 · 鼓谱工作台'
    if text.count(head) != 1 or text.count('\n1.70 更新：') != 1:
        raise SystemExit(f'{label}: unexpected readme head')
    text = text.replace(head, '1.71 · 鼓谱工作台')
    return text.replace('\n1.70 更新：', '\n' + README_LINE + '\n1.70 更新：')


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
        if text.count('1.70') != count:
            raise SystemExit(f'{name}: expected {count} × 1.70, found {text.count("1.70")}')
        results[path] = text.replace('1.70', '1.71')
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
