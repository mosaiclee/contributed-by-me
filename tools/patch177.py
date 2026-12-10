"""RhythmDesk 1.76 -> 1.77: two tracks break lines together (their lines alternate, also in score exports).

Usage: python3 patch177.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML [ANDROID_SOURCE_DIR]]

WIN11_PACKAGE_DIR is the RhythmDesk-Win11 folder (with source/ui inside). Shared edits must match
in the Win11 source file and in the Android page (and in android/source/app.js where they apply); each edit
must match the stated number of times (default once) everywhere it applies. Nothing is written unless every
edit applies.

The iOS page (ios/index.html) is not patched: it is rebuilt from the patched shared sources by
tools/build_ios_page.py. This round changes no help entries of the Android or iOS app (guide-entries.json).
"""
import json
import re
import sys
from pathlib import Path

OLD, NEW = '1.76', '1.77'
FILES = {
    'app': 'app.js', 'i18n': 'i18n.js', 'model': 'model.js', 'style': 'style.css', 'export': 'score-export.js',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}
# Android-only files in android/source (not in the Win11 package).
ANDROID_FILES = {'guide_android': 'guide-entries.json'}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'linebreak': '需求 1：两条轨道锁定同步换行（两轨的行交替排列，导出谱面相同）',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Two tracks break lines together (alternating lines on screen and in score exports)
section('linebreak')
edit('model', """      blocks.push([track]);
    }
  }
  return blocks;
}""",
     """      blocks.push([track]);
    }
  }
  // 1.77: two tracks that break lines together stay neighbours: their blocks join into one.
  return blocks.reduce((joined, block) => {
    const last = joined.at(-1)?.at(-1);
    if (last && last.lineLink === block[0].id && block[0].lineLink === last.id) joined.at(-1).push(...block);
    else joined.push(block);
    return joined;
  }, []);
}""")
edit('model', """// track or below its Bell/Drum pair. A copied Bell is not paired with any drum.
""",
     """// track or below its Bell/Drum pair. A copied Bell is not paired with any drum. 1.77: the copy goes below a
// pair of tracks that break lines together, and it does not break lines with any track.
""")
edit('model', """  if (copy.type === 'bell') copy.bellFor = null;
""",
     """  if (copy.type === 'bell') copy.bellFor = null;
  delete copy.lineLink;
""")
edit('model', """function detachTrackPair(doc, track) {
  for (const bell of doc.tracks) {
    if (bell === track || bell.bellFor === track.id) {
      if (bell.type === 'bell') bell.bellFor = null;
    }
  }
}
""",
     """function detachTrackPair(doc, track) {
  for (const bell of doc.tracks) {
    if (bell === track || bell.bellFor === track.id) {
      if (bell.type === 'bell') bell.bellFor = null;
    }
  }
}

// 1.77: two neighbouring tracks can break lines together (track.lineLink names the partner, on both tracks).
// Their lines alternate on screen and in score exports, and they keep the same line breaks.
function lineLinkPartner(doc, track) {
  const index = doc.tracks.indexOf(track);
  if (index < 0 || !track.lineLink) return null;
  return [doc.tracks[index - 1], doc.tracks[index + 1]]
    .find(item => item?.id === track.lineLink && item.lineLink === track.id) ?? null;
}

// Drop links whose partner is missing, does not link back or is no longer a neighbour.
function restoreLineLinks(doc) {
  let dropped = false;
  for (const track of doc.tracks) {
    if (track.lineLink === undefined || lineLinkPartner(doc, track)) continue;
    delete track.lineLink;
    dropped = true;
  }
  return dropped;
}

// The target takes the source's line breaks; it keeps its own breaks after the source's last measure
// (the extra lines of a longer track).
function copyLineBreaks(doc, source, target) {
  const bars = trackBars(doc, source);
  setTrackLineBreaks(doc, target, [...trackLineBreaks(doc, source), ...trackLineBreaks(doc, target).filter(bar => bar >= bars)]);
}

function sameLineBreaks(doc, upper, lower) {
  const shared = Math.min(trackBars(doc, upper), trackBars(doc, lower));
  const inside = track => String(trackLineBreaks(doc, track).filter(bar => bar < shared));
  return inside(upper) === inside(lower);
}

// After a change (before: the score just before it; none when a file is read): when the lower track of a
// linked pair alone changed its line breaks, the upper track takes them; otherwise the lower track takes the
// upper track's. Returns whether a link was dropped or line breaks were copied.
function syncLineLinks(doc, before = null) {
  let changed = restoreLineLinks(doc);
  const moved = track => {
    const old = before?.tracks.find(item => item.id === track.id);
    return !old || String(trackLineBreaks(before, old)) !== String(trackLineBreaks(doc, track));
  };
  for (let index = 0; index + 1 < doc.tracks.length; index++) {
    const upper = doc.tracks[index], lower = doc.tracks[index + 1];
    if (upper.lineLink !== lower.id || lower.lineLink !== upper.id || sameLineBreaks(doc, upper, lower)) continue;
    if (before && moved(lower) && !moved(upper)) copyLineBreaks(doc, lower, upper);
    else copyLineBreaks(doc, upper, lower);
    changed = true;
  }
  return changed;
}

// The track whose menu was used passes on its line breaks; without any it takes the other track's.
function linkTrackLines(doc, track, other) {
  const index = doc.tracks.indexOf(track), next = doc.tracks.indexOf(other);
  if (index < 0 || next < 0 || Math.abs(next - index) !== 1 || track.lineLink || other.lineLink) return false;
  if (trackLineBreaks(doc, track).length) copyLineBreaks(doc, track, other);
  else copyLineBreaks(doc, other, track);
  track.lineLink = other.id;
  other.lineLink = track.id;
  return true;
}

function unlinkTrackLines(doc, track) {
  const partner = lineLinkPartner(doc, track);
  delete track.lineLink;
  if (partner) delete partner.lineLink;
}
""")
edit('model', """    if (type === 'bell' && (track.bellFor === null || typeof track.bellFor === 'string')) {
      part.bellFor = track.bellFor;
    }
""",
     """    if (type === 'bell' && (track.bellFor === null || typeof track.bellFor === 'string')) {
      part.bellFor = track.bellFor;
    }
    // 1.77: the partner of a track that breaks lines together (checked once every track is read).
    if (typeof track.lineLink === 'string' && /^[a-z0-9-]{1,40}$/i.test(track.lineLink)) part.lineLink = track.lineLink;
""")
edit('model', """  restoreTrackPairs(doc);
  if (input.version !== 1) doc.repeat""",
     """  restoreTrackPairs(doc);
  syncLineLinks(doc);
  if (input.version !== 1) doc.repeat""")
