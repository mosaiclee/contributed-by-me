// 1.75 checks in a real Chromium page (Playwright): the iOS app page (ios/index.html) and its bridge
// (ios/source/bridge.js). The page is served at its real origin (https://rhythmdesk.invalid/) with a stand-in
// for the app's message handler webkit.messageHandlers.rhythmDesk (ios/app/Sources/EditorViewController.swift:
// postMessage({type: 'share', files: [{name, data}]}) opens the iOS share sheet and replies "shared",
// "cancelled" or "failed"). Checked:
//   - Share Rhythm… (⋯ menu and library card) and Download Rhythm… hand the app one file: its name and, in
//     base64, the same text the web editions share or save; a cancelled sheet does nothing more, a failed one
//     falls back as on the web (Share: saves through the app again and says so; Download: reports failure);
//   - download() (audio export) goes to the app too; other links are left alone;
//   - navigator.canShare / navigator.share accept files only;
//   - rhythmDeskOpenFiles (files opened in RhythmDesk from other apps) opens each score like Import, reports
//     a file that is not a score or could not be read, closes open dialogs, and leaves the last score open;
//   - the iOS help entries replace the Windows/iPhone ones; the page asks the network for nothing.
// Other pages (Windows 11, Android) do not contain the iOS bridge.
// Run:
//   node editor175.e2e.cjs ../../../ios/index.html ../../RhythmDesk.html ../../../android/index.html
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const ORIGIN = 'https://rhythmdesk.invalid/';
const TITLE = 'iOS 测试 ✓';
const IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148';

async function menu(page, where, labelKey) {
  if (where === 'card') {
    await page.evaluate(() => showBrowser());
    await page.locator('.rhythm-card', {hasText: 'iOS 测试'}).first().click({button: 'right'});
  } else {
    await page.evaluate(() => { if (browsing) openDocument(activeId); });
    await page.click('#more');
  }
  const label = await page.evaluate(key => t(key), labelKey);
  await page.locator('#menu button', {hasText: label}).click();
}

const decode = data => Buffer.from(data, 'base64').toString('utf8');

