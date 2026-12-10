// 1.76 checks in a real Chromium page (Playwright): the sound library, every numbered preset recording of a
// device in one file (.sounds.json), exported and imported again. Each page is served at its real origin
// (https://rhythmdesk.invalid/) and saves the way it does on its platform:
//   - Windows 11 and the iPhone offline file (Chromium has a folder picker): an in-memory folder stands in for
//     showDirectoryPicker, so the real saving code (conflict check, writable stream) runs;
//   - Android: the shell's save prompts (rhythmdesk-save, rhythmdesk-chunk, rhythmdesk-end) are answered the way
//     android/shell answers them, and rhythmDeskFinishDownload(true) is called once the "system sheet" accepts;
//   - iOS: webkit.messageHandlers.rhythmDesk receives {type: 'share', files: [{name, data}]} and replies "shared".
// Checked on every page:
//   - an empty library reports that there is nothing to export (Home ⋯ menu);
//   - Export Library (sample panel) writes every recorded slot, in instrument and slot order, with the exact
//     recordings, under RhythmDesk-音色库-YYYY-MM-DD.sounds.json (English: RhythmDesk-sound-library-…);
//   - after the preset database is deleted (the app removed) and the page reloads, Import Library restores every
//     slot exactly; the restored presets survive another reload;
//   - importing identical slots again changes nothing and says so;
//   - a slot that already holds different recordings asks first: Keep existing imports only empty slots,
//     Overwrite replaces the whole slot (strokes the file lacks return to built-in), Cancel writes nothing;
//   - files that are not JSON, a score file, a newer format, an empty list, and malformed entries are refused
//     with a message and change nothing;
//   - a library file opened with Import Rhythm… imports the library and adds no score; on Android a library
//     file shared to RhythmDesk (the shell's inbox), on iOS one opened in RhythmDesk (rhythmDeskOpenFiles), too;
//   - without preset storage the buttons and menu items are disabled;
//   - the help text describes the sound library; the page asks the network for nothing (the Windows page reads
//     sounds/recorded-samples.js from its own folder) and has no errors.
// Run:
//   node editor176.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html [iPhone offline .html]
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const ORIGIN = 'https://rhythmdesk.invalid/';
const IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148';

// A short sine-wave recording: 16-bit mono PCM, base64, as the page stores it.
function sample(name, frequency, seconds = 0.1, rate = 44100) {
  const frames = Math.round(seconds * rate);
  const bytes = Buffer.alloc(frames * 2);
  for (let i = 0; i < frames; i++) {
    bytes.writeInt16LE(Math.round(Math.sin(2 * Math.PI * frequency * i / rate) * 12000 * (1 - i / frames)), i * 2);
  }
  return {name, rate, pcm: bytes.toString('base64')};
}
const A = sample('低音 ✓.wav', 80), B = sample('Tone.wav', 300, 0.12, 48000), C = sample('Slap.wav', 700);
const D = sample('Djembe 3 bass.wav', 90, 0.2), E = sample('Bell 铃.wav', 1200, 0.08);
const F = sample('Changed.wav', 150), G = sample('Extra H.wav', 400);
const EXPECTED = [
  {instrument: 'djembe', slot: 1, strokes: {B: A, T: B, S: C}},
  {instrument: 'djembe', slot: 3, strokes: {B: D}},
  {instrument: 'bell', slot: 2, strokes: {X: E}},
];

function kindOf(html) {
  if (html.includes('globalThis.rhythmDeskOpenFiles')) return 'ios';
  if (html.includes("const INBOX = 'rhythmdesk-inbox'")) return 'android';
  return 'web';
}

