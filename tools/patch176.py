"""RhythmDesk 1.75 -> 1.76: export and import the sound library (every numbered preset recording in one file).

Usage: python3 patch175.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML [ANDROID_SOURCE_DIR]]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Shared edits must match
in the Win11 source file and in the Android page (and in android/source/app.js where they apply); each edit
must match the stated number of times (default once) everywhere it applies. Nothing is written unless every
edit applies.

The iOS page (ios/index.html) is not patched: it is rebuilt from the patched shared sources by
tools/build_ios_page.py. Its help entries (ios/source/guide-entries.json) get the same sentence as the Android
ones (guide_android below), written there directly.
"""
import json
import re
import sys
from pathlib import Path

OLD, NEW = '1.75', '1.76'
FILES = {
    'app': 'app.js', 'i18n': 'i18n.js', 'model': 'model.js', 'presets': 'presets.js', 'style': 'style.css',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}
# Android-only files in android/source (not in the Win11 package).
ANDROID_FILES = {'guide_android': 'guide-entries.json'}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'library': '需求 1：音色库的导出（下载、保存）与导入（上传、填充）',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Sound library: export and import
section('library')
# The file format and its check (model.js): readSamples() is the check embedded track samples already pass.
edit('model', """    samples[stroke] = {name: shortText(sample.name, 96, 'WAV 采样'), rate: sample.rate, pcm: sample.pcm};
  }
  return samples;
}
""", """    samples[stroke] = {name: shortText(sample.name, 96, 'WAV 采样'), rate: sample.rate, pcm: sample.pcm};
  }
  return samples;
}

// 1.76: the sound library file (Export / Import Sound Library) holds every numbered preset recording of a
// device, so the presets survive removing RhythmDesk and move to another device without recording again:
// {format: 'rhythm-desk-sounds', version: 1, exported, presets: [{instrument, slot, strokes: {stroke: sample}}]}.
const SOUND_FORMAT = 'rhythm-desk-sounds';
const SOUND_VERSION = 1;

function readSoundLibrary(input) {
  if (!isRecord(input) || input.format !== SOUND_FORMAT || !Number.isInteger(input.version) || input.version < 1) {
    throw new Error(t('sound.invalid'));
  }
  if (input.version > SOUND_VERSION) throw new Error(t('sound.newer'));
  if (!Array.isArray(input.presets) || input.presets.length > Object.keys(TYPES).length * PRESET_COUNT) {
    throw new Error(t('sound.invalid'));
  }
  const seen = new Set();
  const presets = input.presets.map(entry => {
    const key = isRecord(entry) ? entry.instrument + ':' + entry.slot : '';
    if (!key || typeof entry.instrument !== 'string' || !Object.hasOwn(TYPES, entry.instrument) ||
        !Number.isInteger(entry.slot) || !inRange(entry.slot, 1, PRESET_COUNT) || seen.has(key)) {
      throw new Error(t('sound.invalid'));
    }
    seen.add(key);
    let samples;
    try { samples = readSamples(entry.strokes, entry.instrument); }
    catch { throw new Error(t('sound.invalid')); }
    if (!Object.keys(samples).length) throw new Error(t('sound.invalid'));
    return {type: entry.instrument, slot: entry.slot, samples};
  });
  if (!presets.length) throw new Error(t('sound.emptyFile'));
  return presets;
}
""")
# Reading every recorded slot and writing whole slots in one transaction (presets.js).
edit('presets', """function customStrokeSample(track, stroke) {""", """// 1.76: every recorded preset slot, in instrument and slot order, for the sound library file.
function recordedPresetSlots() {
  const slots = [];
  for (const type of Object.keys(TYPES)) for (const slot of presetSlots) {
    const samples = {};
    for (const stroke of TYPES[type].strokes) {
      const sample = stroke.length === 1 && presetSample(type, slot, stroke);
      if (sample) samples[stroke] = {name: sample.name, rate: sample.rate, pcm: sample.pcm};
    }
    if (Object.keys(samples).length) slots.push({type, slot, samples});
  }
  return slots;
}

// 1.76: replace whole preset slots (sound library import) in one transaction: each stroke of a slot becomes
// the one in `samples`, or built-in where `samples` has none, so a slot never mixes two recordings.
async function writePresetSlots(entries) {
  const database = await presetDatabase();
  const strokes = entries.flatMap(({type, slot, samples}) =>
    TYPES[type].strokes.map(stroke => [presetKey(type, slot, stroke), samples[stroke]]));
  try {
    await new Promise((resolve, reject) => {
      const transaction = database.transaction('strokes', 'readwrite');
      const store = transaction.objectStore('strokes');
      for (const [key, sample] of strokes) {
        if (sample) store.put({key, sample}); else store.delete(key);
      }
      transaction.oncomplete = resolve;
      transaction.onabort = () => reject(transaction.error);
    });
    for (const [key, sample] of strokes) {
      if (sample) instrumentPresets.set(key, sample); else instrumentPresets.delete(key);
    }
  } finally {
    database.close();
  }
}

function customStrokeSample(track, stroke) {""")
# The two buttons in the sample panel, the file input and the dialog that asks before replacing slots.
edit('index', """      <input type="file" id="file" accept=".json,.djjson,application/json" hidden>""",
     """      <input type="file" id="file" accept=".json,.djjson,application/json" hidden>
      <input type="file" id="soundFile" accept=".json,application/json" hidden>""")