edit('app', """  action();
  syncVersion(doc);
  if (rebuild) render(updatedTrack);
  persist();
}""",
     """  action();
  // 1.77: tracks that break lines together get the same line breaks; when that touched another track, the
  // whole score is drawn again.
  const linked = syncLineLinks(doc, undoStack.at(-1));
  syncVersion(doc);
  if (rebuild) render(linked ? undefined : updatedTrack);
  persist();
}""")
edit('app', """function renderScore(updatedTrack) {
  const previousRow = rows.get(updatedTrack?.id)?.row;
  const content = document.createDocumentFragment();
  if (!previousRow) rows = new Map();
  for (const track of previousRow ? [updatedTrack] : doc.tracks) {
    const grid = trackGrid(doc, track);
    const row = document.createElement('section');
    row.className = 'staff';
    row.dataset.trackId = track.id;
""",
     """// 1.77: whether a drawn track sits where its line link puts it: in a line-link box with its partner, or on
// its own. A track redrawn alone keeps its place there; otherwise the whole score is drawn again.
function lineLinkLayoutFits(track, row) {
  const box = row.parentElement?.classList.contains('staff-link') ? row.parentElement : null;
  const partner = lineLinkPartner(doc, track);
  if (!box || !partner) return !box && !partner;
  return [...box.children].some(node => node !== row && node.dataset.trackId === partner.id);
}

function renderScore(updatedTrack) {
  let previousRow = rows.get(updatedTrack?.id)?.row;
  if (previousRow && !lineLinkLayoutFits(updatedTrack, previousRow)) previousRow = undefined;
  const content = document.createDocumentFragment();
  if (!previousRow) rows = new Map();
  let linkBox;
  for (const track of previousRow ? [updatedTrack] : doc.tracks) {
    const grid = trackGrid(doc, track);
    const row = document.createElement('section');
    row.className = 'staff';
    row.dataset.trackId = track.id;
    // 1.77: two tracks that break lines together share one box. Below both headers their lines alternate
    // (upper line 1, lower line 1, upper line 2, …); each line shows the track name, a brace joins each pair.
    const partner = lineLinkPartner(doc, track);
    const upper = Boolean(partner) && doc.tracks.indexOf(track) < doc.tracks.indexOf(partner);
    if (partner) row.classList.add('linked', upper ? 'link-upper' : 'link-lower');
""")
edit('app', """    const header = document.createElement('div');
    header.className = 'staff-head';
""",
     """    const header = document.createElement('div');
    header.className = 'staff-head';
    if (partner) header.style.order = upper ? 0 : 1;
""")
edit('app', """    const newLine = () => {
      const node = document.createElement('div');
      node.className = 'staff-line';
      lines.push(node);
      return node;
    };""",
     """    const newLine = () => {
      const node = document.createElement('div');
      node.className = 'staff-line';
      if (partner) {
        node.style.order = 2 + lines.length * 2 + (upper ? 0 : 1);
        const brace = document.createElement('span');
        brace.className = 'line-brace';
        brace.setAttribute('aria-hidden', 'true');
        const tag = document.createElement('span');
        tag.className = 'line-tag';
        tag.textContent = tag.title = track.name;
        tag.setAttribute('aria-hidden', 'true');
        node.append(brace, tag);
      }
      lines.push(node);
      return node;
    };""")