async function openPage(context, kind, saves, errors) {
  const page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  if (kind === 'android') {
    // The shell's save prompts: the "system sheet" accepts, then the page writes the file in base64 chunks.
    let current = null;
    page.on('dialog', async dialog => {
      const message = dialog.message();
      if (message === 'rhythmdesk-save') {
        current = {name: dialog.defaultValue(), chunks: []};
        await dialog.accept('ok');
        page.evaluate(() => rhythmDeskFinishDownload(true)).catch(() => {});
      } else if (message === 'rhythmdesk-chunk') {
        current.chunks.push(Buffer.from(dialog.defaultValue(), 'base64'));
        await dialog.accept('ok');
      } else if (message === 'rhythmdesk-end') {
        saves.push({name: current.name, text: Buffer.concat(current.chunks).toString('utf8')});
        current = null;
        await dialog.accept('ok');
      } else {
        errors.push('unexpected dialog: ' + message);
        await dialog.dismiss();
      }
    });
  } else {
    page.on('dialog', dialog => { errors.push('unexpected dialog: ' + dialog.message()); dialog.dismiss(); });
    await page.exposeFunction('recordSave', (name, text) => { saves.push({name, text}); });
  }
  if (kind === 'web') await page.addInitScript(() => {
    // An in-memory folder for the Windows saving route (showDirectoryPicker + writable stream).
    const files = new Map();
    const notFound = () => new DOMException('missing', 'NotFoundError');
    const folder = {
      async getFileHandle(name, options = {}) {
        if (!files.has(name) && !options.create) throw notFound();
        return {async createWritable() {
          const parts = [];
          return {
            async write(data) { parts.push(data); },
            async close() { const text = await new Blob(parts).text(); files.set(name, text); await window.recordSave(name, text); },
            async abort() {},
          };
        }};
      },
    };
    window.clearFolder = () => files.clear();
    window.showDirectoryPicker = async () => folder;
  });
  if (kind === 'ios') await page.addInitScript(() => {
    delete window.showDirectoryPicker;
    delete Window.prototype.showDirectoryPicker;
    window.webkit = {messageHandlers: {rhythmDesk: {async postMessage(body) {
      if (body.type !== 'share') return 'failed';
      for (const file of body.files) {
        const bytes = Uint8Array.from(atob(file.data), char => char.charCodeAt(0));
        await window.recordSave(file.name, new TextDecoder().decode(bytes));
      }
      return 'shared';
    }}}};
  });
  await page.goto(ORIGIN);
  await page.waitForSelector('#rhythmGrid');
  await page.waitForFunction(() => presetStorageAvailable === true);
  if (kind === 'web') await page.evaluate(() => window.clearFolder());
  return page;
}

async function waitForSave(saves, count) {
  for (let i = 0; i < 200 && saves.length <= count; i++) await new Promise(resolve => setTimeout(resolve, 25));
  assert(saves.length > count, 'a file was saved');
  return saves.at(-1);
}

async function seed(page, entries) {
  await page.evaluate(async entries => {
    for (const [type, slot, stroke, value] of entries) await writePresetSample(type, slot, stroke, value ?? undefined);
  }, entries);
}

const library = page => page.evaluate(() => recordedPresetSlots().map(({type, slot, samples}) =>
  ({instrument: type, slot, strokes: samples})));

async function openPanel(page) {
  await page.evaluate(() => {
    if (browsing || !doc) openNewScore(demoProject(), '');
    if (el.samplePanel.open) el.samplePanel.close();
    openSamplePanel(doc.tracks[0]);
  });
}

async function closePanel(page) {
  await page.evaluate(() => { if (el.samplePanel.open) el.samplePanel.close(); });
}

async function homeMenu(page, labelKey, click = true) {
  await page.evaluate(() => { closePopups(); showBrowser(); });
  await page.click('#browserMore');
  const label = await page.evaluate(key => t(key), labelKey);
  const button = page.locator('#menu button', {hasText: label});
  assert.equal(await button.count(), 1, label);
  if (click) await button.click();
  return button;
}

async function importFile(page, input, text, name = 'library.sounds.json') {
  await page.setInputFiles(input, {name, mimeType: 'application/json', buffer: Buffer.from(text, 'utf8')});
}

const status = page => page.evaluate(() => el.status.textContent);
const panelMessage = page => page.evaluate(() => el.sampleMessage.textContent);
const tr = (page, key, values = {}) => page.evaluate(([key, values]) => t(key, values), [key, values]);
const localDate = page => page.evaluate(() => {
  const now = new Date();
  return [now.getFullYear(), now.getMonth() + 1, now.getDate()].map(part => String(part).padStart(2, '0')).join('-');
});