edit('index', """<button type="button" data-close="scoreConflictPanel" data-i18n="dialog.cancel">取消</button></div></dialog>
""", """<button type="button" data-close="scoreConflictPanel" data-i18n="dialog.cancel">取消</button></div></dialog>
  <dialog id="soundImportPanel" class="sheet" aria-labelledby="soundImportHeading"><h2 id="soundImportHeading" data-i18n="sound.importTitle">导入音色库</h2><p id="soundImportMessage"></p><div class="tempo-controls"><button type="button" id="soundImportReplace" data-i18n="save.overwrite">覆盖</button><button type="button" id="soundImportKeep" data-i18n="sound.keep">保留已有</button><button type="button" data-close="soundImportPanel" data-i18n="dialog.cancel">取消</button></div></dialog>
""")
edit('index', """尽量剪掉前置空白，保留自然尾音。鼓谱内自定义采样共用 640 KiB。</p>
    </div>""", """尽量剪掉前置空白，保留自然尾音。鼓谱内自定义采样共用 640 KiB。</p>
      <div class="sound-library">
        <p class="sample-standard" data-i18n-html="sound.hint"><strong>音色库</strong><br>把本机全部编号预设录音导出为一个文件。删除软件后、换设备或换浏览器时导入这个文件，即可恢复全部预设，不用重新录音。</p>
        <div class="sample-actions">
          <button type="button" id="soundExport" data-i18n="sound.export">导出音色库</button>
          <button type="button" id="soundImport" data-i18n="sound.import">导入音色库</button>
        </div>
      </div>
    </div>""")
edit('style', """.sample-standard { padding: 10px 12px; margin: 0; border-radius: 7px; background: var(--pale); font-size: 14px; line-height: 1.6; }""",
     """.sample-standard { padding: 10px 12px; margin: 0; border-radius: 7px; background: var(--pale); font-size: 14px; line-height: 1.6; }
.sound-library { display: grid; gap: 8px; margin-top: 12px; }""")
# Home ⋯ menu.
edit('app', """  [t('browse.import'), () => el.file.click()],
""", """  [t('browse.import'), () => el.file.click()],
  [t('sound.importMenu'), () => el.soundFile.click(), !presetStorageAvailable],
  [t('sound.exportMenu'), exportSoundLibrary, !presetStorageAvailable],
""")
# A library file opened like a score (Import Rhythm…, Android Open with / Share, iOS Open in) imports the library.
edit('app', """  try { data = JSON.parse(text); }
  catch { throw new Error(t('msg.fileNotJson')); }
  const project = readProject(data);""", """  try { data = JSON.parse(text); }
  catch { throw new Error(t('msg.fileNotJson')); }
  // 1.76: a sound library file restores the numbered presets instead of opening a score.
  if (isRecord(data) && data.format === SOUND_FORMAT) {
    importSoundLibrary(data).catch(error => soundLibraryMessage(error?.message || t('sound.importFailed')));
    return;
  }
  const project = readProject(data);""")
