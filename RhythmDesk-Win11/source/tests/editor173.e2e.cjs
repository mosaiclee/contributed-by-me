// 1.73 checks in a real Chromium page (Playwright): score files other apps share with the Android app.
// The Android page is served at its real origin (https://rhythmdesk.invalid/), and the writer page of the
// shell's Inbox activity, read from Inbox.java, runs against it with the same bridge methods the activity
// provides. Checked: a file arriving while the editor runs (BroadcastChannel), files stored while it was closed
// (load), a file found when the page becomes visible, several files at once, unreadable / non-JSON / non-score
// files (reported, not added), an open dialog, a Chinese title, and that each file is opened once and removed.
// Every page: Import still opens a score file and reports a non-JSON one.
// Run:
//   node editor173.e2e.cjs --inbox ../../../android/shell/src/org/rhythmdesk/app/Inbox.java \
//        ../../RhythmDesk.html ../../../android/index.html
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const {chromium} = require('playwright');

const ORIGIN = 'https://rhythmdesk.invalid/';

// The writer page is a Java string constant made of "..." pieces joined with +.
function writerPage(javaFile) {
  const java = fs.readFileSync(javaFile, 'utf8');
  const constant = java.match(/static final String PAGE = ([\s\S]*?);\n/);
  assert(constant, 'PAGE constant in Inbox.java');
  const pieces = [...constant[1].matchAll(/"((?:[^"\\]|\\.)*)"/g)].map(match => match[1]);
  const html = pieces.join('').replace(/\\(.)/g, (_, char) => ({n: '\n', t: '\t', '"': '"', '\\': '\\', "'": "'"})[char]);
  assert(html.includes("indexedDB.open('rhythmdesk-inbox', 1)"), 'writer page opens the inbox');
  assert(ORIGIN === java.match(/ORIGIN = "([^"]+)"/)[1], 'Inbox.java stores under the page origin');
  return html;
}

const b64 = text => Buffer.from(text, 'utf8').toString('base64');

