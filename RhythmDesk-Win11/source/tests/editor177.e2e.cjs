// 1.77 checks in a real Chromium page (Playwright): two neighbouring tracks locked to break lines together
// ("synchronized line breaks"). Each page is served at its real origin (https://rhythmdesk.invalid/).
// Checked on every page:
//   - the track ⋯ menu offers Sync Line Breaks with the track above / below (only for neighbours that exist;
//     disabled when that neighbour is already linked); linking copies line breaks from the track whose menu
//     was used (or takes the partner's when it has none), says so, and is undone and redone in one step;
//   - linked tracks share one box: below both headers their lines alternate (upper 1, lower 1, upper 2, …),
//     each line shows the track name and a brace; the matching lines sit right next to each other;
//   - a line break added or removed on either track (barline menu) applies to both, with the linked labels and
//     notices; inserting or deleting a measure in one track only moves the other's line breaks with it; the
//     extra measures of a longer track keep their own line breaks; Clear Line Breaks clears both;
//   - a linked pair moves up and down as one block (also joined with a Bell/Drum pair); a duplicated track is
//     not linked and goes below the pair; removing one track ends the link; adding a measure with ＋ keeps the
//     pair's layout; Stop Syncing keeps both tracks' line breaks;
//   - links survive saving and reopening (page reload) and score files; stale, one-sided or non-neighbouring
//     links in a file are dropped and the upper track's line breaks win; files without links open unchanged;
//   - the JPG/PDF export geometry keeps the alternating lines with the track names (shortened with … when too
//     long) and the titles at the score's left edge;
//   - English labels; playback runs over linked lines; the help text describes the feature; no network
//     requests and no page errors.
// 1.78 stores line groups (track.lineGroup) instead of pairs (track.lineLink) and lets a linked track link with
// a neighbour outside its group: the checks read a track's partner from its group and expect those menu items.
// Run:
//   node editor177.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html [iPhone offline .html]
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {chromium} = require('playwright');

const ORIGIN = 'https://rhythmdesk.invalid/';
const IPHONE_UA = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_5 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Mobile/15E148';

function kindOf(html) {
  if (html.includes('globalThis.rhythmDeskOpenFiles')) return 'ios';
  if (html.includes("const INBOX = 'rhythmdesk-inbox'")) return 'android';
  return 'web';
}

const state = page => page.evaluate(() => Object.fromEntries(doc.tracks.map(track =>
  [track.name, {link: lineGroupOf(doc, track)?.filter(item => item !== track).map(item => item.name).join('+') ?? null, breaks: trackLineBreaks(doc, track),
    bars: trackBars(doc, track)}])));
const order = page => page.evaluate(() => doc.tracks.map(track => track.name));
const notice = page => page.evaluate(() => el.status.textContent);

async function trackMenu(page, name) {
  await page.evaluate(() => closePopups());
  const id = await page.evaluate(name => doc.tracks.find(track => track.name === name).id, name);
  // Scroll first and let the scroll settle: scrolling the score closes open menus.
  const button = page.locator(`.staff[data-track-id="${id}"] .staff-head button.icon`);
  await button.scrollIntoViewIfNeeded();
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
  await button.click();
  assert(await page.evaluate(() => !el.menu.hidden), 'track menu opens for ' + name);
  return (await page.locator('#menu button').allTextContents()).map(text => text.trim());
}

async function barlineMenu(page, name, bar) {
  await page.evaluate(({name, bar}) => {
    closePopups();
    const track = doc.tracks.find(item => item.name === name);
    const anchor = rows.get(track.id).row.querySelector(`.barline[data-bar-boundary="${bar}"]:not(.line-end)`);
    openTrackBoundary(track, bar, anchor);
  }, {name, bar});
  return (await page.locator('#menu button').allTextContents()).map(text => text.trim());
}

