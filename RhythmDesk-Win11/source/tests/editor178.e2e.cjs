// 1.78 checks in a real Chromium page (Playwright): synchronized line breaks for three or more neighbouring
// tracks ("line groups"). Each page is served at its real origin (https://rhythmdesk.invalid/).
// Checked on every page:
//   - a linked pair grows into a group from outside or from its top or bottom track (Sync Line Breaks with the
//     next track); two groups join; the track whose menu was used passes on its group's line breaks (or takes
//     the other side's when it has none); the notices name every track; each step is one undo step;
//   - in a group of three or more the track ⋯ menu offers Clear Line Breaks (N Synced Tracks), Leave Synced
//     Line Breaks (This Track) and Stop Syncing Line Breaks for All N Tracks, and links only with neighbours
//     outside the group; a group of two keeps the 1.77 items;
//   - a group shares one box: below all headers its lines alternate (line 1 of each track, then line 2 of
//     each, …), each with its track name; the lines of a row sit next to each other and one continuous brace
//     joins them;
//   - a line break added or removed on any track (barline menu, "N synced tracks" labels) reaches the others,
//     with notices that name them; a measure inserted or deleted in one track moves the others' breaks; a
//     longer track keeps its own extra line breaks, and its extra lines come last;
//   - leaving from the middle splits a group (a track left alone is unlinked), leaving from an end shrinks it;
//     Stop Syncing and Clear work on the whole group; a group moves as one block; a duplicate goes below the
//     group and is not linked; removing a middle track keeps the others grouped;
//   - groups survive reopening and score files; 1.77 files (pairs in track.lineLink) open as groups, and two
//     neighbouring pairs stay apart; labels used by single tracks only, used again further down, or invalid
//     are dropped or renamed;
//   - the JPG/PDF export geometry keeps the alternating lines and one continuous brace per row;
//   - English labels and notices; playback over grouped lines; the help text; no network requests and no
//     page errors.
// Run:
//   node editor178.e2e.cjs ../../RhythmDesk.html ../../../android/index.html ../../../ios/index.html [iPhone offline .html]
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

// Every track: its whole line group (names joined with +, itself included), line breaks and measures.
const state = page => page.evaluate(() => Object.fromEntries(doc.tracks.map(track =>
  [track.name, {group: lineGroupOf(doc, track)?.map(item => item.name).join('+') ?? null,
    breaks: trackLineBreaks(doc, track), bars: trackBars(doc, track)}])));
const order = page => page.evaluate(() => doc.tracks.map(track => track.name));
const notice = page => page.evaluate(() => el.status.textContent);
const breaksOf = (s, ...names) => names.map(name => s[name].breaks);

// The line groups top to bottom; every label belongs to exactly one run of two or more tracks.
async function expectGroups(page, expected, message) {
  const groups = await page.evaluate(() => {
    const list = lineGroups(doc), labels = list.map(group => group[0].lineGroup);
    return {names: list.map(group => group.map(track => track.name).join('+')), distinct: new Set(labels).size === labels.length,
      stray: doc.tracks.filter(track => track.lineGroup !== undefined && !lineGroupOf(doc, track)).map(track => track.name),
      boxes: document.querySelectorAll('.staff-link').length};
  });
  assert.deepEqual(groups.names, expected, message);
  assert(groups.distinct, 'each group has its own label');
  assert.deepEqual(groups.stray, [], 'no label on a track left alone');
  assert.equal(groups.boxes, expected.length, 'one box per group');
}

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

const linkItems = items => items.filter(item => /^与(上|下)方「/.test(item) || /^Sync Line Breaks with/.test(item));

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

const undo = page => page.evaluate(() => { closePopups(); el.undo.click(); });
const redo = page => page.evaluate(() => { closePopups(); el.redo.click(); });