edit('app', """  el.sampleApply.disabled = sampleBusy || type !== sampleTrack.type ||
    (slot !== 'track' && !hasPreset(type, slot));
}""", """  el.sampleApply.disabled = sampleBusy || type !== sampleTrack.type ||
    (slot !== 'track' && !hasPreset(type, slot));
  paintSoundLibrary();
}""")
edit('app', """  applyTrackPreset(sampleTrack, slot === 'track' ? 0 : slot);
  el.samplePanel.close();
});
""", """  applyTrackPreset(sampleTrack, slot === 'track' ? 0 : slot);
  el.samplePanel.close();
});

// 1.76: the sound library. Export saves every numbered preset recording in one file, the same way as Download
// (Windows: a folder you pick; iPhone and iOS: the share sheet; Android: the system save sheet). Import (the
// sample panel, the Home ⋯ menu, or a library file opened like a score) writes the file's slots; a slot that
// already holds different recordings is replaced or kept as you choose, and identical slots are skipped.
let soundLibraryBusy = false;

function paintSoundLibrary() {
  el.soundExport.disabled = el.soundImport.disabled = soundLibraryBusy || sampleBusy || !presetStorageAvailable;
}

function soundLibraryMessage(text) {
  if (el.samplePanel.open) el.sampleMessage.textContent = text;
  else notify(text);
}

function samePresetSlot({type, slot, samples}) {
  return TYPES[type].strokes.every(stroke => {
    const here = presetSample(type, slot, stroke);
    const there = samples[stroke];
    if (!here || !there) return !here && !there;
    return here.pcm === there.pcm && here.rate === there.rate && here.name === there.name;
  });
}

async function exportSoundLibrary() {
  if (soundLibraryBusy) return;
  if (!presetStorageAvailable) { soundLibraryMessage(t('sample.storage')); return; }
  const presets = recordedPresetSlots();
  if (!presets.length) { soundLibraryMessage(t('sound.nothing')); return; }
  const now = new Date();
  const date = [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(part => String(part).padStart(2, '0')).join('-');
  const data = {format: SOUND_FORMAT, version: SOUND_VERSION, exported: now.toISOString(),
    presets: presets.map(({type, slot, samples}) => ({instrument: type, slot, strokes: samples}))};
  const blob = new Blob([JSON.stringify(data, null, 1) + '\\n'], {type: 'application/json'});
  soundLibraryBusy = true;
  paintSoundLibrary();
  try {
    const name = await saveScoreExport(blob, t('sound.fileName', {date}));
    if (name) soundLibraryMessage(t('sound.exported', {name, slots: presets.length}));
  } catch (error) {
    if (error?.name !== 'AbortError') soundLibraryMessage(t('sound.exportFailed'));
  } finally {
    soundLibraryBusy = false;
    paintSoundLibrary();
  }
}

function soundImportChoice(slots, conflicts) {
  el.soundImportMessage.textContent = t('sound.conflict', {slots, conflicts});
  return new Promise(resolve => {
    let choice = null;
    el.soundImportReplace.onclick = () => { choice = 'replace'; el.soundImportPanel.close(); };
    el.soundImportKeep.onclick = () => { choice = 'keep'; el.soundImportPanel.close(); };
    el.soundImportPanel.addEventListener('close', () => resolve(choice), {once: true});
    el.soundImportPanel.showModal();
  });
}

async function importSoundLibrary(data) {
  if (soundLibraryBusy) return;
  if (!presetStorageAvailable) throw new Error(t('sample.storage'));
  const presets = readSoundLibrary(data);
  soundLibraryBusy = true;
  paintSoundLibrary();
  try {
    const fresh = presets.filter(entry => !hasPreset(entry.type, entry.slot));
    const different = presets.filter(entry => hasPreset(entry.type, entry.slot) && !samePresetSlot(entry));
    let write = fresh;
    if (different.length) {
      const choice = await soundImportChoice(presets.length, different.length);
      if (!choice) return;
      if (choice === 'replace') write = fresh.concat(different);
    }
    const kept = different.length - (write.length - fresh.length);
    if (!write.length && !kept) { soundLibraryMessage(t('sound.upToDate', {slots: presets.length})); return; }
    if (write.length) {
      try { await writePresetSlots(write); }
      catch { throw new Error(t('sound.importFailed')); }
      refreshPresetLabels();
      if (sampleTrack && el.samplePanel.open) {
        fillSampleOptions(el.sampleInstrument.value, el.sampleSlot.value, el.sampleStroke.value);
        paintSamplePanel();
      }
    }
    soundLibraryMessage(kept ? t('sound.importedKept', {n: write.length, kept}) : t('sound.imported', {n: write.length}));
  } finally {
    soundLibraryBusy = false;
    paintSoundLibrary();
  }
}

el.soundExport.addEventListener('click', exportSoundLibrary);
el.soundImport.addEventListener('click', () => { if (!soundLibraryBusy) el.soundFile.click(); });
el.soundFile.addEventListener('change', async () => {
  const file = el.soundFile.files[0];
  el.soundFile.value = '';
  if (!file) return;
  try {
    let data;
    try { data = JSON.parse(await file.text()); }
    catch { throw new Error(t('sound.invalid')); }
    await importSoundLibrary(data);
  } catch (error) {
    soundLibraryMessage(error?.message || t('sound.importFailed'));
  }
});
""")
edit('i18n', """    'sample.restored': '已恢复内置音色。',
""", """    'sample.restored': '已恢复内置音色。',
    'sound.hint': '<strong>音色库</strong><br>把本机全部编号预设录音导出为一个文件。删除软件后、换设备或换浏览器时导入这个文件，即可恢复全部预设，不用重新录音。',
    'sound.export': '导出音色库',
    'sound.import': '导入音色库',
    'sound.exportMenu': '导出音色库…',
    'sound.importMenu': '导入音色库…',
    'sound.fileName': 'RhythmDesk-音色库-{date}.sounds.json',
    'sound.nothing': '还没有编号预设录音可以导出。',
    'sound.exported': '已导出音色库 {name}（{slots} 个预设）',
    'sound.exportFailed': '无法导出音色库，请重试。',
    'sound.invalid': '这不是有效的音色库文件。',
    'sound.newer': '这个音色库文件来自更新版本的 RhythmDesk，请先更新软件。',
    'sound.emptyFile': '音色库文件中没有录音。',
    'sound.importTitle': '导入音色库',
    'sound.conflict': '文件中有 {slots} 个预设，其中 {conflicts} 个槽位在本机已有不同的录音：「覆盖」用文件中的录音替换它们，「保留已有」只导入到本机的空槽位。',
    'sound.keep': '保留已有',
    'sound.imported': '已导入 {n} 个预设。',
    'sound.importedKept': '已导入 {n} 个预设，保留了本机已有的 {kept} 个。',
    'sound.upToDate': '文件中的 {slots} 个预设与本机相同，无需导入。',
    'sound.importFailed': '无法导入音色库，请重试。',
""")
edit('i18n', """    'sample.restored': 'Built-in sound restored.',
""", """    'sample.restored': 'Built-in sound restored.',
    'sound.hint': '<strong>Sound library</strong><br>Export every numbered preset recording on this device as one file. After removing RhythmDesk, or on another device or browser, import it to restore all presets without recording again.',
    'sound.export': 'Export Library',
    'sound.import': 'Import Library',
    'sound.exportMenu': 'Export Sound Library…',
    'sound.importMenu': 'Import Sound Library…',
    'sound.fileName': 'RhythmDesk-sound-library-{date}.sounds.json',
    'sound.nothing': 'There are no numbered preset recordings to export yet.',
    'sound.exported': 'Sound library exported: {name} (presets: {slots})',
    'sound.exportFailed': 'Could not export the sound library. Please try again.',
    'sound.invalid': 'This is not a valid sound library file.',
    'sound.newer': 'This sound library file comes from a newer RhythmDesk. Please update first.',
    'sound.emptyFile': 'The sound library file has no recordings.',
    'sound.importTitle': 'Import Sound Library',
    'sound.conflict': 'Presets in the file: {slots}. Slots that already hold different recordings on this device: {conflicts}. Overwrite replaces them with the file’s recordings; Keep existing imports only into empty slots.',
    'sound.keep': 'Keep existing',
    'sound.imported': 'Presets imported: {n}.',
    'sound.importedKept': 'Presets imported: {n}; existing presets kept: {kept}.',
    'sound.upToDate': 'All {slots} presets in the file are already on this device.',
    'sound.importFailed': 'Could not import the sound library. Please try again.',
""")

