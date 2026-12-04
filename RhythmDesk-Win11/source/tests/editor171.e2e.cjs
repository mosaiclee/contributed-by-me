// 1.71 editor checks in a real Chromium page (Playwright):
// - a local tempo set by hand locks its ratio to the score tempo; score and other edits follow it exactly,
//   confirming the shown value changes nothing, and adjusting it again locks a new ratio;
// - the ±0.001 buttons (hold to repeat) and the decimals slider, in the Swing panel and the tempo dialogs;
// - the 8/8 and 12/8 meter buttons, and all twelve meter buttons on one row at every screen size.
// Run once per built page:
//   node editor171.e2e.cjs ../../RhythmDesk.html [ANDROID_ASSETS/index.html]
const assert = require('node:assert/strict');
const path = require('node:path');
const {chromium} = require('playwright');

const round = value => Number(value.toFixed(3));
// Every group of a measure holds exactly this ratio.
const allAre = (ratios, ratio) => Array.isArray(ratios) && ratios.length > 0 && ratios.every(value => value === ratio);

async function tempoChecks(page, touch) {
  const cdp = touch ? await page.context().newCDPSession(page) : null;
  const hold = async (locator, ms) => {
    const box = await locator.boundingBox();
    const x = box.x + box.width / 2, y = box.y + box.height / 2;
    if (touch) {
      await cdp.send('Input.dispatchTouchEvent', {type: 'touchStart', touchPoints: [{x, y}]});
      await page.waitForTimeout(ms);
      await cdp.send('Input.dispatchTouchEvent', {type: 'touchEnd', touchPoints: []});
    } else {
      await page.mouse.move(x, y); await page.mouse.down();
      await page.waitForTimeout(ms);
      await page.mouse.up();
    }
  };
  const tap = locator => hold(locator, 30);
  await page.evaluate(() => { const score = demoProject(); score.bpm = 120; openNewScore(score, ''); });
  await page.waitForSelector('.staff');
  const state = () => page.evaluate(() => ({bpm: doc.bpm, undo: undoStack.length, version: doc.version,
    track: doc.tracks[0].tempoRatio, measures: (doc.tracks[0].measures ?? []).map(measure => measure.tempoRatios ?? null)}));
  const readout = (bar, group = 0) => page.evaluate(([bar, group]) => {
    const track = doc.tracks[0];
    return roundedTempo(effectiveTempo(doc, track, trackGrid(doc, track).measures[bar], group));
  }, [bar, group]);
  const dialog = page.locator('dialog.tempo-editor');
  const openMeasure = bar => page.evaluate(bar => openTempoEditor(doc.tracks[0], bar), bar);

  // Lock measure 1 at 180.125 with the score at 120.
  await openMeasure(0);
  await dialog.locator('input[type=number]').fill('180.125');
  await dialog.locator('.tempo-confirm').click();
  const locked = 180.125 / 120;
  assert(allAre((await state()).measures[0], locked), 'the typed tempo locks ratio 180.125 / 120');

  // Score changes of every kind: −/+, the fine buttons and slider, the main slider, the dialog.
  await page.click('#swing');
  await page.waitForTimeout(250);
  const fine = page.locator('.swing-tempo .tempo-fine');
  const plus = fine.locator('.tempo-fine-step').nth(1), minus = fine.locator('.tempo-fine-step').nth(0);
  assert.equal(await plus.textContent(), '+0.001');
  assert.equal(await minus.textContent(), '−0.001');
  assert.match(await plus.getAttribute('aria-label'), /0\.001/);
  let before = await state();
  await tap(plus);
  assert.equal((await state()).bpm, 120.001, '+0.001 adds a thousandth');
  assert.equal((await state()).undo, before.undo + 1, 'one tap = one undo step');
  assert.equal(await page.textContent('#swingBpmLabel'), '120.001 BPM');
  assert.equal(await fine.locator('output').textContent(), '.001');
  assert.equal(await page.evaluate(() => el.swingBpm.value), '120', 'the main slider shows the whole BPM');
  await tap(minus); await tap(minus);
  assert.equal((await state()).bpm, 119.999);
  // Hold: repeats after 0.4 s, every 60 ms; the whole hold is one undo step.
  before = await state();
  await hold(plus, 1000);
  const held = await state();
  const steps = Math.round((held.bpm - before.bpm) * 1000);
  assert(steps >= 6 && steps <= 14, `a 1 s hold repeats (${steps} steps)`);
  assert.equal(held.undo, before.undo + 1, 'a hold is one undo step');
  await page.waitForTimeout(300);
  assert.equal((await state()).bpm, held.bpm, 'repeating stops on release');
  // Keyboard: Enter on the focused button = one step.
  await plus.focus();
  await page.keyboard.press('Enter');
  assert.equal(round((await state()).bpm - held.bpm), .001, 'Enter steps once');
  // The decimals slider sets .000–.999 and keeps the whole BPM.
  const fineRange = fine.locator('input[type=range]');
  await fineRange.fill('457');
  assert.equal((await state()).bpm, 120.457, 'the slider sets the decimals');
  assert.equal(await fine.locator('output').textContent(), '.457');
  await fineRange.fill('999');
  assert.equal((await state()).bpm, 120.999);
  // The main slider moves whole BPM and keeps the decimals.
  await page.locator('#swingBpm').fill('200');
  assert.equal((await state()).bpm, 200.999, 'the whole-BPM slider keeps .999');
  assert.equal(await fineRange.inputValue(), '999');
  await page.locator('#swingBpm').fill('360');
  assert.equal((await state()).bpm, 360, 'clamped at 360');
  await page.locator('#swingBpm').fill('97');
  assert.equal((await state()).bpm, 97);
  await tap(page.locator('#tempoPlus'));
  await fineRange.fill('300');
  assert.equal((await state()).bpm, 98.3);
  // The locked measure followed every change exactly; the inheriting measure 2 followed the track.
  assert(allAre((await state()).measures[0], locked), 'the locked ratio never changed');
  assert.equal(await readout(0), round(98.3 * locked));
  assert.equal(await readout(1), 98.3);
  // Undo returns through the steps; the locked ratio is still the same.
  for (let i = 0; i < 4; i++) await page.evaluate(() => historyMove(undoStack, redoStack));
  assert(allAre((await state()).measures[0], locked));
  await page.evaluate(() => { el.swingPanel.close(); setScoreTempo(120); });
  assert.equal(await readout(0), 180.125, 'back at 120 the measure reads 180.125 again');

  // Confirming the shown value is not an adjustment: nothing is written, nothing is recorded.
  before = await state();
  await openMeasure(1);
  assert.equal(await dialog.locator('input[type=number]').inputValue(), '120');
  await dialog.locator('.tempo-confirm').click();
  await openMeasure(0);
  assert.equal(await dialog.locator('input[type=number]').inputValue(), '180.125');
  await dialog.locator('.tempo-confirm').click();
  assert.deepEqual(await state(), before, 'Done without a change changes nothing');
  // The inheriting measure follows a track tempo; the locked one keeps its own ratio.
  await page.evaluate(() => openTempoEditor(doc.tracks[0]));
  await dialog.locator('input[type=number]').fill('90');
  await dialog.locator('.tempo-confirm').click();
  assert.equal(await readout(1), 90, 'measure 2 follows the track');
  assert.equal(await readout(0), 180.125, 'measure 1 keeps its lock');
  await page.evaluate(() => setScoreTempo(240));
  assert.deepEqual([await readout(0), await readout(1)], [360.25, 180]);

  // Fine controls in a dialog: they edit the box; Done saves and locks the new ratio.
  await openMeasure(0);
  const box = dialog.locator('input[type=number]');
  assert.equal(await box.inputValue(), '360.25');
  const dialogFine = dialog.locator('.tempo-fine');
  await tap(dialogFine.locator('.tempo-fine-step').nth(1));
  await tap(dialogFine.locator('.tempo-fine-step').nth(1));
  await tap(dialogFine.locator('.tempo-fine-step').nth(0));
  assert.equal(await box.inputValue(), '360.251');
  assert.equal(await dialogFine.locator('output').textContent(), '.251');
  await dialogFine.locator('input[type=range]').fill('875');
  assert.equal(await box.inputValue(), '360.875');
  await box.fill('361.5');
  await box.dispatchEvent('input');
  assert.equal(await dialogFine.locator('output').textContent(), '.500', 'typing updates the fine row');
  assert.equal((await state()).measures[0][0], locked, 'nothing is saved before Done');
  await dialog.locator('.tempo-confirm').click();
  const relocked = 361.5 / 240;
  assert(allAre((await state()).measures[0], relocked), 'a new adjustment locks a new ratio');
  for (const bpm of [37.777, 359.999, 120, 240]) {
    await page.evaluate(bpm => setScoreTempo(bpm), bpm);
    assert.equal(await readout(0), round(bpm * relocked));
  }
  assert.equal(await readout(0), 361.5);
  // Groups: each group keeps its own lock.
  await page.evaluate(() => openTempoEditor(doc.tracks[0], 0, 1));
  await box.fill('300.003');
  await dialog.locator('.tempo-confirm').click();
  await page.evaluate(() => setScoreTempo(100));
  assert.deepEqual([await readout(0, 0), await readout(0, 1)], [round(100 * relocked), round(100 * 300.003 / 240)]);
  await page.evaluate(() => setScoreTempo(240));
  assert.deepEqual([await readout(0, 0), await readout(0, 1)], [361.5, 300.003]);
  console.log(`  PASS ${touch ? 'touch' : 'mouse'}: ratio lock, ±0.001 taps and holds (${steps} repeats/s), decimals slider, whole-BPM slider, dialogs.`);
}