// Lines of one line-link box from top to bottom: track name, tag, first measure, F/L for the first/last line
// of a row, and the geometry of the line and of its brace.
const linkedLines = (page, name) => page.evaluate(name => {
  const track = doc.tracks.find(item => item.name === name);
  const nameOf = node => doc.tracks.find(item => item.id === node.closest('.staff').dataset.trackId).name;
  const box = rows.get(track.id).row.parentElement;
  if (!box.classList.contains('staff-link')) return null;
  const heads = [...box.querySelectorAll('.staff-head')].map(head => ({name: nameOf(head), ...head.getBoundingClientRect().toJSON()}))
    .sort((a, b) => a.top - b.top);
  const lines = [...box.querySelectorAll('.staff-line')].map(line => {
    const rect = line.getBoundingClientRect(), brace = line.querySelector('.line-brace')?.getBoundingClientRect();
    return {name: nameOf(line), top: rect.top, bottom: rect.bottom, tag: line.querySelector('.line-tag')?.textContent,
      first: line.querySelector('.measure-marker')?.textContent,
      ends: (line.classList.contains('row-first') ? 'F' : '') + (line.classList.contains('row-last') ? 'L' : ''),
      brace: brace && {top: brace.top, bottom: brace.bottom}};
  }).sort((a, b) => a.top - b.top);
  const sections = [...box.children].map(node => [nameOf(node), getComputedStyle(node).display]);
  return {heads, lines, sections, headsAbove: heads.every(head => head.bottom <= lines[0].top + 1)};
}, name);