async function choose(page, label) {
  const item = page.locator('#menu button', {hasText: label});
  assert.equal(await item.count(), 1, 'menu item ' + label);
  assert.equal(await item.isDisabled(), false, label + ' is enabled');
  await item.click();
}

async function isDisabled(page, label) {
  const item = page.locator('#menu button', {hasText: label});
  assert.equal(await item.count(), 1, 'menu item ' + label);
  return item.isDisabled();
}

// Lines of one line-link box from top to bottom: [track name, line index] plus geometry.
const linkedLines = (page, name) => page.evaluate(name => {
  const track = doc.tracks.find(item => item.name === name);
  const box = rows.get(track.id).row.parentElement;
  if (!box.classList.contains('staff-link')) return null;
  const heads = [...box.querySelectorAll('.staff-head')].map(head => head.getBoundingClientRect());
  const lines = [...box.querySelectorAll('.staff-line')].map(line => {
    const rect = line.getBoundingClientRect();
    const id = line.closest('.staff').dataset.trackId;
    return {name: doc.tracks.find(item => item.id === id).name, top: rect.top, bottom: rect.bottom,
      tag: line.querySelector('.line-tag')?.textContent, title: line.querySelector('.line-tag')?.title,
      brace: Boolean(line.querySelector('.line-brace')), first: line.querySelector('.measure-marker')?.textContent};
  }).sort((a, b) => a.top - b.top);
  const sections = [...box.children].map(node => [node.dataset.trackId, getComputedStyle(node).display]);
  return {heads, lines, sections, headsAbove: heads.every(head => head.bottom <= lines[0].top + 1)};
}, name);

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
  const errors = [];
  const page = await context.newPage();
  page.on('pageerror', error => errors.push(error.message));
  page.on('dialog', dialog => { errors.push('unexpected dialog: ' + dialog.message()); dialog.dismiss(); });
  await page.goto(ORIGIN);
  await page.waitForSelector('#rhythmGrid');

  // Help text.
  const body = await page.evaluate(() => document.body.innerHTML);
  assert(body.includes('<dt>同步换行（多轨交替排列）</dt>') && body.includes('<dt>Synchronized line breaks (alternating lines)</dt>'), 'guide entry');
  assert(body.includes('配对轨道和同步换行的轨道作为一组移动') && body.includes('同步换行的轨道同样交替排列并标注轨道名'), 'guide mentions moving and export');

  // The demo score with 8 measures in every track: Break, Shekere, Djembe 1, Djembe 2, Kenkeni Bell, Kenkeni,
  // Sangba Bell, Sangba, Dununba Bell, Dununba.
  await page.evaluate(() => {
    openNewScore(demoProject(), '');
    change(() => { for (let i = 0; i < 6; i++) insertBar(doc, doc.bars - 1, true); }, true);
    closePopups();
  });
  const names = await order(page);
  assert.deepEqual(names, ['Break', 'Shekere', 'Djembe 1', 'Djembe 2', 'Kenkeni Bell', 'Kenkeni', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba']);
  assert.equal((await state(page)).Dununba.bars, 8);

  // 1. Menu items: only existing neighbours.
  let items = await trackMenu(page, 'Break');
  assert(items.includes('与下方「Shekere」同步换行') && !items.some(item => item.startsWith('与上方')), 'first track: below only');
  items = await trackMenu(page, 'Dununba');
  assert(items.includes('与上方「Dununba Bell」同步换行') && !items.some(item => item.startsWith('与下方')), 'last track: above only');
  items = await trackMenu(page, 'Dununba Bell');
  assert(items.includes('与上方「Sangba」同步换行') && items.includes('与下方「Dununba」同步换行'));
  assert(items.includes('清除本音轨换行') && !items.includes('清除两轨换行'));

  // 2. Link Dununba Bell (no line breaks) with Dununba (breaks at measures 3 and 6): the Bell takes them.
  await page.evaluate(() => { closePopups(); const drum = doc.tracks.find(track => track.name === 'Dununba'); toggleTrackBreakAt(drum, 2); toggleTrackBreakAt(drum, 5); });
  await trackMenu(page, 'Dununba Bell');
  await choose(page, '与下方「Dununba」同步换行');
  let s = await state(page);
  assert.equal(s['Dununba Bell'].link, 'Dununba');
  assert.equal(s.Dununba.link, 'Dununba Bell');
  assert.deepEqual(s['Dununba Bell'].breaks, [2, 5], 'the track without breaks takes its partner’s');
  assert.deepEqual(s.Dununba.breaks, [2, 5]);
  assert.equal(await notice(page), '「Dununba Bell」与「Dununba」已同步换行：两轨的行上下交替排列，换行位置保持一致，导出谱面相同。');
  let layout = await linkedLines(page, 'Dununba');
  assert(layout, 'linked tracks share one box');
  assert.equal(layout.sections.length, 2);
  assert(layout.sections.every(([, display]) => display === 'contents'));
  assert(layout.headsAbove, 'both headers above the lines');
  assert.deepEqual(layout.lines.map(line => line.name),
    ['Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba'], 'lines alternate');
  assert.deepEqual(layout.lines.map(line => line.tag), layout.lines.map(line => line.name), 'each line shows its track name');
  assert.deepEqual(layout.lines.map(line => line.title), layout.lines.map(line => line.name));
  assert(layout.lines.every(line => line.brace), 'each line has a brace');
  assert.deepEqual(layout.lines.map(line => line.first), ['1', '1', '3', '3', '6', '6'], 'pairs show the same measures');
  for (let i = 0; i < 6; i += 2) {
    assert(Math.abs(layout.lines[i + 1].top - layout.lines[i].bottom) < 1.5, 'matching lines sit next to each other');
  }
  assert(layout.lines[2].top - layout.lines[1].bottom > 3, 'a gap separates line pairs');
  // Undo and redo in one step each.
  await page.evaluate(() => el.undo.click());
  s = await state(page);
  assert.equal(s['Dununba Bell'].link, null);
  assert.deepEqual(s['Dununba Bell'].breaks, []);
  assert.equal(await page.locator('.staff-link').count(), 0);
  await page.evaluate(() => el.redo.click());
  s = await state(page);
  assert.equal(s['Dununba Bell'].link, 'Dununba');
  assert.deepEqual(s['Dununba Bell'].breaks, [2, 5]);
  assert.equal(await page.locator('.staff-link').count(), 1);
  items = await trackMenu(page, 'Dununba Bell');
  assert(items.includes('清除两轨换行') && items.includes('取消与「Dununba」同步换行'));
  assert.deepEqual(items.filter(item => item.includes('同步换行') && item.startsWith('与')), ['与上方「Sangba」同步换行'],
    'a linked track only offers its neighbour outside the pair (1.78)');
  items = await trackMenu(page, 'Sangba');
  assert.equal(await isDisabled(page, '与下方「Dununba Bell」同步换行'), false, 'a linked neighbour can be linked: its group joins (1.78)');
  await page.evaluate(() => closePopups());
  console.log(`  PASS linking (${kind}): menu, line breaks taken over, alternating lines, undo/redo`);

  // 3. Line breaks follow on both tracks.
  items = await barlineMenu(page, 'Dununba Bell', 4);
  assert(items.includes('在此换行（与「Dununba」同步，只改显示）'));
  await choose(page, '在此换行（与「Dununba」同步，只改显示）');
  s = await state(page);
  assert.deepEqual(s['Dununba Bell'].breaks, [2, 4, 5]);
  assert.deepEqual(s.Dununba.breaks, [2, 4, 5], 'a break added on the upper track reaches the lower one');
  assert.equal(await notice(page), '「Dununba Bell」与「Dununba」从第 5 小节起同步换行，只改变显示，播放不受影响。');
  items = await barlineMenu(page, 'Dununba', 2);
  assert(items.includes('取消换行（与「Dununba Bell」同步）'));
  await choose(page, '取消换行（与「Dununba Bell」同步）');
  s = await state(page);
  assert.deepEqual(s['Dununba Bell'].breaks, [4, 5], 'a break removed on the lower track leaves the upper one');
  assert.deepEqual(s.Dununba.breaks, [4, 5]);
  assert.equal(await notice(page), '已取消「Dununba」与「Dununba Bell」第 3 小节前的换行。');
  // A measure inserted into the lower track only: both tracks' breaks move with it.
  await page.evaluate(() => { closePopups(); insertTrackMeasureAt(doc.tracks.find(track => track.name === 'Dununba'), 0); });
  s = await state(page);
  assert.equal(s.Dununba.bars, 9);
  assert.equal(s['Dununba Bell'].bars, 8);
  assert.deepEqual(s.Dununba.breaks, [5, 6]);
  assert.deepEqual(s['Dununba Bell'].breaks, [5, 6], 'the upper track follows a measure inserted below');
  // The longer track keeps a break of its own after the shorter track's last measure.
  await barlineMenu(page, 'Dununba', 8);
  await choose(page, '在此换行（与「Dununba Bell」同步，只改显示）');
  s = await state(page);
  assert.deepEqual(s.Dununba.breaks, [5, 6, 8]);
  assert.deepEqual(s['Dununba Bell'].breaks, [5, 6]);
  assert.equal(await notice(page), '「Dununba」从第 9 小节起换行，只改变显示，播放不受影响。');
  // A measure deleted from the upper track only: the lower track follows and keeps its own extra break.
  await page.evaluate(() => { closePopups(); const track = doc.tracks.find(item => item.name === 'Dununba Bell'); change(() => deleteTrackBar(doc, track, 0), true); });
  s = await state(page);
  assert.equal(s['Dununba Bell'].bars, 7);
  assert.deepEqual(s['Dununba Bell'].breaks, [4, 5]);
  assert.deepEqual(s.Dununba.breaks, [4, 5, 8], 'the lower track follows; its line after the shorter track stays');
  layout = await linkedLines(page, 'Dununba');
  assert.deepEqual(layout.lines.map(line => line.name),
    ['Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba', 'Dununba'], 'the longer track’s extra line comes last');
  assert.deepEqual(layout.lines.map(line => line.first), ['1', '1', '5', '5', '6', '6', '9']);
  // Measures added to the whole score move both tracks' breaks alike.
  await page.evaluate(() => { closePopups(); change(() => insertBar(doc, 0, false), true); });
  s = await state(page);
  assert.deepEqual(s['Dununba Bell'].breaks, [5, 6]);
  assert.deepEqual(s.Dununba.breaks, [5, 6, 9]);
  // ＋ adds a measure to one linked track: the pair keeps its shared box and order.
  const plus = await page.evaluate(() => rows.get(doc.tracks.find(track => track.name === 'Dununba Bell').id).addMeasureButton.isConnected);
  assert(plus);
  await page.evaluate(() => { closePopups(); const track = doc.tracks.find(item => item.name === 'Dununba Bell'); appendMeasure(track, rows.get(track.id).addMeasureButton); });
  layout = await linkedLines(page, 'Dununba Bell');
  assert(layout, 'still in its box after ＋');
  assert.equal(layout.sections.length, 2);
  assert.deepEqual(layout.lines.map(line => line.name),
    ['Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba', 'Dununba Bell', 'Dununba', 'Dununba']);
  assert.equal((await state(page))['Dununba Bell'].bars, 9);
  // Clear Line Breaks (both tracks), then undo.
  await trackMenu(page, 'Dununba');
  await choose(page, '清除两轨换行');
  s = await state(page);
  assert.deepEqual([s.Dununba.breaks, s['Dununba Bell'].breaks], [[], []]);
  assert.equal(s.Dununba.link, 'Dununba Bell', 'clearing keeps the link');
  await page.evaluate(() => el.undo.click());
  s = await state(page);
  assert.deepEqual([s.Dununba.breaks, s['Dununba Bell'].breaks], [[5, 6, 9], [5, 6]]);
  console.log(`  PASS line breaks follow (${kind}): barline menu, measures inserted and deleted, longer track, ＋, clear`);

  // 4. Linking across blocks: the track with breaks passes them on; linked tracks move as one block.
  await page.evaluate(() => {
    closePopups();
    const byName = name => doc.tracks.find(track => track.name === name);
    toggleTrackBreakAt(byName('Shekere'), 3);
    toggleTrackBreakAt(byName('Djembe 1'), 5);
    toggleTrackBreakAt(byName('Kenkeni Bell'), 2);
  });
  await trackMenu(page, 'Shekere');
  await choose(page, '与下方「Djembe 1」同步换行');
  s = await state(page);
  assert.deepEqual([s.Shekere.breaks, s['Djembe 1'].breaks], [[3], [3]], 'the menu track passes on its breaks');
  await trackMenu(page, 'Djembe 2');
  assert.equal(await isDisabled(page, '与上方「Djembe 1」同步换行'), false, 'a linked neighbour can be linked (1.78)');
  await choose(page, '与下方「Kenkeni Bell」同步换行');
  s = await state(page);
  assert.deepEqual([s['Djembe 2'].breaks, s['Kenkeni Bell'].breaks], [[2], [2]], 'a menu track without breaks takes the partner’s');
  assert.deepEqual(await page.evaluate(() => trackBlocks(doc).map(block => block.map(track => track.name).join('+'))),
    ['Break', 'Shekere+Djembe 1', 'Djembe 2+Kenkeni Bell+Kenkeni', 'Sangba Bell+Sangba', 'Dununba Bell+Dununba']);
  assert.equal(await page.locator('.staff-link').count(), 3);
  await trackMenu(page, 'Kenkeni');
  await choose(page, '↑ 上移轨道');
  assert.deepEqual(await order(page), ['Break', 'Djembe 2', 'Kenkeni Bell', 'Kenkeni', 'Shekere', 'Djembe 1', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba']);
  await trackMenu(page, 'Djembe 1');
  await choose(page, '↓ 下移轨道');
  assert.deepEqual(await order(page), ['Break', 'Djembe 2', 'Kenkeni Bell', 'Kenkeni', 'Sangba Bell', 'Sangba', 'Shekere', 'Djembe 1', 'Dununba Bell', 'Dununba']);
  s = await state(page);
  assert.equal(s.Shekere.link, 'Djembe 1');
  assert.equal(s['Djembe 2'].link, 'Kenkeni Bell');
  // Duplicates are not linked and go below the linked pair.
  await trackMenu(page, 'Shekere');
  await choose(page, '复制本轨道');
  assert.deepEqual((await order(page)).slice(6, 9), ['Shekere', 'Djembe 1', 'Shekere 副本']);
  s = await state(page);
  assert.equal(s['Shekere 副本'].link, null);
  assert.deepEqual(s['Shekere 副本'].breaks, [3], 'the copy keeps the line breaks');
  assert.equal(s.Shekere.link, 'Djembe 1');
  // Removing one track ends the link.
  await page.evaluate(() => {
    closePopups();
    trackToRemove = doc.tracks.find(track => track.name === 'Djembe 1');
    el.removeTrackPanel.showModal();
    el.confirmRemoveTrack.click();
  });
  s = await state(page);
  assert(!('Djembe 1' in s));
  assert.equal(s.Shekere.link, null, 'removing the partner ends the link');
  assert.equal(await page.locator('.staff-link').count(), 2);
  assert.equal(await page.locator('.staff').count(), 10);
  console.log(`  PASS blocks (${kind}): taking over breaks, moving as one block, duplicates, removing a partner`);

  // 5. Saving and reopening; score files.
  const id = await page.evaluate(() => activeId);
  const before = await state(page);
  await page.reload();
  await page.waitForSelector('#rhythmGrid');
  await page.evaluate(id => openDocument(id), id);
  assert.deepEqual(await state(page), before, 'links and breaks survive reopening');
  assert.equal(await page.locator('.staff-link').count(), 2);
  const files = await page.evaluate(() => {
    const text = JSON.stringify(doc);
    const read = data => {
      const project = readProject(data);
      return project.tracks.map(track => [track.name, lineGroupOf(project, track)?.filter(item => item !== track).map(item => item.name).join('+') ?? null,
        trackLineBreaks(project, track)]);
    };
    const data = JSON.parse(text);
    const plain = JSON.parse(text);
    for (const track of plain.tracks) delete track.lineGroup;
    const broken = JSON.parse(text);
    const byName = name => broken.tracks.find(track => track.name === name);
    byName('Break').lineLink = byName('Dununba').id;          // one-sided and not a neighbour
    byName('Sangba Bell').lineLink = byName('Shekere').id;      // mutual but not neighbours
    byName('Shekere').lineLink = byName('Sangba Bell').id;
    byName('Dununba Bell').lineBreaks = [1];                  // the upper track's breaks win
    const bad = JSON.parse(text);
    bad.tracks[0].lineLink = 'not valid!';
    return {round: read(data), plain: read(plain), broken: read(broken), bad: read(bad)[0], saved: text.includes('"lineGroup"')};
  });
  assert(files.saved, 'the score file stores the links');
  assert.deepEqual(files.round.map(([name, link]) => [name, link]).filter(([, link]) => link),
    [['Djembe 2', 'Kenkeni Bell'], ['Kenkeni Bell', 'Djembe 2'], ['Dununba Bell', 'Dununba'], ['Dununba', 'Dununba Bell']]);
  assert(files.plain.every(([, link]) => link === null), 'a file without links opens without links');
  const broken = Object.fromEntries(files.broken.map(([name, link, breaks]) => [name, {link, breaks}]));
  assert.equal(broken.Break.link, null);
  assert.equal(broken.Shekere.link, null);
  assert.equal(broken['Sangba Bell'].link, null);
  assert.deepEqual(broken['Dununba Bell'], {link: 'Dununba', breaks: [1]});
  assert.deepEqual(broken.Dununba.breaks, [1, 9], 'the lower track takes the upper track’s breaks and keeps its own extra one');
  assert.deepEqual(files.bad, ['Break', null, []]);
  console.log(`  PASS saving (${kind}): reload, score files, stale links dropped, older files`);

  // 6. Export geometry: alternating lines with names, titles at the left edge.
  await page.evaluate(() => {
    closePopups();
    change(() => { doc.tracks.find(track => track.name === 'Dununba Bell').name = 'Dununba Bell with long name'; }, true);
  });
  const exported = await page.evaluate(() => {
    const lines = scorePrintLines(doc, rows);
    const text = item => item.markup.match(/>([^<]*)<\/text>/)?.[1];
    const tags = lines.items.filter(item => /^Dununba/.test(text(item) ?? '') && !/ {2}/.test(text(item)))
      .sort((a, b) => a.y - b.y).map(item => [text(item), Math.round(item.x)]);
    const titles = lines.items.filter(item => / {2}/.test(text(item) ?? '')).map(item => Math.round(item.x));
    const braces = lines.items.filter(item => item.markup.startsWith('<rect')).length;
    const bars = lines.items.filter(item => item.markup.includes('viewBox="0 0 20 56"')).map(item => item.x);
    return {tags, titles, braces, firstBar: Math.min(...bars), linked: document.querySelectorAll('.line-tag').length};
  });
  assert.equal(exported.braces, exported.linked, 'one brace per linked line');
  assert(exported.titles.every(x => x === exported.titles[0]), 'linked titles start where the others do: ' + exported.titles);
  assert(exported.titles[0] <= exported.firstBar + 1 && exported.firstBar - exported.titles[0] < 20, 'titles sit at the lines’ left edge');
  const short = exported.tags.find(([value]) => value !== 'Dununba')[0];
  assert(short.endsWith('…') && 'Dununba Bell with long name'.startsWith(short.slice(0, -1)), 'a long name is shortened: ' + short);
  assert.deepEqual(exported.tags.map(([value]) => value === 'Dununba' ? 'D' : 'B').join(''), 'BDBDBDD', 'exported lines alternate');
  console.log(`  PASS export (${kind}): alternating lines, names, braces, titles`);

  // 7. Stop syncing keeps both tracks' breaks.
  await trackMenu(page, 'Dununba');
  await choose(page, '取消与「Dununba Bell with long name」同步换行');
  s = await state(page);
  assert.equal(s.Dununba.link, null);
  assert.equal(s['Dununba Bell with long name'].link, null);
  assert.deepEqual(s.Dununba.breaks, [5, 6, 9]);
  assert.deepEqual(s['Dununba Bell with long name'].breaks, [5, 6]);
  assert.equal(await notice(page), '「Dununba Bell with long name」与「Dununba」已取消同步换行，两轨各自保留现在的换行。');
  assert.equal(await page.locator('.staff-link').count(), 1);
  items = await barlineMenu(page, 'Dununba', 3);
  assert(items.includes('在此换行（仅本音轨，只改显示）'), 'unlinked tracks use the plain label');
  await page.evaluate(() => closePopups());

  // 8. English, and playback over linked lines.
  await page.evaluate(() => switchLanguage());
  items = await trackMenu(page, 'Djembe 2');
  assert(items.includes('Stop Syncing Line Breaks with “Kenkeni Bell”') && items.includes('Clear Line Breaks (Both Linked Tracks)'));
  items = await trackMenu(page, 'Dununba');
  assert(items.includes('Sync Line Breaks with “Dununba Bell with long name” Above'));
  await choose(page, 'Sync Line Breaks with “Dununba Bell with long name” Above');
  assert.equal(await notice(page), '“Dununba Bell with long name” and “Dununba” now break lines together: their lines alternate and wrap at the same measures, on screen and in score exports.');
  s = await state(page);
  assert.deepEqual(s['Dununba Bell with long name'].breaks, [5, 6], 'the menu track passes on its breaks inside the partner’s measures');
  assert.deepEqual(s.Dununba.breaks, [5, 6, 9]);
  items = await barlineMenu(page, 'Kenkeni Bell', 2);
  assert(items.includes('Remove Line Break (With “Djembe 2”)'));
  items = await barlineMenu(page, 'Kenkeni Bell', 3);
  assert(items.includes('Line Break Here (With “Djembe 2”, Display Only)'));
  await choose(page, 'Line Break Here (With “Djembe 2”, Display Only)');
  assert.equal(await notice(page), '“Kenkeni Bell” and “Djembe 2” now wrap together before measure 4. Display only; playback is unaffected.');
  await page.evaluate(() => { closePopups(); el.undo.click(); switchLanguage(); });
  await page.click('#play');
  await page.waitForFunction(() => el.score.querySelectorAll('.staff-link .slot.playing').length > 0, null, {timeout: 8000});
  await page.click('#play');

  assert.deepEqual(requests, [], 'no network requests');
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
  console.log(`PASS 1.77 synchronized line breaks (${kind}): ${path.basename(file)}`);
}

(async () => {
  const files = process.argv.slice(2);
  assert(files.length, 'usage: node editor177.e2e.cjs PAGE.html [PAGE.html …]');
  const browser = await chromium.launch();
  try {
    for (const file of files) await checks(browser, path.resolve(file));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