edit('app', """    if (lines.length > 1) row.classList.add('wrapped');
    content.append(row);
""",
     """    if (lines.length > 1) row.classList.add('wrapped');
    if (partner && !previousRow) {
      if (upper) {
        linkBox = document.createElement('div');
        linkBox.className = 'staff-link';
        content.append(linkBox);
      }
      linkBox.append(row);
    } else content.append(row);
""")
edit('app', """  const index = blocks.findIndex(block => block.includes(track));
""",
     """  const index = blocks.findIndex(block => block.includes(track));
  const partner = lineLinkPartner(doc, track);
  const position = doc.tracks.indexOf(track);
  const neighbours = [['track.linkUp', doc.tracks[position - 1]], ['track.linkDown', doc.tracks[position + 1]]]
    .filter(([, other]) => other);
""")
edit('app', """    [t('track.clearBreaks'), () => { change(() => setTrackLineBreaks(doc, track, [])); renderScore(); }, !trackLineBreaks(doc, track).length],
""",
     """    ...(partner ? [
      [t('track.clearLinkedBreaks'), () => {
        change(() => { setTrackLineBreaks(doc, track, []); setTrackLineBreaks(doc, partner, []); });
        renderScore();
      }, !trackLineBreaks(doc, track).length && !trackLineBreaks(doc, partner).length],
      [t('track.unlinkLines', {track: partner.name}), () => unlinkLines(track)]
    ] : [
      [t('track.clearBreaks'), () => { change(() => setTrackLineBreaks(doc, track, [])); renderScore(); }, !trackLineBreaks(doc, track).length],
      ...neighbours.map(([key, other]) => [t(key, {track: other.name}), () => linkLines(track, other), Boolean(other.lineLink)])
    ]),
""")
edit('app', """  const broken = trackLineBreaks(doc, track).includes(bar);
  const copyingFrom""",
     """  const broken = trackLineBreaks(doc, track).includes(bar);
  const partner = lineLinkPartner(doc, track);
  const copyingFrom""")
