// 1.72 editor checks in a real Chromium page (Playwright): the tempo dialog keeps above the on-screen keyboard.
// - Touching the BPM box on a phone moves the dialog to the top of the screen (the tap still focuses the box);
//   it fits above a keyboard of usual size, or inside the visible area when the browser reports a smaller one
//   (a shorter page or a zoomed view), scrolls to keep the BPM row in sight when the room is short, follows
//   a turn of the screen, and stays up when the keyboard goes away. Done and Enter still save.
// - With a mouse nothing moves.
// Run once per built page:
//   node editor172.e2e.cjs ../../RhythmDesk.html [ANDROID_ASSETS/index.html]
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

const GAP = 8, PORTRAIT = 0.45, LANDSCAPE = 0.6;

async function open(browser, file, options) {
  const context = await browser.newContext({...options, locale: 'zh-CN'});
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.goto('file://' + path.resolve(file));
  await page.waitForSelector('#rhythmGrid');
  await page.evaluate(() => { const score = demoProject(); score.bpm = 120; openNewScore(score, ''); });
  await page.waitForSelector('.staff');
  return {context, page, errors};
}

// Dialog box, its BPM row, what the dialog shows of that row, and where the focus is.
const geometry = page => page.evaluate(() => {
  const dialog = document.querySelector('dialog.tempo-editor');
  if (!dialog) return null;
  const box = dialog.getBoundingClientRect(), row = dialog.querySelector('.tempo-controls').getBoundingClientRect();
  return {top: box.top, bottom: box.bottom, left: box.left, width: box.width, height: box.height,
    shownBottom: box.top + dialog.clientHeight, rowTop: row.top, rowBottom: row.bottom,
    maxHeight: dialog.style.maxHeight, position: dialog.style.position,
    focused: document.activeElement === dialog.querySelector('input[type=number]')};
});
const near = (a, b, label) => assert(Math.abs(a - b) <= 1, `${label}: ${a} vs ${b}`);
const rowInSight = (box, label) => {
  assert(box.rowTop >= box.top - 0.5, `${label}: BPM row top inside the dialog (${box.rowTop} < ${box.top})`);
  assert(box.rowBottom <= box.shownBottom + 0.5, `${label}: BPM row bottom inside the dialog (${box.rowBottom} > ${box.shownBottom})`);
};
const measureRatio = page => page.evaluate(() => doc.tracks[0].measures?.[0]?.tempoRatios ?? null);