# ================================================================ Guide and about text
section('common')
edit('guide', """        <dt>右上角「⋯」与语言按钮</dt><dd>可导入 .rhythm.json、载入合奏示例、按最近编辑或名称排序，亦可打开本说明和「关于本软件」。使用首页独立的 EN／中文按钮切换界面语言。</dd>""",
     """        <dt>右上角「⋯」与语言按钮</dt><dd>可导入 .rhythm.json、导入或导出音色库（编号预设录音，见「混音与自定义采样」）、载入合奏示例、按最近编辑或名称排序，亦可打开本说明和「关于本软件」。使用首页独立的 EN／中文按钮切换界面语言。</dd>""")
edit('guide', """        <dt>采样限制</dt><dd>16-bit PCM WAV，44.1 或 48 kHz，单／双声道（导入后转单声道），每文件一击，0.05–1.50 秒，建议 0.15–0.80 秒。每种乐器 10 个编号槽，编号预设存在当前设备的浏览环境；「本轨专用」随谱携带，全谱内嵌采样共 640 KiB。</dd>""",
     """        <dt>采样限制</dt><dd>16-bit PCM WAV，44.1 或 48 kHz，单／双声道（导入后转单声道），每文件一击，0.05–1.50 秒，建议 0.15–0.80 秒。每种乐器 10 个编号槽，编号预设存在当前设备的浏览环境；「本轨专用」随谱携带，全谱内嵌采样共 640 KiB。</dd>
        <dt>音色库（导出／导入）</dt><dd>编号预设只存在当前设备的浏览环境，删除软件、清除浏览数据或换设备后不会保留。在「上传或管理预设…」面板下方点「导出音色库」，或在首页「⋯」选「导出音色库…」，把全部编号预设录音存为一个 .sounds.json 文件，保存方式与「下载」相同。恢复时点「导入音色库」或首页「⋯」→「导入音色库…」选择这个文件；用「导入鼓谱…」，或在安卓、iOS 应用中用「用其他应用打开」打开它，也会导入音色库。本机已有不同录音的槽位会先询问：「覆盖」用文件中的录音替换，「保留已有」只导入空槽位；完全相同的槽位不重复导入。「本轨专用」采样随鼓谱保存，不在音色库中。</dd>""")