edit('app', """    [broken ? t('bar.unbreak') : t('bar.break'), () => toggleTrackBreakAt(track, bar), bar <= 0 || bar >= bars],
""",
     """    [partner ? t(broken ? 'bar.unbreakLinked' : 'bar.breakLinked', {track: partner.name}) : broken ? t('bar.unbreak') : t('bar.break'),
      () => toggleTrackBreakAt(track, bar), bar <= 0 || bar >= bars],
""")
edit('app', """  change(() => toggleTrackLineBreak(doc, track, bar));
  renderScore();
  notify(t(adding ? 'bar.breakOn' : 'bar.breakOff', {track: track.name, bar: bar + 1}));
}
""",
     """  change(() => toggleTrackLineBreak(doc, track, bar));
  renderScore();
  // 1.77: on a track that breaks lines together the partner changes too (inside the partner's measures).
  const partner = lineLinkPartner(doc, track);
  if (partner && trackLineBreaks(doc, partner).includes(bar) === adding) {
    notify(t(adding ? 'bar.breakOnLinked' : 'bar.breakOffLinked', {track: track.name, partner: partner.name, bar: bar + 1}));
  } else notify(t(adding ? 'bar.breakOn' : 'bar.breakOff', {track: track.name, bar: bar + 1}));
}

// 1.77: lock two neighbouring tracks so they break lines together (their lines alternate), or unlock them.
// Display only, like line breaks: playback goes on.
function linkLines(track, other) {
  const [upper, lower] = doc.tracks.indexOf(track) < doc.tracks.indexOf(other) ? [track, other] : [other, track];
  change(() => linkTrackLines(doc, track, other));
  renderScore();
  notify(t('track.linesLinked', {upper: upper.name, lower: lower.name}));
}

function unlinkLines(track) {
  const partner = lineLinkPartner(doc, track);
  if (!partner) return;
  const [upper, lower] = doc.tracks.indexOf(track) < doc.tracks.indexOf(partner) ? [track, partner] : [partner, track];
  change(() => unlinkTrackLines(doc, track));
  renderScore();
  notify(t('track.linesUnlinked', {upper: upper.name, lower: lower.name}));
}
""")
edit('style', """.staff-line.wrapped-line { margin-top: 8px; padding-top: 44px; border-top: 1px dashed #d4d6dc; }
""",
     """.staff-line.wrapped-line { margin-top: 8px; padding-top: 44px; border-top: 1px dashed #d4d6dc; }
/* 1.77: two tracks that break lines together share one box; below both headers their lines alternate. */
.staff-link { display: flex; flex-direction: column; margin-bottom: 10px; }
.staff.linked { display: contents; }
.staff.linked .staff-line { position: relative; padding-left: 136px; }
.staff.link-lower .staff-line.wrapped-line { margin-top: 0; border-top: 0; }
.line-brace { position: absolute; left: 5px; width: 4px; border-radius: 2px; background: #9fb3cc; pointer-events: none; }
.link-upper .line-brace { top: 38px; bottom: 0; }
.link-lower .line-brace { top: 0; bottom: 6px; }
.line-tag { position: absolute; left: 16px; width: 112px; top: calc(50% + 20px); transform: translateY(-50%); overflow: hidden; color: #3b4652; font-size: 16px; font-weight: 600; line-height: 1.25; white-space: nowrap; text-overflow: ellipsis; }
""")
edit('style', """  .staff { min-height: 107px; margin-bottom: 8px; }
""",
     """  .staff { min-height: 107px; margin-bottom: 8px; }
  .staff-link { margin-bottom: 8px; }
  .staff.linked .staff-line { padding-left: 98px; }
  .line-tag { left: 13px; width: 80px; font-size: 14px; }
""")
edit('export', """// Snapshot the rendered score geometry.""",
     """// 1.77: the text a clipped label shows on screen: what fits its box, ending with an ellipsis.
function scoreFitText(node, value) {
  if (node.scrollWidth <= node.clientWidth) return value;
  const style = getComputedStyle(node), context = document.createElement('canvas').getContext('2d');
  if (!context) return value;
  context.font = style.fontWeight + ' ' + style.fontSize + ' ' + style.fontFamily;
  const chars = Array.from(value);
  while (chars.length > 1 && context.measureText(chars.join('') + '…').width > node.clientWidth) chars.pop();
  return chars.join('') + '…';
}

// Snapshot the rendered score geometry.""")
edit('export', """    // Sticky headers must use their natural row position, not the scrolled position.
    const rowRect = row.getBoundingClientRect(), headRect = head.getBoundingClientRect();""",
     """    // Sticky headers must use their natural row position, not the scrolled position. 1.77: a track that
    // breaks lines together draws no box of its own (display: contents); its line-link box gives that position.
    const rowRect = (row.closest('.staff-link') ?? row).getBoundingClientRect(), headRect = head.getBoundingClientRect();""")