async function checks(browser, file) {
  const html = fs.readFileSync(file, 'utf8');
  const kind = kindOf(html);
  const context = await browser.newContext(kind === 'web'
    ? {viewport: {width: 1280, height: 860}, locale: 'zh-CN'}
    : {viewport: {width: 412, height: 860}, hasTouch: true, isMobile: true, locale: 'zh-CN',
       ...(kind === 'ios' ? {userAgent: IPHONE_UA} : {})});
  const requests = [];
  await context.route('**/*', route => {
    const url = route.request().url();
    if (url === ORIGIN) return route.fulfill({contentType: 'text/html; charset=utf-8', body: html});
    // The Windows page loads its recorded sounds from the file beside it (sounds/recorded-samples.js).
    const local = url.startsWith(ORIGIN) && path.join(path.dirname(file), decodeURIComponent(new URL(url).pathname));
    if (local && local.startsWith(path.dirname(file) + path.sep) && fs.existsSync(local)) return route.fulfill({path: local});
    requests.push(url);
    return route.abort();
  });
  const saves = [], errors = [];
  let page = await openPage(context, kind, saves, errors);

  // Help text.
  const body = await page.evaluate(() => document.body.innerHTML);
  assert(body.includes('<dt>音色库（导出／导入）</dt>') && body.includes('<dt>Sound library (export and import)</dt>'), 'guide entry');
  assert(body.includes('编号预设用同一菜单的「导出音色库…」带走'), 'backup entry mentions the library');
  if (kind !== 'web') {
    assert(body.includes('音色库文件（.sounds.json）会导入音色库'), 'received-file entry');
    assert(body.includes('a sound library file (.sounds.json) is imported into the sound library'), 'received-file entry, English');
  }
  // 1.76 and 1.77 also found the sound library in the About text (this release, then the previous one); from 1.78
  // the About text covers later releases, and the guide entries above describe the library.

  // 1. Nothing to export yet (Home ⋯ menu); both menu items are there and enabled.
  assert.deepEqual(await library(page), []);
  const importItem = await homeMenu(page, 'sound.importMenu', false);
  assert.equal(await importItem.isDisabled(), false);
  await page.evaluate(() => closePopups());
  await homeMenu(page, 'sound.exportMenu');
  await page.waitForFunction(() => el.status.textContent === t('sound.nothing'));
  assert.equal(saves.length, 0);

  // 2. Export Library in the sample panel writes every recorded slot.
  await seed(page, [['djembe', 1, 'B', A], ['djembe', 1, 'T', B], ['djembe', 1, 'S', C], ['djembe', 3, 'B', D], ['bell', 2, 'X', E]]);
  await openPanel(page);
  assert.equal(await page.isVisible('#soundExport'), true);
  assert.equal(await page.isDisabled('#soundExport'), false);
  assert.equal(await page.isDisabled('#soundImport'), false);
  assert.equal(await page.textContent('#soundExport'), '导出音色库');
  assert.equal(await page.textContent('#soundImport'), '导入音色库');
  assert((await page.textContent('.sound-library .sample-standard')).startsWith('音色库把本机全部编号预设录音导出为一个文件'));
  await page.click('#soundExport');
  const exported = await waitForSave(saves, 0);
  const date = await localDate(page);
  assert.equal(exported.name, `RhythmDesk-音色库-${date}.sounds.json`);
  const data = JSON.parse(exported.text);
  assert.equal(data.format, 'rhythm-desk-sounds');
  assert.equal(data.version, 1);
  assert(!Number.isNaN(Date.parse(data.exported)) && data.exported.endsWith('Z'), 'export time');
  assert.deepEqual(data.presets, EXPECTED, 'every recorded slot, in instrument and slot order, exactly');
  assert.deepEqual(Object.keys(data), ['format', 'version', 'exported', 'presets']);
  await page.waitForFunction(name => el.sampleMessage.textContent === t('sound.exported', {name, slots: 3}), exported.name);
  await closePanel(page);
  const libraryText = exported.text;

  // 3. The app is removed: the preset database is gone. Import Library restores every slot.
  await page.evaluate(() => new Promise((resolve, reject) => {
    const request = indexedDB.deleteDatabase('rhythm-desk.presets');
    request.onsuccess = resolve; request.onerror = () => reject(request.error); request.onblocked = () => reject(new Error('blocked'));
  }));
  await page.reload();
  await page.waitForSelector('#rhythmGrid');
  await page.waitForFunction(() => presetStorageAvailable === true);
  assert.deepEqual(await library(page), [], 'presets gone');
  await openPanel(page);
  const [chooser] = await Promise.all([page.waitForEvent('filechooser'), page.click('#soundImport')]);
  await chooser.setFiles({name: exported.name, mimeType: 'application/json', buffer: Buffer.from(libraryText, 'utf8')});
  await page.waitForFunction(() => el.sampleMessage.textContent === t('sound.imported', {n: 3}));
  assert.deepEqual(await library(page), EXPECTED, 'restored exactly');
  assert.equal(await page.evaluate(() => el.sampleApply.disabled), false, 'slot 1 can be applied again');
  await closePanel(page);
  await page.reload();
  await page.waitForSelector('#rhythmGrid');
  await page.waitForFunction(() => presetStorageAvailable === true);
  assert.deepEqual(await library(page), EXPECTED, 'restored presets are stored');

  // 4. The same file again: nothing to import.
  await page.evaluate(() => { el.status.textContent = ''; });
  await importFile(page, '#soundFile', libraryText);
  await page.waitForFunction(() => el.status.textContent === t('sound.upToDate', {slots: 3}));
  assert.deepEqual(await library(page), EXPECTED);

  // 5. Conflicts: djembe 1 now holds a different bass, bell 2 is empty, djembe 3 is identical.
  await seed(page, [['djembe', 1, 'B', F], ['bell', 2, 'X', null]]);
  await importFile(page, '#soundFile', libraryText);
  await page.waitForFunction(() => el.soundImportPanel.open);
  assert.equal(await page.textContent('#soundImportMessage'), await tr(page, 'sound.conflict', {slots: 3, conflicts: 1}));
  assert.equal(await page.textContent('#soundImportReplace'), '覆盖');
  assert.equal(await page.textContent('#soundImportKeep'), '保留已有');
  await page.click('#soundImportKeep');
  await page.waitForFunction(() => el.status.textContent === t('sound.importedKept', {n: 1, kept: 1}));
  assert.deepEqual(await library(page), [{instrument: 'djembe', slot: 1, strokes: {B: F, T: B, S: C}}, EXPECTED[1], EXPECTED[2]],
    'Keep existing: only the empty slot is imported');

  // Overwrite replaces the whole slot: the extra H stroke returns to built-in.
  await seed(page, [['djembe', 1, 'H', G]]);
  await importFile(page, '#soundFile', libraryText);
  await page.waitForFunction(() => el.soundImportPanel.open);
  await page.click('#soundImportReplace');
  await page.waitForFunction(() => el.status.textContent === t('sound.imported', {n: 1}));
  assert.deepEqual(await library(page), EXPECTED, 'Overwrite: the slot is the file’s');

  // Cancel writes nothing.
  await seed(page, [['djembe', 3, 'B', F]]);
  const before = await library(page);
  await page.evaluate(() => { el.status.textContent = ''; });
  await importFile(page, '#soundFile', libraryText);
  await page.waitForFunction(() => el.soundImportPanel.open);
  await page.click('[data-close="soundImportPanel"]');
  await page.waitForFunction(() => !el.soundImportPanel.open);
  await page.waitForTimeout(100);
  assert.deepEqual(await library(page), before, 'Cancel: nothing changes');
  assert.equal(await status(page), '');
  await seed(page, [['djembe', 3, 'B', D]]);
  assert.deepEqual(await library(page), EXPECTED);

  // 6. Files that are not sound libraries change nothing.
  const score = await page.evaluate(() => JSON.stringify(demoProject()));
  const entry = (instrument, slot, strokes) => ({instrument, slot, strokes});
  const libraryFile = presets => JSON.stringify({format: 'rhythm-desk-sounds', version: 1, exported: new Date().toISOString(), presets});
  const bad = [
    ['not json {', 'sound.invalid'],
    [score, 'sound.invalid'],
    ['[]', 'sound.invalid'],
    [JSON.stringify({format: 'rhythm-desk-sounds', version: 2, presets: []}), 'sound.newer'],
    [JSON.stringify({format: 'rhythm-desk-sounds', version: 0, presets: []}), 'sound.invalid'],
    [JSON.stringify({format: 'rhythm-desk-sounds', version: 1}), 'sound.invalid'],
    [libraryFile([]), 'sound.emptyFile'],
    [libraryFile([entry('djembe', 11, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 0, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 1.5, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('piano', 1, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('__proto__', 1, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('toString', 1, {B: A})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 2, {B: A}), entry('djembe', 2, {T: B})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 2, {})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 2, {Q: A})]), 'sound.invalid'],
    [libraryFile([entry('bell', 2, {X: {...E, rate: 22050}})]), 'sound.invalid'],
    [libraryFile([entry('bell', 2, {X: {...E, pcm: 'AAA'}})]), 'sound.invalid'],
    [libraryFile([entry('bell', 2, {X: {...E, pcm: 'AAAA'}})]), 'sound.invalid'],
    [libraryFile([entry('djembe', 2, {B: A}), null]), 'sound.invalid'],
  ];
  await seed(page, [['bell', 2, 'X', null]]);
  const kept = await library(page);
  for (const [text, key] of bad) {
    await page.evaluate(() => { el.status.textContent = ''; });
    await importFile(page, '#soundFile', text);
    await page.waitForFunction(key => el.status.textContent === t(key), key);
    assert.equal(await page.evaluate(() => el.soundImportPanel.open), false);
  }
  assert.deepEqual(await library(page), kept, 'refused files change nothing');
  await openPanel(page);
  await importFile(page, '#soundFile', score);
  await page.waitForFunction(() => el.sampleMessage.textContent === t('sound.invalid'));
  await closePanel(page);

  // 7. A library file given to Import Rhythm… imports the library and adds no score.
  const scores = await page.evaluate(() => documents.size);
  const title = await page.evaluate(() => doc?.title);
  await page.evaluate(() => { el.status.textContent = ''; });
  await importFile(page, '#file', libraryText);
  await page.waitForFunction(() => el.status.textContent === t('sound.imported', {n: 1}));
  assert.deepEqual(await library(page), EXPECTED);
  assert.equal(await page.evaluate(() => documents.size), scores, 'no score added');
  assert.equal(await page.evaluate(() => doc?.title), title);

  // 8. The platform's own way of opening received files.
  if (kind === 'ios') {
    await seed(page, [['bell', 2, 'X', null]]);
    await page.evaluate(() => { el.status.textContent = ''; });
    assert.equal(await page.evaluate(text => rhythmDeskOpenFiles([{name: 'Library.sounds.json', text}]), libraryText), 1);
    await page.waitForFunction(() => el.status.textContent === t('sound.imported', {n: 1}));
    assert.deepEqual(await library(page), EXPECTED);
    assert.equal(await page.evaluate(() => documents.size), scores);
  }
  if (kind === 'android') {
    await seed(page, [['bell', 2, 'X', null]]);
    await page.evaluate(async data => {
      el.status.textContent = '';
      await new Promise(resolve => {
        const request = indexedDB.open('rhythmdesk-inbox', 1);
        request.onupgradeneeded = () => request.result.createObjectStore('files', {autoIncrement: true});
        request.onsuccess = () => {
          const db = request.result, tx = db.transaction('files', 'readwrite');
          tx.objectStore('files').add({name: 'Library.sounds.json', type: 'application/json', data, time: Date.now()});
          tx.oncomplete = () => { db.close(); resolve(); };
        };
      });
      await rhythmDeskReceiveFiles();
    }, Buffer.from(libraryText, 'utf8').toString('base64'));
    await page.waitForFunction(() => el.status.textContent === t('sound.imported', {n: 1}));
    assert.deepEqual(await library(page), EXPECTED);
    assert.equal(await page.evaluate(() => documents.size), scores);
  }

  // 9. English.
  await page.evaluate(() => switchLanguage());
  await openPanel(page);
  assert.equal(await page.textContent('#soundExport'), 'Export Library');
  assert.equal(await page.textContent('#soundImport'), 'Import Library');
  if (kind === 'web') await page.evaluate(() => window.clearFolder());
  const count = saves.length;
  await page.click('#soundExport');
  const english = await waitForSave(saves, count);
  assert.equal(english.name, `RhythmDesk-sound-library-${date}.sounds.json`);
  assert.deepEqual(JSON.parse(english.text).presets, EXPECTED);
  await page.waitForFunction(name => el.sampleMessage.textContent === `Sound library exported: ${name} (presets: 3)`, english.name);
  await closePanel(page);
  await homeMenu(page, 'sound.exportMenu', false);
  assert.equal(await page.locator('#menu button', {hasText: 'Import Sound Library…'}).count(), 1);
  await page.evaluate(() => { closePopups(); switchLanguage(); });

  // 10. Without preset storage the library cannot be used.
  await page.evaluate(() => { presetStorageAvailable = false; });
  assert.equal(await (await homeMenu(page, 'sound.exportMenu', false)).isDisabled(), true);
  assert.equal(await page.locator('#menu button', {hasText: '导入音色库…'}).isDisabled(), true);
  await page.evaluate(() => closePopups());
  await openPanel(page);
  assert.equal(await page.isDisabled('#soundExport'), true);
  assert.equal(await page.isDisabled('#soundImport'), true);
  await closePanel(page);
  await page.evaluate(() => { presetStorageAvailable = true; });

  assert.deepEqual(requests, [], 'no network requests');
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
  console.log(`PASS 1.76 sound library (${kind}): ${path.basename(file)}`);
}

(async () => {
  const files = process.argv.slice(2);
  assert(files.length, 'usage: node editor176.e2e.cjs PAGE.html [PAGE.html …]');
  const browser = await chromium.launch();
  try {
    for (const file of files) await checks(browser, path.resolve(file));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