// Lines of a row touch, and so do their braces; one brace runs from the first line to the last line of a row.
function checkRows(layout, size) {
  const rowsOf = [];
  for (const line of layout.lines) {
    if (line.ends.includes('F')) rowsOf.push([]);
    rowsOf.at(-1).push(line);
  }
  for (const row of rowsOf) {
    assert(row.at(-1).ends.includes('L'), 'a row ends with its last line');
    assert(row.length <= size);
    for (let i = 1; i < row.length; i++) {
      assert(Math.abs(row[i].top - row[i - 1].bottom) < 1.5, 'the lines of a row sit next to each other');
      assert(Math.abs(row[i].brace.top - row[i - 1].brace.bottom) < 1.5, 'one continuous brace per row');
    }
    assert(row[0].brace.top > row[0].top + 10 && row.at(-1).brace.bottom < row.at(-1).bottom, 'the brace starts and ends inside the row');
  }
  for (let i = 1; i < rowsOf.length; i++) {
    assert(rowsOf[i][0].top - rowsOf[i - 1].at(-1).bottom > 3, 'a gap separates the rows');
    assert(rowsOf[i][0].brace.top - rowsOf[i - 1].at(-1).brace.bottom > 20, 'braces of different rows stay apart');
  }
  return rowsOf.length;
}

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

  // Help text and About.
  const body = await page.evaluate(() => document.body.innerHTML);
  assert(body.includes('可把三条或更多轨道组成一组') && body.includes('相邻轨道已在另一组时，两组合为一组'), 'guide: groups of three or more');
  assert(body.includes('「退出同步换行（仅本轨）」只让本轨退出') && body.includes('1.77 保存的两轨同步可直接打开'), 'guide: leaving and 1.77 files');
  assert(body.includes('同步换行的轨道，在其中一轨换行或取消换行时同组的其他轨道随之相同。'), 'guide: barline menu');
  assert(body.includes('to build a group of three or more') && body.includes('Leave Synced Line Breaks (This Track)')
    && body.includes('pairs saved by 1.77 open as groups of two') && body.includes('its group of linked tracks'), 'English guide');
  assert((await page.evaluate(() => t('help.aboutUpdate'))).startsWith('本版：「同步换行」可以把三条或更多相邻轨道组成一组'), 'About');

  // The demo score with 8 measures in every track: Break, Shekere, Djembe 1, Djembe 2, Kenkeni Bell, Kenkeni,
  // Sangba Bell, Sangba, Dununba Bell, Dununba.
  await page.evaluate(() => {
    openNewScore(demoProject(), '');
    change(() => { for (let i = 0; i < 6; i++) insertBar(doc, doc.bars - 1, true); }, true);
    closePopups();
  });
  assert.deepEqual(await order(page), ['Break', 'Shekere', 'Djembe 1', 'Djembe 2', 'Kenkeni Bell', 'Kenkeni', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba']);
  assert.equal((await state(page)).Dununba.bars, 8);

  // 1. A pair grows into a group of three: Sangba (no line breaks) joins Dununba Bell + Dununba from above and
  // takes their breaks.
  await page.evaluate(() => { closePopups(); const drum = doc.tracks.find(track => track.name === 'Dununba'); toggleTrackBreakAt(drum, 2); toggleTrackBreakAt(drum, 5); });
  await trackMenu(page, 'Dununba Bell');
  await choose(page, '与下方「Dununba」同步换行');
  await expectGroups(page, ['Dununba Bell+Dununba']);
  let items = await trackMenu(page, 'Sangba');
  assert.deepEqual(linkItems(items), ['与上方「Sangba Bell」同步换行', '与下方「Dununba Bell」同步换行']);
  await choose(page, '与下方「Dununba Bell」同步换行');
  await expectGroups(page, ['Sangba+Dununba Bell+Dununba'], 'a track joins a neighbouring pair');
  let s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba', 'Dununba Bell', 'Dununba'), [[2, 5], [2, 5], [2, 5]], 'the track without breaks takes the group’s');
  assert.equal(await notice(page), '「Sangba」、「Dununba Bell」与「Dununba」已同步换行：各轨的行依次交替排列，换行位置保持一致，导出谱面相同。');
  let layout = await linkedLines(page, 'Dununba Bell');
  assert.equal(layout.sections.length, 3);
  assert(layout.sections.every(([, display]) => display === 'contents'));
  assert.deepEqual(layout.heads.map(head => head.name), ['Sangba', 'Dununba Bell', 'Dununba'], 'headers in track order');
  assert(layout.headsAbove, 'all headers above the lines');
  assert.deepEqual(layout.lines.map(line => line.name), ['Sangba', 'Dununba Bell', 'Dununba', 'Sangba', 'Dununba Bell', 'Dununba',
    'Sangba', 'Dununba Bell', 'Dununba'], 'lines alternate: line 1 of each track, then line 2 of each, …');
  assert.deepEqual(layout.lines.map(line => line.tag), layout.lines.map(line => line.name), 'each line shows its track name');
  assert.deepEqual(layout.lines.map(line => line.first), ['1', '1', '1', '3', '3', '3', '6', '6', '6'], 'a row shows the same measures');
  assert.deepEqual(layout.lines.map(line => line.ends), ['F', '', 'L', 'F', '', 'L', 'F', '', 'L']);
  assert.equal(checkRows(layout, 3), 3);
  // One undo step takes Sangba out again; redo brings it back.
  await undo(page);
  await expectGroups(page, ['Dununba Bell+Dununba']);
  assert.deepEqual((await state(page)).Sangba.breaks, []);
  await redo(page);
  await expectGroups(page, ['Sangba+Dununba Bell+Dununba']);
  assert.deepEqual((await state(page)).Sangba.breaks, [2, 5]);
  // Menus of a group of three: the group items, and links only outside the group.
  items = await trackMenu(page, 'Sangba');
  assert(items.includes('清除同步的 3 条轨道的换行') && items.includes('退出同步换行（仅本轨）') && items.includes('取消全部 3 条轨道的同步换行'), 'group items');
  assert(!items.includes('清除本音轨换行') && !items.includes('清除两轨换行') && !items.some(item => item.startsWith('取消与「')), 'no single or pair items');
  assert.deepEqual(linkItems(items), ['与上方「Sangba Bell」同步换行'], 'the top track links upwards only');
  items = await trackMenu(page, 'Dununba Bell');
  assert.deepEqual(linkItems(items), [], 'a middle track has no neighbour outside the group');
  assert(items.includes('退出同步换行（仅本轨）'));
  items = await trackMenu(page, 'Dununba');
  assert.deepEqual(linkItems(items), []);
  // Grow from the group's top track: Sangba (with line breaks) passes them to Sangba Bell.
  await trackMenu(page, 'Sangba');
  await choose(page, '与上方「Sangba Bell」同步换行');
  await expectGroups(page, ['Sangba Bell+Sangba+Dununba Bell+Dununba'], 'a group grows from its top track');
  s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[2, 5], [2, 5], [2, 5], [2, 5]]);
  assert.equal(await notice(page), '「Sangba Bell」、「Sangba」、「Dununba Bell」与「Dununba」已同步换行：各轨的行依次交替排列，换行位置保持一致，导出谱面相同。');
  items = await trackMenu(page, 'Sangba Bell');
  assert.deepEqual(linkItems(items), ['与上方「Kenkeni」同步换行']);
  assert(items.includes('取消全部 4 条轨道的同步换行'));
  await page.evaluate(() => closePopups());
  console.log(`  PASS growing (${kind}): pair to three and four tracks, menus, alternating rows, braces, undo/redo`);

  // 2. Line breaks follow on every track of the group.
  items = await barlineMenu(page, 'Sangba', 4);
  assert(items.includes('在此换行（同步的 4 条轨道，只改显示）'), 'group label on the barline menu');
  await choose(page, '在此换行（同步的 4 条轨道，只改显示）');
  s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[2, 4, 5], [2, 4, 5], [2, 4, 5], [2, 4, 5]]);
  assert.equal(await notice(page), '「Sangba Bell」、「Sangba」、「Dununba Bell」与「Dununba」从第 5 小节起同步换行，只改变显示，播放不受影响。');
  items = await barlineMenu(page, 'Dununba Bell', 2);
  assert(items.includes('取消换行（同步的 4 条轨道）'));
  await choose(page, '取消换行（同步的 4 条轨道）');
  s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[4, 5], [4, 5], [4, 5], [4, 5]]);
  assert.equal(await notice(page), '已取消「Sangba Bell」、「Sangba」、「Dununba Bell」与「Dununba」第 3 小节前的换行。');
  // A measure inserted into a middle track only: the other tracks' breaks move with it.
  await page.evaluate(() => { closePopups(); insertTrackMeasureAt(doc.tracks.find(track => track.name === 'Sangba'), 0); });
  s = await state(page);
  assert.equal(s.Sangba.bars, 9);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[5, 6], [5, 6], [5, 6], [5, 6]], 'the others follow a middle track');
  // The longer track keeps a line break of its own after the others' last measure.
  items = await barlineMenu(page, 'Sangba', 8);
  await choose(page, '在此换行（同步的 4 条轨道，只改显示）');
  s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[5, 6], [5, 6, 8], [5, 6], [5, 6]]);
  assert.equal(await notice(page), '「Sangba」从第 9 小节起换行，只改变显示，播放不受影响。');
  // A measure deleted from another middle track: it leads, and the longest track keeps its extra break.
  await page.evaluate(() => { closePopups(); const track = doc.tracks.find(item => item.name === 'Dununba Bell'); change(() => deleteTrackBar(doc, track, 0), true); });
  s = await state(page);
  assert.equal(s['Dununba Bell'].bars, 7);
  assert.deepEqual(breaksOf(s, 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'), [[4, 5], [4, 5, 8], [4, 5], [4, 5]]);
  layout = await linkedLines(page, 'Sangba Bell');
  assert.deepEqual(layout.lines.map(line => line.name), ['Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba', 'Sangba Bell', 'Sangba',
    'Dununba Bell', 'Dununba', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba', 'Sangba'], 'the longer track’s extra line comes last');
  assert.deepEqual(layout.lines.map(line => line.first), ['1', '1', '1', '1', '5', '5', '5', '5', '6', '6', '6', '6', '9']);
  assert.deepEqual(layout.lines.map(line => line.ends), ['F', '', '', 'L', 'F', '', '', 'L', 'F', '', '', 'L', 'FL']);
  assert.equal(checkRows(layout, 4), 4);
  console.log(`  PASS line breaks follow (${kind}): barline menu, middle tracks, measures inserted and deleted, longer track`);

  // 3. Two groups join. Kenkeni Bell + Kenkeni get a line break; Kenkeni's menu links it with Sangba Bell below:
  // Kenkeni leads, and inside Sangba's extra measure Sangba keeps its own break.
  await trackMenu(page, 'Kenkeni Bell');
  await choose(page, '与下方「Kenkeni」同步换行');
  assert.equal(await notice(page), '「Kenkeni Bell」与「Kenkeni」已同步换行：两轨的行上下交替排列，换行位置保持一致，导出谱面相同。');
  await page.evaluate(() => { closePopups(); toggleTrackBreakAt(doc.tracks.find(track => track.name === 'Kenkeni'), 1); });
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba Bell+Sangba+Dununba Bell+Dununba']);
  assert.deepEqual(breaksOf(await state(page), 'Kenkeni Bell', 'Kenkeni'), [[1], [1]]);
  items = await trackMenu(page, 'Kenkeni');
  assert.deepEqual(linkItems(items), ['与下方「Sangba Bell」同步换行'], 'a group links with a neighbouring group');
  await choose(page, '与下方「Sangba Bell」同步换行');
  const all = ['Kenkeni Bell', 'Kenkeni', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba'];
  await expectGroups(page, [all.join('+')], 'two groups join');
  s = await state(page);
  assert.deepEqual(breaksOf(s, ...all), [[1], [1], [1], [1, 8], [1], [1]], 'the menu track’s group passes on its breaks');
  assert.equal(await notice(page), '「Kenkeni Bell」、「Kenkeni」、「Sangba Bell」、「Sangba」、「Dununba Bell」与「Dununba」已同步换行：各轨的行依次交替排列，换行位置保持一致，导出谱面相同。');
  assert(await page.evaluate(() => trackBlocks(doc).some(block => block.map(track => track.name).join('+') === 'Kenkeni Bell+Kenkeni+Sangba Bell+Sangba+Dununba Bell+Dununba')), 'one block');
  layout = await linkedLines(page, 'Kenkeni');
  assert.deepEqual(layout.heads.map(head => head.name), all);
  assert.deepEqual(layout.lines.map(line => line.name), [...all, ...all, 'Sangba']);
  assert.deepEqual(layout.lines.map(line => line.first), [...'111111', ...'222222', '9']);
  assert.equal(checkRows(layout, 6), 3);
  await undo(page);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba Bell+Sangba+Dununba Bell+Dununba']);
  assert.deepEqual(breaksOf(await state(page), ...all), [[1], [1], [4, 5], [4, 5, 8], [4, 5], [4, 5]]);
  await redo(page);
  await expectGroups(page, [all.join('+')]);
  console.log(`  PASS joining (${kind}): two groups, the menu track leads, one block, undo/redo`);

  // 4. Leaving and stopping.
  await trackMenu(page, 'Sangba Bell');
  await choose(page, '退出同步换行（仅本轨）');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba'], 'leaving from the middle splits the group');
  assert.equal(await notice(page), '「Sangba Bell」已退出同步换行，保留现在的换行。');
  s = await state(page);
  assert.deepEqual(breaksOf(s, ...all), [[1], [1], [1], [1, 8], [1], [1]], 'every track keeps its breaks');
  items = await trackMenu(page, 'Sangba Bell');
  assert.deepEqual(linkItems(items), ['与上方「Kenkeni」同步换行', '与下方「Sangba」同步换行']);
  assert(items.includes('清除本音轨换行'));
  items = await trackMenu(page, 'Kenkeni Bell');
  assert(items.includes('取消与「Kenkeni」同步换行') && items.includes('清除两轨换行') && !items.includes('退出同步换行（仅本轨）'), 'a group of two keeps the pair items');
  await trackMenu(page, 'Dununba');
  await choose(page, '退出同步换行（仅本轨）');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell'], 'leaving from an end shrinks the group');
  await undo(page);
  await trackMenu(page, 'Dununba Bell');
  await choose(page, '退出同步换行（仅本轨）');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni'], 'tracks left alone are unlinked');
  await undo(page);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  await trackMenu(page, 'Sangba');
  await choose(page, '取消全部 3 条轨道的同步换行');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni']);
  assert.equal(await notice(page), '「Sangba」、「Dununba Bell」与「Dununba」已取消同步换行，各轨保留现在的换行。');
  assert.deepEqual(breaksOf(await state(page), 'Sangba', 'Dununba Bell', 'Dununba'), [[1, 8], [1], [1]]);
  await undo(page);
  await trackMenu(page, 'Dununba Bell');
  await choose(page, '清除同步的 3 条轨道的换行');
  s = await state(page);
  assert.deepEqual(breaksOf(s, 'Sangba', 'Dununba Bell', 'Dununba'), [[], [], []]);
  assert.equal(s.Sangba.group, 'Sangba+Dununba Bell+Dununba', 'clearing keeps the group');
  await trackMenu(page, 'Dununba');
  assert.equal(await isDisabled(page, '清除同步的 3 条轨道的换行'), true, 'nothing left to clear');
  await undo(page);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  assert.deepEqual(breaksOf(await state(page), 'Sangba', 'Dununba Bell', 'Dununba'), [[1, 8], [1], [1]]);
  console.log(`  PASS leaving (${kind}): from the middle and the ends, stop syncing and clear for the whole group`);

  // 5. Blocks: a group moves as one, a duplicate goes below it, removing a middle track keeps the rest grouped.
  assert.deepEqual(await page.evaluate(() => trackBlocks(doc).map(block => block.map(track => track.name).join('+')).slice(-2)),
    ['Kenkeni Bell+Kenkeni', 'Sangba Bell+Sangba+Dununba Bell+Dununba'], 'the Bell/Drum pair joins the group’s block');
  await trackMenu(page, 'Dununba Bell');
  await choose(page, '↑ 上移轨道');
  assert.deepEqual(await order(page), ['Break', 'Shekere', 'Djembe 1', 'Djembe 2', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba', 'Kenkeni Bell', 'Kenkeni']);
  await expectGroups(page, ['Sangba+Dununba Bell+Dununba', 'Kenkeni Bell+Kenkeni']);
  await trackMenu(page, 'Sangba');
  await choose(page, '↓ 下移轨道');
  assert.deepEqual(await order(page), ['Break', 'Shekere', 'Djembe 1', 'Djembe 2', 'Kenkeni Bell', 'Kenkeni', 'Sangba Bell', 'Sangba', 'Dununba Bell', 'Dununba']);
  await trackMenu(page, 'Sangba');
  await choose(page, '复制本轨道');
  assert.deepEqual((await order(page)).slice(7), ['Sangba', 'Dununba Bell', 'Dununba', 'Sangba 副本'], 'the copy goes below the whole group');
  s = await state(page);
  assert.equal(s['Sangba 副本'].group, null, 'the copy is not linked');
  assert.deepEqual(s['Sangba 副本'].breaks, [1, 8]);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  await page.evaluate(() => {
    closePopups();
    trackToRemove = doc.tracks.find(track => track.name === 'Dununba Bell');
    el.removeTrackPanel.showModal();
    el.confirmRemoveTrack.click();
  });
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba'], 'removing a middle track keeps the rest grouped');
  layout = await linkedLines(page, 'Dununba');
  assert.deepEqual(layout.lines.map(line => line.name), ['Sangba', 'Dununba', 'Sangba', 'Dununba', 'Sangba']);
  await undo(page);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  await page.evaluate(() => { closePopups(); trackToRemove = doc.tracks.find(track => track.name === 'Sangba 副本'); el.removeTrackPanel.showModal(); el.confirmRemoveTrack.click(); });
  assert.equal(await page.locator('.staff').count(), 10);
  console.log(`  PASS blocks (${kind}): moving as one block, duplicates, removing a middle track`);

  // 6. Saving and reopening; score files.
  const id = await page.evaluate(() => activeId);
  const before = await state(page);
  await page.reload();
  await page.waitForSelector('#rhythmGrid');
  await page.evaluate(id => openDocument(id), id);
  assert.deepEqual(await state(page), before, 'groups and breaks survive reopening');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  const files = await page.evaluate(() => {
    const text = JSON.stringify(doc);
    const read = data => {
      const project = readProject(data), groups = lineGroups(project), labels = groups.map(group => group[0].lineGroup);
      return {groups: groups.map(group => group.map(track => track.name).join('+')), distinct: new Set(labels).size === labels.length,
        stray: project.tracks.filter(track => track.lineGroup !== undefined && !lineGroupOf(project, track)).length,
        links: project.tracks.filter(track => 'lineLink' in track).length,
        breaks: Object.fromEntries(project.tracks.map(track => [track.name, trackLineBreaks(project, track)]))};
    };
    const copy = () => JSON.parse(text);
    const named = (data, name) => data.tracks.find(track => track.name === name);
    // A 1.77 file: pairs in track.lineLink. Two pairs next to each other stay apart; the upper track's breaks win.
    const old = copy();
    for (const track of old.tracks) delete track.lineGroup;
    const pair = (upper, lower) => { named(old, upper).lineLink = named(old, lower).id; named(old, lower).lineLink = named(old, upper).id; };
    pair('Shekere', 'Djembe 1');
    pair('Djembe 2', 'Kenkeni Bell');
    pair('Dununba Bell', 'Dununba');
    named(old, 'Djembe 2').lineBreaks = [1];
    named(old, 'Kenkeni Bell').lineBreaks = [3];
    // Labels used by single tracks only, used again further down, or invalid.
    const odd = copy();
    for (const track of odd.tracks) delete track.lineGroup;
    named(odd, 'Break').lineGroup = named(odd, 'Dununba').lineGroup = 'x';
    named(odd, 'Shekere').lineGroup = named(odd, 'Djembe 1').lineGroup = 'g1';
    named(odd, 'Sangba Bell').lineGroup = named(odd, 'Sangba').lineGroup = 'g1';
    named(odd, 'Djembe 2').lineGroup = named(odd, 'Kenkeni Bell').lineGroup = 'not valid!';
    named(odd, 'Kenkeni').lineGroup = named(odd, 'Dununba Bell').lineGroup = 7;
    return {saved: text.includes('"lineGroup"') && !text.includes('"lineLink"'), round: read(copy()), old: read(old), odd: read(odd)};
  });
  assert(files.saved, 'the score file stores groups, not 1.77 links');
  assert.deepEqual(files.round.groups, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  assert(files.round.distinct && !files.round.stray);
  assert.deepEqual(files.old.groups, ['Shekere+Djembe 1', 'Djembe 2+Kenkeni Bell', 'Dununba Bell+Dununba'], '1.77 pairs open as groups of two');
  assert(files.old.distinct && !files.old.stray && !files.old.links, 'neighbouring pairs get their own groups; lineLink is gone');
  assert.deepEqual([files.old.breaks['Djembe 2'], files.old.breaks['Kenkeni Bell']], [[1], [1]], 'the upper track’s breaks win');
  assert.deepEqual(files.odd.groups, ['Shekere+Djembe 1', 'Sangba Bell+Sangba'], 'single-track and invalid labels are dropped');
  assert(files.odd.distinct && !files.odd.stray, 'a label used again further down gets a new one');
  console.log(`  PASS saving (${kind}): reload, score files, 1.77 pairs, odd labels`);

  // 7. Export geometry: alternating lines with names, one continuous brace per row.
  const exported = await page.evaluate(() => {
    closePopups();
    const lines = scorePrintLines(doc, rows);
    const text = item => item.markup.match(/>([^<]*)<\/text>/)?.[1] ?? '';
    const kind = value => value === 'Sangba' ? 'S' : value === 'Dununba' ? 'D' : 'B';
    const tags = lines.items.filter(item => /^(Sangba|Dununba)/.test(text(item)) && !/ {2}/.test(text(item)) && text(item) !== 'Sangba Bell')
      .sort((a, b) => a.y - b.y).map(item => kind(text(item))).join('');
    const braces = lines.items.filter(item => item.markup.startsWith('<rect')).sort((a, b) => a.y - b.y);
    const runs = [];
    for (const brace of braces) {
      const last = runs.at(-1);
      if (last && brace.y - last.bottom < 1 && Math.abs(brace.x - last.x) < 1) last.bottom = Math.max(last.bottom, brace.y + brace.height);
      else runs.push({x: brace.x, bottom: brace.y + brace.height});
    }
    const rowCount = lineGroups(doc).reduce((sum, group) => sum + Math.max(...group.map(track => trackLineBreaks(doc, track).length + 1)), 0);
    return {tags, braces: braces.length, runs: runs.length, rowCount, lineTags: document.querySelectorAll('.line-tag').length};
  });
  assert.equal(exported.tags, 'SBDSBDS', 'exported lines alternate in groups of three');
  assert.equal(exported.braces, exported.lineTags, 'one brace piece per grouped line');
  assert.equal(exported.runs, exported.rowCount, 'one continuous brace per row');
  console.log(`  PASS export (${kind}): alternating lines, continuous braces`);

  // 8. English, and playback over grouped lines.
  await page.evaluate(() => switchLanguage());
  items = await trackMenu(page, 'Dununba Bell');
  assert(items.includes('Clear Line Breaks (3 Synced Tracks)') && items.includes('Leave Synced Line Breaks (This Track)')
    && items.includes('Stop Syncing Line Breaks for All 3 Tracks'), 'English group items');
  items = await barlineMenu(page, 'Dununba', 3);
  assert(items.includes('Line Break Here (3 Synced Tracks, Display Only)'));
  await choose(page, 'Line Break Here (3 Synced Tracks, Display Only)');
  assert.equal(await notice(page), '“Sangba”, “Dununba Bell” and “Dununba” now wrap together before measure 4. Display only; playback is unaffected.');
  items = await barlineMenu(page, 'Sangba', 3);
  await choose(page, 'Remove Line Break (3 Synced Tracks)');
  assert.equal(await notice(page), 'Removed the line break before measure 4 of “Sangba”, “Dununba Bell” and “Dununba”.');
  await trackMenu(page, 'Sangba');
  await choose(page, 'Leave Synced Line Breaks (This Track)');
  assert.equal(await notice(page), '“Sangba” no longer syncs line breaks with its group and keeps its current line breaks.');
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Dununba Bell+Dununba']);
  await trackMenu(page, 'Sangba');
  await choose(page, 'Sync Line Breaks with “Dununba Bell” Below');
  assert.equal(await notice(page), '“Sangba”, “Dununba Bell” and “Dununba” now break lines together: their lines alternate and wrap at the same measures, on screen and in score exports.');
  await trackMenu(page, 'Dununba');
  await choose(page, 'Stop Syncing Line Breaks for All 3 Tracks');
  assert.equal(await notice(page), '“Sangba”, “Dununba Bell” and “Dununba” no longer break lines together; each keeps its current line breaks.');
  await undo(page);
  await expectGroups(page, ['Kenkeni Bell+Kenkeni', 'Sangba+Dununba Bell+Dununba']);
  await page.evaluate(() => switchLanguage());
  await page.click('#play');
  await page.waitForFunction(() => el.score.querySelectorAll('.staff-link .slot.playing').length > 1, null, {timeout: 8000});
  await page.click('#play');

  assert.deepEqual(requests, [], 'no network requests');
  assert.deepEqual(errors, [], 'no page errors');
  await context.close();
  console.log(`PASS 1.78 line groups (${kind}): ${path.basename(file)}`);
}

(async () => {
  const files = process.argv.slice(2);
  assert(files.length, 'usage: node editor178.e2e.cjs PAGE.html [PAGE.html …]');
  const browser = await chromium.launch();
  try {
    for (const file of files) await checks(browser, path.resolve(file));
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