edit('export', """      const marker=boundary.querySelector('.measure-marker');if(marker)addText(marker,marker.textContent);
    }
  }""",
     """      const marker=boundary.querySelector('.measure-marker');if(marker)addText(marker,marker.textContent);
    }
    // 1.77: tracks that break lines together: the brace joining each pair of lines and the name beside each line.
    for (const brace of row.querySelectorAll('.line-brace')) add(brace, '<rect width="100%" height="100%" rx="1.5" fill="#9fb3cc"/>');
    for (const tag of row.querySelectorAll('.line-tag')) addText(tag, scoreFitText(tag, tag.textContent));
  }""")
edit('i18n', """    'bar.unbreak': '取消换行（仅本音轨）',
""",
     """    'bar.unbreak': '取消换行（仅本音轨）',
    'bar.breakLinked': '在此换行（与「{track}」同步，只改显示）',
    'bar.unbreakLinked': '取消换行（与「{track}」同步）',
""")
edit('i18n', """    'bar.breakOff': '已取消「{track}」第 {bar} 小节前的换行。',
""",
     """    'bar.breakOff': '已取消「{track}」第 {bar} 小节前的换行。',
    'bar.breakOnLinked': '「{track}」与「{partner}」从第 {bar} 小节起同步换行，只改变显示，播放不受影响。',
    'bar.breakOffLinked': '已取消「{track}」与「{partner}」第 {bar} 小节前的换行。',
""")
edit('i18n', """    'track.clearBreaks': '清除本音轨换行',
""",
     """    'track.clearBreaks': '清除本音轨换行',
    'track.clearLinkedBreaks': '清除两轨换行',
    'track.linkUp': '与上方「{track}」同步换行',
    'track.linkDown': '与下方「{track}」同步换行',
    'track.unlinkLines': '取消与「{track}」同步换行',
    'track.linesLinked': '「{upper}」与「{lower}」已同步换行：两轨的行上下交替排列，换行位置保持一致，导出谱面相同。',
    'track.linesUnlinked': '「{upper}」与「{lower}」已取消同步换行，两轨各自保留现在的换行。',
""")
edit('i18n', """    'bar.unbreak': 'Remove Line Break (This Track)',
""",
     """    'bar.unbreak': 'Remove Line Break (This Track)',
    'bar.breakLinked': 'Line Break Here (With “{track}”, Display Only)',
    'bar.unbreakLinked': 'Remove Line Break (With “{track}”)',
""")
edit('i18n', """    'bar.breakOff': 'Removed the line break before measure {bar} of “{track}”.',
""",
     """    'bar.breakOff': 'Removed the line break before measure {bar} of “{track}”.',
    'bar.breakOnLinked': '“{track}” and “{partner}” now wrap together before measure {bar}. Display only; playback is unaffected.',
    'bar.breakOffLinked': 'Removed the line break before measure {bar} of “{track}” and “{partner}”.',
""")
edit('i18n', """    'track.clearBreaks': 'Clear Line Breaks (This Track)',
""",
     """    'track.clearBreaks': 'Clear Line Breaks (This Track)',
    'track.clearLinkedBreaks': 'Clear Line Breaks (Both Linked Tracks)',
    'track.linkUp': 'Sync Line Breaks with “{track}” Above',
    'track.linkDown': 'Sync Line Breaks with “{track}” Below',
    'track.unlinkLines': 'Stop Syncing Line Breaks with “{track}”',
    'track.linesLinked': '“{upper}” and “{lower}” now break lines together: their lines alternate and wrap at the same measures, on screen and in score exports.',
    'track.linesUnlinked': '“{upper}” and “{lower}” no longer break lines together; each keeps its current line breaks.',
""")