edit('guide', """        <dt>备份与跨设备</dt><dd>本地谱库、编号预设及缓存按设备和运行环境保存。跨设备使用时，先导出鼓谱文件，再在另一端首页「⋯」导入。</dd>""",
     """        <dt>备份与跨设备</dt><dd>本地谱库、编号预设及缓存按设备和运行环境保存。跨设备使用时，先导出鼓谱文件，再在另一端首页「⋯」导入；编号预设用同一菜单的「导出音色库…」带走，在另一端「导入音色库…」。</dd>""")
edit('guide_en', """    <dt>Top-right ⋯ and language button</dt><dd>Import a .rhythm.json file, load the ensemble example, sort by last edit or name, or open the User Guide and About Rhythm Desk. Use the separate EN / 中文 button on Home to switch the interface language.</dd>""",
     """    <dt>Top-right ⋯ and language button</dt><dd>Import a .rhythm.json file, import or export the sound library (numbered preset recordings; see Mixing and samples), load the ensemble example, sort by last edit or name, or open the User Guide and About Rhythm Desk. Use the separate EN / 中文 button on Home to switch the interface language.</dd>""")
edit('guide_en', """    <dt>Sample limits</dt><dd>Use 16-bit PCM WAV at 44.1 or 48 kHz, mono or stereo. Stereo is converted to mono. Use one hit per file, 0.05–1.50 seconds long; 0.15–0.80 seconds is recommended. Each instrument has 10 numbered slots stored locally. Track-only samples travel with the score, up to 640 KiB of embedded samples per score.</dd>""",
     """    <dt>Sample limits</dt><dd>Use 16-bit PCM WAV at 44.1 or 48 kHz, mono or stereo. Stereo is converted to mono. Use one hit per file, 0.05–1.50 seconds long; 0.15–0.80 seconds is recommended. Each instrument has 10 numbered slots stored locally. Track-only samples travel with the score, up to 640 KiB of embedded samples per score.</dd>
    <dt>Sound library (export and import)</dt><dd>Numbered presets are stored only in this device’s browser environment; they are not kept when the app is removed, browsing data is cleared or you change devices. Choose Export Library at the bottom of the Upload or manage presets… panel, or Export Sound Library… in the Home ⋯ menu, to save every numbered preset recording as one .sounds.json file; it is saved the same way as Download. To restore, choose Import Library, or Import Sound Library… in the Home ⋯ menu, and pick that file; opening it with Import Rhythm…, or with Open with / Open in in the Android or iOS app, imports the library too. Slots that already hold different recordings ask first: Overwrite replaces them with the file’s recordings, Keep existing imports only into empty slots; identical slots are skipped. Track-only samples are saved with the score and are not part of the library.</dd>""")