async function androidChecks(browser, file, writer) {
  const page = fs.readFileSync(file, 'utf8');
  const context = await browser.newContext({viewport: {width: 412, height: 860}, hasTouch: true, isMobile: true, locale: 'zh-CN'});
  await context.route('**/*', route => {
    const url = route.request().url();
    if (url === ORIGIN + 'writer') return route.fulfill({contentType: 'text/html; charset=utf-8', body: writer});
    if (url === ORIGIN) return route.fulfill({contentType: 'text/html; charset=utf-8', body: page});
    return route.abort();
  });
  const errors = [];
  const openEditor = async () => {
    const editor = await context.newPage();
    editor.on('pageerror', error => errors.push(error.message));
    await editor.goto(ORIGIN);
    // Not visible: a waiting file opens in the editor as soon as the page has loaded.
    await editor.waitForSelector('#rhythmGrid', {state: 'attached'});
    await editor.waitForLoadState('load');
    return editor;
  };
  // What the Inbox activity does: the writer page with the activity's bridge (count, name, type, data, done).
  const deliver = async files => {
    const tab = await context.newPage();
    tab.on('pageerror', error => errors.push(error.message));
    await tab.addInitScript(files => {
      window.rhythmDeskInbox = {
        count: () => files.length, name: i => files[i].name, type: i => files[i].type, data: i => files[i].data,
        done: stored => { window.stored = stored; }
      };
    }, files);
    await tab.goto(ORIGIN + 'writer');
    await tab.waitForFunction(() => window.stored !== undefined);
    assert.equal(await tab.evaluate(() => window.stored), true, 'the writer page stored the files');
    await tab.close();
  };
  const inboxSize = editor => editor.evaluate(() => new Promise(resolve => {
    const request = indexedDB.open('rhythmdesk-inbox', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('files', {autoIncrement: true});
    request.onsuccess = () => {
      const db = request.result, count = db.transaction('files').objectStore('files').count();
      count.onsuccess = () => { db.close(); resolve(count.result); };
    };
  }));
  const library = editor => editor.evaluate(() => [...documents.values()].map(item => (item.draft ?? item.saved).title).sort());
  const state = editor => editor.evaluate(() => ({title: doc.title, editing: el.rhythmBrowser.hidden, status: el.status.hidden ? '' : el.status.textContent}));

  // A score from the page itself, with a Chinese title.
  let editor = await openEditor();
  const score = title => editor.evaluate(title => { const s = demoProject(); s.title = title; return JSON.stringify(s, null, 2); }, title);
  const first = await score('分享的鼓谱 ✓');
  assert.equal(await editor.evaluate(() => typeof rhythmDeskReceiveFiles), 'function');
  const before = await library(editor);

  // 1. Editor running: the broadcast opens the file at once.
  await deliver([{name: '分享的鼓谱 ✓.rhythm.json', type: 'application/json', data: b64(first)}]);
  await editor.waitForFunction(() => doc.title === '分享的鼓谱 ✓');
  let now = await state(editor);
  assert(now.editing, 'the received score is open in the editor');
  assert.equal(now.status, '已打开《分享的鼓谱 ✓》。');
  assert.deepEqual(await library(editor), [...before, '分享的鼓谱 ✓'].sort(), 'added to the library once');
  assert.equal(await inboxSize(editor), 0, 'the inbox is emptied');
  // Stored in localStorage like any new score: still there after a reload.
  await editor.reload();
  await editor.waitForSelector('#rhythmGrid');
  assert((await library(editor)).includes('分享的鼓谱 ✓'), 'kept after a reload');

  // 2. Editor closed: files stored meanwhile open when it starts; several at once are all added, the last one opens.
  const second = await score('第二个'), third = await score('Third');
  await editor.close();
  await deliver([{name: 'a.rhythm.json', type: 'application/json', data: b64(second)},
                 {name: 'b.rhythm.json', type: 'application/octet-stream', data: b64(third)}]);
  editor = await openEditor();
  await editor.waitForFunction(() => doc.title === 'Third');
  const titles = await library(editor);
  assert.equal(titles.filter(title => title === '第二个').length, 1);
  assert.equal(titles.filter(title => title === 'Third').length, 1);
  assert.equal(await inboxSize(editor), 0);

  // 3. A file found when the page becomes visible (no broadcast), with a dialog open: the dialog closes.
  const fourth = await score('Visible');
  await editor.evaluate(() => openTempoEditor());
  assert.equal(await editor.locator('dialog.tempo-editor').count(), 1);
  await editor.evaluate(async data => {
    await new Promise(resolve => {
      const request = indexedDB.open('rhythmdesk-inbox', 1);
      request.onsuccess = () => {
        const db = request.result, tx = db.transaction('files', 'readwrite');
        tx.objectStore('files').add({name: 'v.rhythm.json', type: '', data, time: Date.now()});
        tx.oncomplete = () => { db.close(); resolve(); };
      };
    });
    document.dispatchEvent(new Event('visibilitychange'));
  }, b64(fourth));
  await editor.waitForFunction(() => doc.title === 'Visible');
  assert.equal(await editor.locator('dialog.tempo-editor').count(), 0, 'the open dialog was closed');

  // 4. Files that are not scores: reported, not added, removed from the inbox.
  const count = (await library(editor)).length;
  const cases = [
    [{name: '照片.jpg', type: 'image/jpeg', data: null}, '无法读取「照片.jpg」：发送它的应用没有允许 RhythmDesk 打开，或文件超过 32 MB。'],
    [{name: 'note.txt', type: 'text/plain', data: b64('hello')}, '文件无法读取为节奏 JSON。'],
    [{name: 'other.json', type: 'application/json', data: b64('{"a": 1}')}, null]];
  for (const [item, message] of cases) {
    await editor.evaluate(() => { el.status.hidden = true; });
    await deliver([item]);
    await editor.waitForFunction(() => !el.status.hidden);
    now = await state(editor);
    if (message) assert.equal(now.status, message, item.name);
    else assert(now.status && !now.status.startsWith('已打开'), `${item.name}: ${now.status}`);
    assert.equal(now.title, 'Visible', `${item.name}: the open score stays`);
  }
  assert.equal((await library(editor)).length, count, 'nothing added');
  assert.equal(await inboxSize(editor), 0);

  // 5. Two deliveries back to back: each file opens exactly once.
  const fifth = await score('Fifth'), sixth = await score('Sixth');
  await Promise.all([deliver([{name: '5.rhythm.json', type: 'application/json', data: b64(fifth)}]),
                     deliver([{name: '6.rhythm.json', type: 'application/json', data: b64(sixth)}])]);
  await editor.waitForFunction(() => ['Fifth', 'Sixth'].every(title => [...documents.values()].some(item => (item.draft ?? item.saved).title === title)));
  await editor.waitForTimeout(300);
  const after = await library(editor);
  assert.equal(after.filter(title => title === 'Fifth').length, 1);
  assert.equal(after.filter(title => title === 'Sixth').length, 1);
  assert.equal(await inboxSize(editor), 0);
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
}

// Every page: Import opens a score file through the same code, and reports a file that is not JSON.
async function importChecks(browser, file) {
  const context = await browser.newContext({locale: 'zh-CN'});
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('file://' + path.resolve(file));
  await page.waitForSelector('#rhythmGrid');
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'rhythmdesk-import-'));
  const good = path.join(dir, 'import.rhythm.json'), bad = path.join(dir, 'bad.rhythm.json');
  fs.writeFileSync(good, await page.evaluate(() => { const s = demoProject(); s.title = '导入的鼓谱'; return JSON.stringify(s); }));
  fs.writeFileSync(bad, 'not json');
  await page.setInputFiles('#file', good);
  await page.waitForFunction(() => doc?.title === '导入的鼓谱');
  assert.equal(await page.evaluate(() => el.status.textContent), '已打开《导入的鼓谱》。');
  await page.setInputFiles('#file', bad);
  await page.waitForFunction(() => el.status.textContent === '文件无法读取为节奏 JSON。');
  assert.equal(await page.evaluate(() => doc.title), '导入的鼓谱', 'a bad file changes nothing');
  fs.rmSync(dir, {recursive: true, force: true});
  assert.deepEqual(errors, []);
  await context.close();
}

(async () => {
  const args = process.argv.slice(2);
  const at = args.indexOf('--inbox');
  const java = at >= 0 ? args.splice(at, 2)[1] : null;
  if (!args.length) throw new Error('usage: node editor173.e2e.cjs [--inbox Inbox.java] PAGE.html …');
  const writer = java ? writerPage(java) : null;
  const browser = await chromium.launch();
  try {
    for (const file of args) {
      await importChecks(browser, file);
      const android = fs.readFileSync(file, 'utf8').includes("const INBOX = 'rhythmdesk-inbox'");
      if (android) {
        assert(writer, 'an Android page needs --inbox Inbox.java');
        await androidChecks(browser, file, writer);
      }
      console.log(`  PASS import${android ? ' and files shared from other apps' : ''}: ${path.resolve(file)}`);
    }
  } finally { await browser.close(); }
  console.log('PASS 1.73 checks on ' + args.length + ' page(s).');
})().catch(error => { console.error(error); process.exitCode = 1; });
