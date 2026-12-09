// 1.74 checks in a real Chromium page (Playwright): Share Rhythm… on Android opens the system share sheet.
// The Android page is served at its real origin (https://rhythmdesk.invalid/) with a stand-in for the shell's
// JavaScript interface rhythmDeskShare (android/shell/src/org/rhythmdesk/app/Share.java: share(name, text,
// title) returns true once the share sheet opens). Checked, from the editor's ⋯ menu and from a library card:
// the bridge gets the score file name, the portable score text (the same text the save fallback writes) and the
// share-sheet title in the current language, and nothing is saved; when the bridge reports false, throws, or is
// missing (an older shell), the file is saved as before and the page says so.
// Pages without the bridge (Windows 11, iPhone offline): Share Rhythm… still saves the file as before.
// Run:
//   node editor174.e2e.cjs ../../RhythmDesk.html ../../../android/index.html
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const ORIGIN = 'https://rhythmdesk.invalid/';
const TITLE = '分享 测试 ✓';

async function shareFrom(page, where) {
  if (where === 'card') {
    await page.evaluate(() => showBrowser());
    const card = page.locator('.rhythm-card', {hasText: '分享 测试'}).first();
    await card.click({button: 'right'});
  } else {
    await page.evaluate(() => { if (browsing) openDocument(activeId); });
    await page.click('#more');
  }
  const label = await page.evaluate(() => t('share.menu'));
  await page.locator('#menu button', {hasText: label}).click();
}

async function newScore(page) {
  await page.evaluate(title => {
    const project = demoProject();
    project.title = title;
    openNewScore(project, '');
  }, TITLE);
  await page.waitForFunction(title => doc?.title === title, TITLE);
}

async function androidChecks(browser, file) {
  const html = fs.readFileSync(file, 'utf8');
  const context = await browser.newContext({viewport: {width: 412, height: 860}, hasTouch: true, isMobile: true, locale: 'zh-CN'});
  await context.route('**/*', route => route.request().url() === ORIGIN
    ? route.fulfill({contentType: 'text/html; charset=utf-8', body: html}) : route.abort());
  const errors = [];
  const open = async withBridge => {
    const page = await context.newPage();
    page.on('pageerror', error => errors.push(error.message));
    page.dialogs = [];
    page.on('dialog', dialog => { page.dialogs.push({type: dialog.type(), message: dialog.message(), value: dialog.defaultValue()}); dialog.dismiss(); });
    if (withBridge) await page.addInitScript(() => {
      // What the shell's Share object does, as seen from the page.
      window.shareCalls = [];
      window.shareResult = true;
      window.rhythmDeskShare = {
        share(name, text, title) {
          window.shareCalls.push({name, text, title});
          if (window.shareResult === 'throw') throw new Error('Java exception');
          return window.shareResult;
        }
      };
    });
    await page.goto(ORIGIN);
    await page.waitForSelector('#rhythmGrid');
    return page;
  };

  const page = await open(true);
  await newScore(page);
  const expectedName = await page.evaluate(() => safeFileName(doc.title) + '.rhythm.json');
  assert(expectedName.startsWith('分享') && expectedName.endsWith('.rhythm.json'), expectedName);
  await page.evaluate(() => { el.status.textContent = ''; });

  // 1. The editor's ⋯ menu.
  await shareFrom(page, 'more');
  let calls = await page.evaluate(() => window.shareCalls);
  assert.equal(calls.length, 1, 'the bridge is called once');
  assert.equal(calls[0].name, expectedName);
  assert.equal(calls[0].title, '分享鼓谱', 'share-sheet title in Chinese');
  const shared = JSON.parse(calls[0].text);
  assert.equal(shared.title, TITLE);
  assert(shared.tracks.every(track => !('preset' in track)), 'the portable file carries no preset links');
  assert.equal(await page.evaluate(text => readProject(JSON.parse(text)).tracks.length, calls[0].text),
    await page.evaluate(() => doc.tracks.length), 'the shared file opens as the same score');
  assert.deepEqual(page.dialogs, [], 'nothing is saved');
  assert.equal(await page.evaluate(() => el.status.textContent), '', 'no "send the file yourself" message');

  // 2. A library card's menu shares the saved or draft score the same way.
  await shareFrom(page, 'card');
  calls = await page.evaluate(() => window.shareCalls);
  assert.equal(calls.length, 2);
  assert.equal(calls[1].name, expectedName);
  assert.equal(JSON.parse(calls[1].text).title, TITLE);
  assert.deepEqual(page.dialogs, []);

  // 3. The bridge cannot open the sheet: the file is saved instead, with the same text.
  for (const result of [false, 'throw']) {
    await page.evaluate(result => {
      window.shareResult = result;
      window.saved = null;
      el.status.textContent = '';
      const original = globalThis.rhythmDeskDownload;
      globalThis.rhythmDeskDownload = async (blob, name) => {
        window.saved = {name, text: await blob.text()};
        globalThis.rhythmDeskDownload = original;
        return original(blob, name);    // the real save bridge: asks the shell with prompt('rhythmdesk-save')
      };
    }, result);
    await shareFrom(page, 'more');
    await page.waitForFunction(() => window.saved);
    const saved = await page.evaluate(() => window.saved);
    calls = await page.evaluate(() => window.shareCalls);
    assert.equal(saved.name, expectedName);
    assert.equal(saved.text, calls.at(-1).text, 'the saved file is the file that would have been shared');
    assert.equal(await page.evaluate(() => el.status.textContent), '请将鼓谱文件发给对方，并在 RhythmDesk 中导入。');
    assert.deepEqual(page.dialogs.at(-1), {type: 'prompt', message: 'rhythmdesk-save', value: expectedName});
  }

  // 4. English: the share sheet is titled in English.
  await page.evaluate(() => { window.shareResult = true; switchLanguage(); });
  await shareFrom(page, 'more');
  calls = await page.evaluate(() => window.shareCalls);
  assert.equal(calls.at(-1).title, 'Share score');
  await page.evaluate(() => switchLanguage());
  await page.close();

  // 5. An older shell without the bridge: the file is saved as before 1.74.
  const old = await open(false);
  await newScore(old);
  assert.equal(await old.evaluate(() => typeof globalThis.rhythmDeskShare), 'undefined');
  await shareFrom(old, 'more');
  await old.waitForFunction(() => el.status.textContent === '请将鼓谱文件发给对方，并在 RhythmDesk 中导入。');
  assert.deepEqual(old.dialogs.at(-1), {type: 'prompt', message: 'rhythmdesk-save', value: expectedName});
  await old.close();
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
}