async function meterChecks(page) {
  await page.evaluate(() => { openNewScore(makeProject(4, 1, '4/4'), ''); });
  await page.waitForSelector('.staff');
  const meters = await page.locator('.meter-picker button').evaluateAll(nodes => nodes.map(node => node.dataset.meter));
  assert.deepEqual(meters, ['4/4', '5/8', '6/8', '7/8', '8/8', '9/8', '11/8', '12/8', '13/8', '17/8', '19/8', '23/8']);
  for (const [meter, beats, version] of [['8/8', [8, 8], 12], ['12/8', [3, 3, 3, 3], 12], ['6/8', [3, 3], 3]]) {
    await page.click(`.meter-picker button[data-meter="${meter}"]`);
    const result = await page.evaluate(() => ({meter: doc.meter, beats: doc.beats, version: doc.version,
      stems: document.querySelectorAll('.staff')[0].querySelectorAll('.slot').length,
      pressed: document.querySelector('.meter-picker [aria-pressed="true"]').dataset.meter,
      read: readProject(JSON.parse(JSON.stringify(doc))).meter}));
    assert.deepEqual(result, {meter, beats, version, stems: beats.reduce((a, b) => a + b), pressed: meter, read: meter});
  }
  // 12/8 swing follows the compound-swing switch like 6/8 and 9/8.
  assert.match(await page.textContent('#compoundSwing + span'), /12\/8/);
  // Group meter menu and multi-group meter lists include them too.
  assert.deepEqual(await page.evaluate(() => Object.keys(TIME_SIGNATURES)), await page.locator('.meter-picker button').evaluateAll(n => n.map(b => b.dataset.meter)));
}