edit('guide_en', """    <dt>Backup and move to another device</dt><dd>Local scores, numbered presets and caches are specific to the device and browser environment. Export the score file first, then import it from the Home ⋯ menu on the destination device.</dd>""",
     """    <dt>Backup and move to another device</dt><dd>Local scores, numbered presets and caches are specific to the device and browser environment. Export the score file first, then import it from the Home ⋯ menu on the destination device. Take numbered presets along with Export Sound Library… and Import Sound Library… in the same menu.</dd>""")
edit('guide_android', """文件不是鼓谱时会提示，不会加入谱库。""", """文件不是鼓谱时会提示，不会加入谱库；音色库文件（.sounds.json）会导入音色库。""")
edit('guide_android', """A file that is not a score is reported and not added.""",
     """A file that is not a score is reported and not added; a sound library file (.sounds.json) is imported into the sound library.""")
edit('i18n', """    'help.aboutUpdate': '本版：新增 iOS 应用（测试版，未签名 .ipa，用自己的 Apple ID 侧载安装）：下载、导出和「分享鼓谱…」打开系统分享面板（可「存储到文件」或发到微信、QQ、邮件、隔空投送），在其他应用里选「用其他应用打开」RhythmDesk 即可把鼓谱加入谱库。上一版（1.74）：Android 版的「分享鼓谱…」直接打开系统分享面板，可把鼓谱发到微信、QQ、邮件、网盘等应用。',""", """    'help.aboutUpdate': '本版：新增「音色库」导出与导入：在「上传或管理预设…」面板或首页「⋯」中，把本机全部编号预设录音存为一个文件（.sounds.json）；删除软件、换设备或换浏览器后导入这个文件即可恢复，不用重新录音。上一版（1.75）：新增 iOS 应用（测试版，未签名 .ipa，用自己的 Apple ID 侧载安装）。',""")
edit('i18n', """    'help.aboutUpdate': 'This release adds an iOS app (a test build: an unsigned .ipa you sideload with your own Apple ID). Download, exports and Share Rhythm… open the iOS share sheet (Save to Files, WeChat, QQ, Mail, AirDrop), and choosing RhythmDesk under Open in from another app adds a score to the library. 1.74 made Share Rhythm… in the Android app open the system share sheet, so you can send a score to a chat app, email, a cloud drive and so on.',""", """    'help.aboutUpdate': 'This release adds a sound library: Export Library in Upload or manage presets…, or Export Sound Library… in the Home ⋯ menu, saves every numbered preset recording on this device as one file (.sounds.json). After removing the app, or on another device or browser, import that file to restore the presets without recording them again. 1.75 added an iOS app (a test build: an unsigned .ipa you sideload with your own Apple ID).',""")

# ---------------------------------------------------------------- Version 1.75 -> 1.76 (released 2026-12-10)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
ANDROID_APP_VERSION_COUNT = 2
DATES = {'index': 2, 'guide': 3, 'guide_en': 1}  # "2026-12-09" -> "2026-12-10" (time datetime and text)
ANDROID_DATE_COUNT = 6
OLD_DATE, NEW_DATE = '2026-12-09', '2026-12-10'
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.76 更新：新增「音色库」导出与导入：在「上传或管理预设…」面板或首页「⋯」中，把本机全部编号预设录音存为一个文件'
               '（.sounds.json）；删除软件、换设备或换浏览器后导入即可恢复，不用重新录音。本机已有不同录音的槽位会先询问覆盖或保留。')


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