async function checks(browser, file) {
  // Mouse: the dialog stays where it opened.
  {
    const {context, page, errors} = await open(browser, file, {viewport: {width: 1280, height: 800}});
    await page.evaluate(() => openTempoEditor(doc.tracks[0], 0));
    const before = await geometry(page);
    const input = page.locator('dialog.tempo-editor input[type=number]');
    await input.click();
    await page.waitForTimeout(100);
    const after = await geometry(page);
    assert(after.focused, 'mouse: the box is focused');
    assert.equal(after.position, '', 'mouse: the dialog is not moved');
    near(after.top, before.top, 'mouse: top unchanged');
    await input.fill('150');
    await input.press('Enter');
    assert.equal(await geometry(page), null, 'mouse: Enter closes the dialog');
    assert.deepEqual(await measureRatio(page), [1.25, 1.25, 1.25, 1.25], 'mouse: Enter saves');
    assert.deepEqual(errors, []);
    await context.close();
  }

  // Phone held upright: the opened dialog reaches into the keyboard's part of the screen; a touch lifts it.
  {
    const width = 412, height = 860;
    const {context, page, errors} = await open(browser, file, {viewport: {width, height}, hasTouch: true, isMobile: true});
    await page.evaluate(() => openTempoEditor(doc.tracks[0], 0));
    const before = await geometry(page);
    const keyboardTop = height * (1 - PORTRAIT);
    assert(before.bottom > keyboardTop, `portrait: the centred dialog reaches under a keyboard (${before.bottom} ≤ ${keyboardTop})`);
    const input = page.locator('dialog.tempo-editor input[type=number]');
    await input.tap();
    await page.waitForTimeout(100);
    let box = await geometry(page);
    assert(box.focused, 'portrait: the tap still focuses the box');
    near(box.top, GAP, 'portrait: lifted to the top');
    near(box.left, (width - box.width) / 2, 'portrait: centred');
    near(box.height, before.height, 'portrait: full height kept');
    assert(box.bottom <= keyboardTop - GAP + 0.5, `portrait: clear of the keyboard (${box.bottom})`);
    assert.equal(box.maxHeight, Math.floor(keyboardTop - 2 * GAP) + 'px');
    // A keyboard the page is told about: the page gets shorter, the dialog fits what is left.
    await page.setViewportSize({width, height: 430});
    await page.waitForTimeout(100);
    box = await geometry(page);
    near(box.top, GAP, 'shorter page: still at the top');
    assert(box.bottom <= 430 - GAP + 0.5, 'shorter page: inside the visible part');
    await page.setViewportSize({width, height: 200});
    await page.waitForTimeout(100);
    box = await geometry(page);
    assert.equal(box.maxHeight, 200 - 2 * GAP + 'px', 'short page: dialog shortened');
    assert(box.bottom <= 200 - GAP + 0.5, 'short page: inside the visible part');
    rowInSight(box, 'short page');
    // The keyboard goes away: the dialog does not move back under the finger.
    await page.setViewportSize({width, height});
    await page.waitForTimeout(100);
    box = await geometry(page);
    near(box.top, GAP, 'keyboard closed: the dialog stays at the top');
    // Touching the box again keeps it up; Done saves.
    await input.tap();
    await page.waitForTimeout(100);
    near((await geometry(page)).top, GAP, 'second touch: still at the top');
    await input.fill('180.125');
    await page.locator('dialog.tempo-editor .tempo-confirm').tap();
    assert.equal(await geometry(page), null, 'portrait: Done closes the dialog');
    const ratios = await measureRatio(page);
    assert(ratios.every(value => value === 180.125 / 120), 'portrait: Done saves the typed tempo');
    // After closing, page changes reach no stale dialog; a new dialog opens centred again.
    await page.setViewportSize({width, height: 700});
    await page.evaluate(() => openTempoEditor());
    box = await geometry(page);
    assert.equal(box.position, '', 'a new dialog opens in its usual place');
    // The score tempo dialog lifts the same way.
    await page.locator('dialog.tempo-editor input[type=number]').tap();
    await page.waitForTimeout(100);
    near((await geometry(page)).top, GAP, 'score tempo dialog: lifted');
    await page.locator('dialog.tempo-editor .tempo-cancel').tap();
    assert.deepEqual(errors, []);
    await context.close();
  }

  // Phone on its side: a short dialog that scrolls with the BPM row in sight; a turn while lifted refits it.
  for (const turn of [false, true]) {
    const width = 860, height = 360;
    const options = turn ? {viewport: {width: height + 52, height: width}} : {viewport: {width, height}};
    const {context, page, errors} = await open(browser, file, {...options, hasTouch: true, isMobile: true});
    await page.evaluate(() => openTempoEditor(doc.tracks[0], 0));
    const input = page.locator('dialog.tempo-editor input[type=number]');
    await input.tap();
    await page.waitForTimeout(100);
    if (turn) {
      await page.setViewportSize({width, height});
      await page.waitForTimeout(100);
    }
    const box = await geometry(page);
    const label = turn ? 'turned' : 'landscape';
    const room = Math.floor(height * (1 - LANDSCAPE) - 2 * GAP);
    assert.equal(box.maxHeight, room + 'px', `${label}: shortened to the room above the keyboard`);
    near(box.top, GAP, `${label}: at the top`);
    near(box.left, (width - box.width) / 2, `${label}: centred`);
    assert(box.bottom <= height * (1 - LANDSCAPE) - GAP + 0.5, `${label}: clear of the keyboard`);
    rowInSight(box, label);
    assert(box.focused, `${label}: the box keeps the focus`);
    await input.fill('96');
    await input.press('Enter');
    assert.equal(await geometry(page), null, `${label}: Enter closes the dialog`);
    assert.deepEqual(await measureRatio(page), [0.8, 0.8, 0.8, 0.8], `${label}: Enter saves`);
    assert.deepEqual(errors, []);
    await context.close();
  }

  // A view the browser reports as smaller (here: zoomed in): the dialog fits inside it.
  {
    const {context, page, errors} = await open(browser, file, {viewport: {width: 412, height: 860}, hasTouch: true, isMobile: true});
    await page.evaluate(() => openTempoEditor(doc.tracks[0], 0));
    await page.locator('dialog.tempo-editor input[type=number]').tap();
    await page.waitForTimeout(100);
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setPageScaleFactor', {pageScaleFactor: 2});
    await page.waitForTimeout(300);
    const view = await page.evaluate(() => ({top: visualViewport.offsetTop, height: visualViewport.height}));
    assert(view.height < 860 * 0.85, 'zoomed: the visible part is smaller');
    const box = await geometry(page);
    assert.equal(box.maxHeight, Math.floor(view.height - 2 * GAP) + 'px', 'zoomed: fits the visible part');
    near(box.top, view.top + GAP, 'zoomed: at the top of the visible part');
    assert.deepEqual(errors, []);
    await context.close();
  }
}

(async () => {
  const pages = process.argv.slice(2);
  if (!pages.length) throw new Error('usage: node editor172.e2e.cjs PAGE.html [PAGE.html …]');
  const browser = await chromium.launch();
  try {
    for (const file of pages) {
      await checks(browser, file);
      console.log('  PASS keyboard: tempo dialog lifted above the keyboard on touch, unchanged with a mouse — ' + path.resolve(file));
    }
  } finally { await browser.close(); }
  console.log('PASS 1.72 editor checks on ' + pages.length + ' page(s).');
})().catch(error => { console.error(error); process.exitCode = 1; });