// Pages without the Android shell: Share Rhythm… saves the file as before.
async function plainChecks(browser, file) {
  const context = await browser.newContext({locale: 'zh-CN', acceptDownloads: true});
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  // The name the page asks for (a file:// page's blob download is saved as "download" by Chromium).
  await page.addInitScript(() => {
    window.downloadNames = [];
    const click = HTMLAnchorElement.prototype.click;
    HTMLAnchorElement.prototype.click = function () { if (this.download) window.downloadNames.push(this.download); return click.call(this); };
  });
  await page.goto('file://' + path.resolve(file));
  await page.waitForSelector('#rhythmGrid');
  assert.equal(await page.evaluate(() => typeof globalThis.rhythmDeskShare), 'undefined');
  await newScore(page);
  if (await page.evaluate(() => Boolean(navigator.canShare))) throw new Error('this browser has a share sheet; run headless Chromium on Linux');
  const download = page.waitForEvent('download');
  await shareFrom(page, 'more');
  const saved = await download;
  assert.deepEqual(await page.evaluate(() => window.downloadNames), [await page.evaluate(() => safeFileName(doc.title) + '.rhythm.json')]);
  assert.equal(JSON.parse(fs.readFileSync(await saved.path(), 'utf8')).title, TITLE);
  await page.waitForFunction(() => el.status.textContent === '请将鼓谱文件发给对方，并在 RhythmDesk 中导入。');
  assert.deepEqual(errors, []);
  await context.close();
}

(async () => {
  const args = process.argv.slice(2);
  if (!args.length) throw new Error('usage: node editor174.e2e.cjs PAGE.html …');
  const browser = await chromium.launch();
  try {
    for (const file of args) {
      const android = fs.readFileSync(file, 'utf8').includes('globalThis.rhythmDeskAndroid = true');
      if (android) await androidChecks(browser, file);
      else await plainChecks(browser, file);
      console.log(`  PASS ${android ? 'share sheet through the Android shell, and the save fallback' : 'share saves the file'}: ${path.resolve(file)}`);
    }
  } finally { await browser.close(); }
  console.log('PASS 1.74 checks on ' + args.length + ' page(s).');
})().catch(error => { console.error(error); process.exitCode = 1; });