async function iosChecks(browser, file) {
  const html = fs.readFileSync(file, 'utf8');
  const context = await browser.newContext({viewport: {width: 390, height: 844}, hasTouch: true, isMobile: true,
    locale: 'zh-CN', userAgent: IPHONE_UA});
  const requests = [];
  await context.route('**/*', route => {
    const url = route.request().url();
    if (url === ORIGIN) return route.fulfill({contentType: 'text/html; charset=utf-8', body: html});
    requests.push(url);
    return route.abort();
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  const dialogs = [];
  page.on('dialog', dialog => { dialogs.push(dialog.type() + ': ' + dialog.message()); dialog.accept(); });
  await page.addInitScript(() => {
    // WebKit has no folder picker; without this Chromium would take the Windows saving route.
    delete window.showDirectoryPicker;
    delete Window.prototype.showDirectoryPicker;
    // What the app's message handler does, as seen from the page.
    window.hostCalls = [];
    window.hostReply = 'shared';
    window.webkit = {messageHandlers: {rhythmDesk: {postMessage(body) {
      window.hostCalls.push(JSON.parse(JSON.stringify(body)));
      return Promise.resolve(window.hostReply);
    }}}};
  });
  await page.goto(ORIGIN);
  await page.waitForSelector('#rhythmGrid');
  assert.equal(await page.evaluate(() => globalThis.rhythmDeskIOS), true);
  assert.equal(await page.evaluate(() => typeof globalThis.showDirectoryPicker), 'undefined');
  assert.equal(await page.evaluate(() => el.paper.classList.contains('iphone-score')), true, 'iPhone layout');

  // The iOS help entries.
  const guide = await page.evaluate(() => document.body.innerHTML);
  assert(guide.includes('iOS 应用安装后可离线记谱和播放'), 'iOS offline entry');
  assert(guide.includes('The installed iOS app supports offline notation'), 'iOS offline entry, English');
  assert(!guide.includes('双击 RhythmDesk.exe 即可离线记谱'), 'no Windows offline entry');

  // navigator.share takes files only.
  assert.deepEqual(await page.evaluate(() => [
    navigator.canShare({files: [new File(['x'], 'a.json')]}), navigator.canShare({files: []}),
    navigator.canShare({text: 'x'}), navigator.canShare()]), [true, false, false, false]);
  assert.equal(await page.evaluate(() => navigator.share({text: 'x'}).then(() => 'ok', error => error.name)), 'TypeError');

  await page.evaluate(title => { const project = demoProject(); project.title = title; openNewScore(project, ''); }, TITLE);
  await page.waitForFunction(title => doc?.title === title, TITLE);
  const name = await page.evaluate(() => safeFileName(doc.title) + '.rhythm.json');
  assert(name.endsWith('.rhythm.json') && name.includes('iOS'), name);
  const status = () => page.evaluate(() => el.status.textContent);
  const reset = reply => page.evaluate(reply => { window.hostCalls = []; window.hostReply = reply; el.status.textContent = ''; }, reply);
  const calls = () => page.evaluate(() => window.hostCalls);

  // 1. Share Rhythm…, from the ⋯ menu and from a library card: one file to the app, nothing else.
  for (const where of ['more', 'card']) {
    await reset('shared');
    await menu(page, where, 'share.menu');
    await page.waitForFunction(() => window.hostCalls.length === 1);
    const [call] = await calls();
    assert.equal(call.type, 'share');
    assert.equal(call.files.length, 1);
    assert.equal(call.files[0].name, name);
    const shared = JSON.parse(decode(call.files[0].data));
    assert.equal(shared.title, TITLE);
    assert(shared.tracks.every(track => !('preset' in track)), 'the portable file carries no preset links');
    await page.waitForTimeout(200);
    assert.equal((await calls()).length, 1, 'no second file');
    assert.equal(await status(), '', 'no "send the file yourself" message');
  }

  // 2. Download Rhythm…: the saved text, through the share sheet (Save to Files).
  await reset('shared');
  await menu(page, 'more', 'more.download');
  await page.waitForFunction(() => el.status.textContent);
  let [call] = await calls();
  assert.equal(call.files[0].name, name);
  assert.equal(decode(call.files[0].data), await page.evaluate(() => JSON.stringify(doc, null, 2) + '\n'));
  assert.equal(await status(), '已发起下载 ' + name);

  // 3. The sheet is closed without a choice: nothing more happens.
  for (const key of ['share.menu', 'more.download']) {
    await reset('cancelled');
    await menu(page, 'more', key);
    await page.waitForFunction(() => window.hostCalls.length === 1);
    await page.waitForTimeout(300);
    assert.equal((await calls()).length, 1, key + ': no fallback after a cancel');
    assert.equal(await status(), '', key + ': no message after a cancel');
  }

  // 4. The app cannot open the sheet: Share falls back to saving (through the app again) and says so;
  //    Download reports the failure.
  await reset('failed');
  await menu(page, 'more', 'share.menu');
  await page.waitForFunction(() => window.hostCalls.length === 2);
  const [first, second] = await calls();
  assert.equal(second.files[0].name, name);
  assert.equal(decode(second.files[0].data), decode(first.files[0].data), 'the fallback saves the same file');
  // The fallback says to send the file; when the app cannot take it either, the page says saving failed.
  await page.waitForFunction(() => el.status.textContent === '无法生成或保存鼓谱，请重试。');
  await reset('cancelled');
  await page.evaluate(() => { window.hostReply = 'failed'; window.failOnce = true; });
  await page.evaluate(() => {
    const post = window.webkit.messageHandlers.rhythmDesk.postMessage;
    window.webkit.messageHandlers.rhythmDesk.postMessage = body => {
      const reply = post(body);
      if (window.failOnce) { window.failOnce = false; window.hostReply = 'shared'; }
      return reply;
    };
  });
  await menu(page, 'more', 'share.menu');
  await page.waitForFunction(() => window.hostCalls.length === 2);
  await page.waitForTimeout(200);
  assert.equal(await status(), '请将鼓谱文件发给对方，并在 RhythmDesk 中导入。', 'saved by the fallback');
  await reset('failed');
  await menu(page, 'more', 'more.download');
  await page.waitForFunction(() => el.status.textContent === '无法生成或保存鼓谱，请重试。');

  // 5. download() (audio export) goes to the app; failure is reported, a cancel is not; other links work.
  await reset('shared');
  await page.evaluate(() => download(new Blob(['RIFF'], {type: 'audio/wav'}), 'groove.wav'));
  await page.waitForFunction(() => window.hostCalls.length === 1);
  [call] = await calls();
  assert.deepEqual(call.files.map(file => [file.name, decode(file.data)]), [['groove.wav', 'RIFF']]);
  await reset('cancelled');
  await page.evaluate(() => download(new Blob(['RIFF']), 'groove.wav'));
  await page.waitForFunction(() => window.hostCalls.length === 1);
  await page.waitForTimeout(200);
  assert.equal(await status(), '');
  await reset('failed');
  await page.evaluate(() => download(new Blob(['RIFF']), 'groove.wav'));
  await page.waitForFunction(() => el.status.textContent === '导出失败，请缩短时长后重试。');
  await reset('shared');
  await page.evaluate(() => { const a = document.createElement('a'); a.href = '#ios-link-check'; document.body.append(a); a.click(); a.remove(); });
  assert.equal(await page.evaluate(() => location.hash), '#ios-link-check');
  assert.equal((await calls()).length, 0, 'a plain link is not a download');

  // 6. Files opened in RhythmDesk from other apps.
  const before = await page.evaluate(() => documents.size);
  const score = title => page.evaluate(title => { const project = demoProject(); project.title = title; return JSON.stringify(project); }, title);
  await page.evaluate(() => el.infoPanel.showModal());
  const count = await page.evaluate(files => rhythmDeskOpenFiles(files), [
    {name: 'a.rhythm.json', text: await score('收到 一')},
    {name: 'not-a-score.json', text: '{oops'},
    {name: 'locked.rhythm.json'},
    {name: 'b.rhythm.json', text: await score('收到 二')},
  ]);
  assert.equal(count, 4);
  assert.equal(await page.evaluate(() => doc.title), '收到 二', 'the last score stays open');
  assert.equal(await page.evaluate(() => documents.size), before + 2, 'both scores joined the library');
  assert.equal(await page.evaluate(() => el.infoPanel.open), false, 'open dialogs are closed');
  const titles = await page.evaluate(() => [...documents.values()].map(item => (item.draft ?? item.saved)?.title));
  assert(titles.includes('收到 一') && titles.includes('收到 二'), JSON.stringify(titles));

  assert.deepEqual(dialogs, [], 'no browser dialogs');
  assert.deepEqual(requests, [], 'the page asks the network for nothing');
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
}

async function otherChecks(browser, file) {
  const context = await browser.newContext({locale: 'zh-CN'});
  const page = await context.newPage();
  await page.goto('file://' + path.resolve(file));
  await page.waitForSelector('#rhythmGrid');
  assert.deepEqual(await page.evaluate(() => [typeof globalThis.rhythmDeskIOS, typeof globalThis.rhythmDeskOpenFiles]),
    ['undefined', 'undefined']);
  await context.close();
}

(async () => {
  const args = process.argv.slice(2);
  if (!args.length) throw new Error('usage: node editor175.e2e.cjs PAGE.html …');
  const browser = await chromium.launch();
  try {
    for (const file of args) {
      const ios = fs.readFileSync(file, 'utf8').includes('globalThis.rhythmDeskIOS = true');
      if (ios) await iosChecks(browser, file);
      else await otherChecks(browser, file);
      console.log(`  PASS ${ios ? 'iOS bridge: share sheet, saving, received files' : 'no iOS bridge'}: ${path.resolve(file)}`);
    }
  } finally { await browser.close(); }
  console.log('PASS 1.75 checks on ' + args.length + ' page(s).');
})().catch(error => { console.error(error); process.exitCode = 1; });