# ================================================================ Guide and about text
section('common')
edit('guide', """        <dt>轨道标题「⋯」</dt><dd>开始多选；向上／向下调整轨道顺序（首尾不能继续移动，配对轨道作为一组移动）；「复制本轨道」把该轨的全部内容（音符、左右手、小节与拍号、细分、速度、循环、换行、音色与混音设置）复制为新轨，副本名称加「副本」，放在该轨（或其 Bell／Drum 配对组）下方，可一次撤销；添加或取消当前小节的轨道循环；修改乐器、名称与说明；管理采样、清除该轨换行、静音／取消静音、打开混音、清空该轨音符或删除乐器。至少保留一条轨道；删除与清空按弹窗确认。</dd>""",
     """        <dt>轨道标题「⋯」</dt><dd>开始多选；向上／向下调整轨道顺序（首尾不能继续移动，配对轨道和同步换行的两轨作为一组移动）；「复制本轨道」把该轨的全部内容（音符、左右手、小节与拍号、细分、速度、循环、换行、音色与混音设置）复制为新轨，副本名称加「副本」，放在该轨（或其 Bell／Drum 配对组、同步换行的两轨）下方，副本不同步换行，可一次撤销；添加或取消当前小节的轨道循环；修改乐器、名称与说明；管理采样、清除该轨换行、与上方或下方相邻轨道同步换行或取消（见「同步换行」）、静音／取消静音、打开混音、清空该轨音符或删除乐器。至少保留一条轨道；删除与清空按弹窗确认。</dd>""")
edit('guide', """        <dt>小节边界竖线</dt><dd>可清空本节、复制本节、指定复制起点后再点终点复制连续小节、在边界插入、换行或取消换行、删除小节、设循环起止点、取消未完成的循环起点、移除相邻循环或改本节拍号。首尾边界不能换行，单轨最后一个小节不可删除。改拍号前先清理该节音符。</dd>""",
     """        <dt>小节边界竖线</dt><dd>可清空本节、复制本节、指定复制起点后再点终点复制连续小节、在边界插入、换行或取消换行、删除小节、设循环起止点、取消未完成的循环起点、移除相邻循环或改本节拍号。首尾边界不能换行，单轨最后一个小节不可删除；同步换行的两轨，在其中一轨换行或取消换行时另一轨随之相同。改拍号前先清理该节音符。</dd>
        <dt>同步换行（两轨交替排列）</dt><dd>在轨道标题「⋯」选「与上方『轨道名』同步换行」或「与下方『轨道名』同步换行」，把相邻的两条轨道锁定在一起，例如 Dununba 与它的 Bell。锁定后两轨的行上下交替排列：上轨第 1 行、下轨第 1 行、上轨第 2 行、下轨第 2 行……两轨的对应行紧挨在一起，每行左侧标出轨道名，并用竖线把每组两行连在一起，便于对照两件乐器的配合。锁定时，打开菜单的轨道有换行就把换行位置带给另一轨，没有换行就改用另一轨的换行。锁定后在任一轨换行、取消换行、插入或删除本轨小节，另一轨的换行位置随之相同；两轨小节数不同时，较长轨道多出的小节排在它自己的最后几行。两轨上下移动时作为一组；复制轨道得到的副本不同步换行；删除其中一轨即解除锁定。选「取消与『轨道名』同步换行」恢复各自独立，两轨保留当时的换行；「清除两轨换行」同时清除两轨的换行。每条轨道同时只能与一条相邻轨道同步换行。导出 JPG／PDF 谱面时两轨同样交替排列并标注轨道名。同步换行随鼓谱保存（旧版本打开时忽略此设置），只改变显示，播放不受影响。</dd>""")