async function rowCheck(page) {
  return page.evaluate(() => {
    const picker = document.querySelector('.meter-picker');
    const buttons = [...picker.querySelectorAll('button')];
    const boxes = buttons.map(button => button.getBoundingClientRect());
    const tops = new Set(boxes.map(box => Math.round(box.top)));
    const spill = buttons.filter(button => {
      const box = button.getBoundingClientRect();
      return [...button.querySelectorAll('.meter-numerator, .meter-denominator')].some(node => {
        const part = node.getBoundingClientRect();
        return part.left < box.left || part.right > box.right || part.top < box.top || part.bottom > box.bottom;
      });
    }).map(button => button.dataset.meter);
    const size = parseFloat(getComputedStyle(buttons[0].querySelector('.meter-label')).fontSize);
    return {rows: tops.size, count: buttons.length, spill, size, width: boxes[0].width,
      inside: boxes.every(box => box.left >= 0 && box.right <= innerWidth)};
  });
}

(async () => {
  const pages = process.argv.slice(2);
  if (!pages.length) throw Error('Usage: node editor171.e2e.cjs PAGE.html [PAGE.html ...]');
  const browser = await chromium.launch();
  try {
    for (const file of pages) {
      console.log('Page ' + path.resolve(file));
      for (const [touch, options] of [[false, {viewport: {width: 1280, height: 800}}],
        [true, {viewport: {width: 390, height: 780}, hasTouch: true, isMobile: true, deviceScaleFactor: 1}]]) {
        const context = await browser.newContext({...options, locale: 'zh-CN'});
        const page = await context.newPage();
        const errors = [];
        page.on('pageerror', error => errors.push(error.message));
        await page.goto('file://' + path.resolve(file));
        await page.waitForSelector('#rhythmGrid');
        await tempoChecks(page, touch);
        await meterChecks(page);
        assert.deepEqual(errors, [], 'no page errors');
        await context.close();
      }
      // One row of twelve meter buttons at every size, portrait and landscape; labels stay inside.
      const sizes = [];
      for (const [width, height] of [[300, 640], [320, 640], [360, 740], [390, 780], [430, 932], [600, 900], [768, 1024],
        [1024, 768], [1280, 800], [1920, 1080], [568, 320], [667, 375], [844, 390], [932, 430]]) {
        const mobile = width < 1000;
        const context = await browser.newContext({viewport: {width, height}, hasTouch: mobile, isMobile: mobile, locale: 'zh-CN'});
        const page = await context.newPage();
        await page.goto('file://' + path.resolve(file));
        await page.waitForSelector('#rhythmGrid');
        await page.evaluate(() => { openNewScore(demoProject(), ''); });
        await page.waitForSelector('.staff');
        const row = await rowCheck(page);
        assert.equal(row.count, 12);
        assert.equal(row.rows, 1, `one row at ${width}×${height}`);
        assert.deepEqual(row.spill, [], `labels inside their buttons at ${width}×${height}`);
        assert(row.inside, `buttons on screen at ${width}×${height}`);
        assert(row.size >= 7.5, `label still readable at ${width}×${height} (${row.size}px)`);
        sizes.push(`${width}×${height}: ${row.width.toFixed(0)} px / ${row.size.toFixed(1)} px`);
        await context.close();
      }
      console.log('  PASS meters: 8/8 and 12/8 buttons create v12 scores; twelve buttons on one row at ' + sizes.join(', '));
    }
  } finally { await browser.close(); }
  console.log('PASS 1.71 editor checks on ' + pages.length + ' page(s).');
})().catch(error => { console.error(error); process.exitCode = 1; });