edit('guide', """        <dt>导出谱面</dt><dd>选择 JPG 或 PDF 后点「生成」，完成后保存或分享。保留导出前缩放下的音符间距，显示拍号、速度和左右手标记；按最长轨道裁切并保留左右边距。长谱分为连续多页，先从左到右、再从上到下，JPG 文件名标注行列。拼接打印请使用 100% 实际尺寸，关闭「适合页面」。JPG 便于图片查看，PDF 便于打印；继续编辑请保留 .rhythm.json。</dd>""",
     """        <dt>导出谱面</dt><dd>选择 JPG 或 PDF 后点「生成」，完成后保存或分享。保留导出前缩放下的音符间距，显示拍号、速度和左右手标记，同步换行的两轨同样交替排列并标注轨道名；按最长轨道裁切并保留左右边距。长谱分为连续多页，先从左到右、再从上到下，JPG 文件名标注行列。拼接打印请使用 100% 实际尺寸，关闭「适合页面」。JPG 便于图片查看，PDF 便于打印；继续编辑请保留 .rhythm.json。</dd>""")
edit('guide_en', """    <dt>Track header ⋯</dt><dd>Start multi-selection, move the track up or down, duplicate the track with all of its content (notes, sticking, measures and meters, splits, tempo, loops, line breaks, sounds and mix; the copy is named with “copy” and appears below the track or its Bell/Drum pair, undoable in one step), toggle a loop for the current measure, edit instrument/name/details, manage samples, clear track line breaks, toggle mute, open the mixer, clear notes or remove the instrument. Paired tracks move together, and tracks at either end cannot move farther. Keep at least one track. Review confirmation prompts for deletion and clearing.</dd>""",
     """    <dt>Track header ⋯</dt><dd>Start multi-selection, move the track up or down, duplicate the track with all of its content (notes, sticking, measures and meters, splits, tempo, loops, line breaks, sounds and mix; the copy is named with “copy”, appears below the track, its Bell/Drum pair or its pair of linked tracks, does not sync line breaks with any track and is undoable in one step), toggle a loop for the current measure, edit instrument/name/details, manage samples, clear track line breaks, sync line breaks with the track above or below or stop syncing (see Synchronized line breaks), toggle mute, open the mixer, clear notes or remove the instrument. Paired tracks, and tracks that sync line breaks, move together, and tracks at either end cannot move farther. Keep at least one track. Review confirmation prompts for deletion and clearing.</dd>""")
edit('guide_en', """    <dt>Barline</dt><dd>Clear or copy the measure, mark a copy start and copy through a later barline, insert at the boundary, toggle a line break, delete, set or cancel loop boundaries, remove adjacent loops, or set the measure meter. Line breaks require an interior boundary. Keep at least one measure in each track. Clear the measure’s notes before changing its meter.</dd>""",
     """    <dt>Barline</dt><dd>Clear or copy the measure, mark a copy start and copy through a later barline, insert at the boundary, toggle a line break, delete, set or cancel loop boundaries, remove adjacent loops, or set the measure meter. Line breaks require an interior boundary. On two tracks that sync line breaks, adding or removing a line break on one does the same on the other. Keep at least one measure in each track. Clear the measure’s notes before changing its meter.</dd>
    <dt>Synchronized line breaks (alternating lines)</dt><dd>In a track header’s ⋯ menu, choose Sync Line Breaks with “…” Above or Sync Line Breaks with “…” Below to lock two neighbouring tracks together, for example Dununba and its Bell. Their lines then alternate: line 1 of the upper track, line 1 of the lower track, line 2 of the upper track, line 2 of the lower track, and so on, so matching lines sit right next to each other. Each line shows its track name on the left and a bar joins each pair of lines, which makes it easy to compare how the two instruments fit together. When you link them, the track whose menu you used passes its line breaks to the other; if it has none, it takes the other track’s. After that, adding or removing a line break, or inserting or deleting a measure in either track, gives the other the same line breaks; when the tracks have different lengths, the extra measures of the longer one stay on its own last lines. The two tracks move up and down together; a duplicated track does not sync line breaks; removing one of them ends the link. Choose Stop Syncing Line Breaks with “…” to make them independent again (both keep their current line breaks); Clear Line Breaks (Both Linked Tracks) clears both. A track syncs line breaks with one neighbour at a time. JPG and PDF score exports show the same alternating lines with track names. The link is saved with the score (older versions ignore it); it only changes the display, and playback is unaffected.</dd>""")
edit('guide_en', """    <dt>Export a score</dt><dd>Choose JPG or PDF, then Generate and save or share the result. Export preserves the current note spacing and includes meters, tempos and sticking. It crops to the longest track with left and right margins. Long scores are divided into continuous pages, left to right and then top to bottom; JPG filenames identify row and column. For tiled printing, use 100% actual size and disable Fit to Page. Use JPG for image viewing and PDF for printing. Keep a .rhythm.json copy for further editing.</dd>""",
     """    <dt>Export a score</dt><dd>Choose JPG or PDF, then Generate and save or share the result. Export preserves the current note spacing and includes meters, tempos and sticking; tracks that sync line breaks keep their alternating lines and track names. It crops to the longest track with left and right margins. Long scores are divided into continuous pages, left to right and then top to bottom; JPG filenames identify row and column. For tiled printing, use 100% actual size and disable Fit to Page. Use JPG for image viewing and PDF for printing. Keep a .rhythm.json copy for further editing.</dd>""")
edit('i18n', """    'help.aboutUpdate': '本版：新增「音色库」导出与导入：在「上传或管理预设…」面板或首页「⋯」中，把本机全部编号预设录音存为一个文件（.sounds.json）；删除软件、换设备或换浏览器后导入这个文件即可恢复，不用重新录音。上一版（1.75）：新增 iOS 应用（测试版，未签名 .ipa，用自己的 Apple ID 侧载安装）。',""",
     """    'help.aboutUpdate': '本版：新增「同步换行」：在轨道标题「⋯」中选择与上方或下方相邻的轨道同步换行，把两条轨道（如 Dununba 与它的 Bell）锁定在一起。两轨的行上下交替排列（上轨第 1 行、下轨第 1 行、上轨第 2 行、下轨第 2 行……），换行位置始终一致，每行左侧标注轨道名；导出 JPG／PDF 谱面同样成对排列，便于对照两件乐器的配合。上一版（1.76）：新增「音色库」导出与导入，删除软件或换设备后导入即可恢复编号预设录音。',""")
edit('i18n', """    'help.aboutUpdate': 'This release adds a sound library: Export Library in Upload or manage presets…, or Export Sound Library… in the Home ⋯ menu, saves every numbered preset recording on this device as one file (.sounds.json). After removing the app, or on another device or browser, import that file to restore the presets without recording them again. 1.75 added an iOS app (a test build: an unsigned .ipa you sideload with your own Apple ID).',""",
     """    'help.aboutUpdate': 'This release adds synchronized line breaks: in a track header’s ⋯ menu, sync line breaks with the track above or below to lock two neighbouring tracks (such as Dununba and its Bell) together. Their lines alternate (line 1 of each, then line 2 of each, …), always wrap at the same measures and show the track name beside each line; JPG and PDF score exports show the same pairs, so the two parts are easy to compare. 1.76 added a sound library: export every numbered preset recording as one file and import it after reinstalling or on another device.',""")

# ---------------------------------------------------------------- Version 1.76 -> 1.77 (released 2026-12-10)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
ANDROID_APP_VERSION_COUNT = 2
DATES = {}  # 1.77 is released on 2026-12-10 like 1.76: no date changes
ANDROID_DATE_COUNT = 0
OLD_DATE, NEW_DATE = '2026-12-10', '2026-12-10'
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.77 更新：新增「同步换行」：在轨道标题「⋯」中把相邻两条轨道（如 Dununba 与它的 Bell）锁定为同步换行，'
               '两轨的行上下交替排列、换行位置一致，每行标注轨道名；导出 JPG／PDF 谱面同样成对排列，便于对照两件乐器的配合。')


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
