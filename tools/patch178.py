"""RhythmDesk 1.77 -> 1.78: line breaks synchronized for groups of two or more neighbouring tracks.

Usage: python3 patch178.py WIN11_PACKAGE_DIR [ANDROID_INDEX_HTML [ANDROID_SOURCE_DIR]]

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

OLD, NEW = '1.77', '1.78'
FILES = {
    'app': 'app.js', 'i18n': 'i18n.js', 'model': 'model.js', 'style': 'style.css',
    'index': 'index.html', 'guide': 'help/guide.html', 'guide_en': 'help/guide.en.html',
}
# Android-only files in android/source (not in the Win11 package).
ANDROID_FILES = {'guide_android': 'guide-entries.json'}

EDITS = []
SECTION = None
SECTIONS = {  # requirement each edit belongs to (used by the handoff document)
    'groups': '需求 1：三条或更多轨道一起同步换行（同步换行组，组内各轨的行交替排列，导出谱面相同）',
    'common': '说明书与关于页同步',
}


def section(tag):
    global SECTION
    SECTION = tag


def edit(kind, old, new, count=1):
    EDITS.append((kind, old, new, SECTION, count))


# ================================================================ 1. Groups of tracks that break lines together
section('groups')
edit('model', """  // 1.77: two tracks that break lines together stay neighbours: their blocks join into one.
  return blocks.reduce((joined, block) => {
    const last = joined.at(-1)?.at(-1);
    if (last && last.lineLink === block[0].id && block[0].lineLink === last.id) joined.at(-1).push(...block);""",
     """  // 1.77: tracks that break lines together stay neighbours: their blocks join into one (1.78: every block
  // of the same line group).
  return blocks.reduce((joined, block) => {
    const last = joined.at(-1)?.at(-1);
    if (last && last.lineGroup !== undefined && last.lineGroup === block[0].lineGroup) joined.at(-1).push(...block);""")
edit('model', """// track or below its Bell/Drum pair. A copied Bell is not paired with any drum. 1.77: the copy goes below a
// pair of tracks that break lines together, and it does not break lines with any track.
""",
     """// track or below its Bell/Drum pair. A copied Bell is not paired with any drum. 1.77: the copy goes below a
// pair of tracks that break lines together (1.78: below the whole line group), and it does not break lines
// with any track.
""")
edit('model', """  delete copy.lineLink;
""",
     """  delete copy.lineGroup;
""")
edit('model', """// 1.77: two neighbouring tracks can break lines together (track.lineLink names the partner, on both tracks).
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
""",
     """// 1.77, 1.78: neighbouring tracks can break lines together. A line group is a run of two or more
// neighbouring tracks with the same track.lineGroup label; their lines alternate on screen and in score
// exports, and they keep the same line breaks. (1.77 linked only pairs, stored as track.lineLink, the
// partner's id; readProject turns such pairs into groups.)
function lineGroupOf(doc, track) {
  let first = doc.tracks.indexOf(track);
  if (first < 0 || track.lineGroup === undefined) return null;
  let last = first;
  while (doc.tracks[first - 1]?.lineGroup === track.lineGroup) first--;
  while (doc.tracks[last + 1]?.lineGroup === track.lineGroup) last++;
  return last > first ? doc.tracks.slice(first, last + 1) : null;
}

// Every line group, top to bottom.
function lineGroups(doc) {
  return doc.tracks.map(track => lineGroupOf(doc, track)).filter((group, index) => group?.[0] === doc.tracks[index]);
}

function newLineGroupLabel(doc) {
  let number = 1;
  while (doc.tracks.some(track => track.lineGroup === `g${number}`)) number++;
  return `g${number}`;
}

// A track left alone loses its label; a label used again further down (a group split by a track that left it)
// gets a new one there. Returns whether a label changed.
function restoreLineGroups(doc) {
  let changed = false;
  const seen = new Set();
  for (let index = 0; index < doc.tracks.length;) {
    const label = doc.tracks[index].lineGroup;
    let end = index + 1;
    if (label === undefined) {
      index = end;
      continue;
    }
    while (doc.tracks[end]?.lineGroup === label) end++;
    const run = doc.tracks.slice(index, end);
    if (run.length < 2) {
      delete run[0].lineGroup;
      changed = true;
    } else if (seen.has(label)) {
      const fresh = newLineGroupLabel(doc);
      for (const track of run) track.lineGroup = fresh;
      seen.add(fresh);
      changed = true;
    } else seen.add(label);
    index = end;
  }
  return changed;
}

// 1.77 files: two neighbouring tracks that name each other in track.lineLink become a line group.
function readLineLinks(doc) {
  doc.tracks.forEach((track, index) => {
    const next = doc.tracks[index + 1];
    if (next && track.lineLink === next.id && next.lineLink === track.id &&
        track.lineGroup === undefined && next.lineGroup === undefined) {
      track.lineGroup = next.lineGroup = newLineGroupLabel(doc);
    }
  });
  for (const track of doc.tracks) delete track.lineLink;
}

// Give every track of a group the same line breaks. The tracks are asked in `order` (the first leads): the
// break before a measure is taken from the first track in that order that has the measure, so a longer track
// keeps its own breaks after the end of the shorter ones. Returns whether a track changed.
function alignLineBreaks(doc, group, order = group) {
  const bars = new Map(group.map(track => [track, trackBars(doc, track)]));
  const breaks = new Map(group.map(track => [track, trackLineBreaks(doc, track)]));
  const shared = [];
  for (let bar = 1; bar < Math.max(...bars.values()); bar++) {
    if (breaks.get(order.find(track => bar < bars.get(track))).includes(bar)) shared.push(bar);
  }
  let changed = false;
  for (const track of group) {
    const next = shared.filter(bar => bar < bars.get(track));
    if (String(next) === String(breaks.get(track))) continue;
    setTrackLineBreaks(doc, track, next);
    changed = true;
  }
  return changed;
}

// After a change (before: the score just before it; none when a file is read): when exactly one track of a
// group changed its line breaks, it leads; otherwise the tracks lead from the top down. Returns whether a
// label was dropped or changed, or line breaks were copied.
function syncLineGroups(doc, before = null) {
  let changed = restoreLineGroups(doc);
  for (const group of lineGroups(doc)) {
    const moved = before ? group.filter(track => {
      const old = before.tracks.find(item => item.id === track.id);
      return !old || String(trackLineBreaks(before, old)) !== String(trackLineBreaks(doc, track));
    }) : [];
    const order = moved.length === 1 ? [moved[0], ...group.filter(track => track !== moved[0])] : group;
    if (alignLineBreaks(doc, group, order)) changed = true;
  }
  return changed;
}

// Link a track with its neighbour `other`; either may already be in a group, and the groups join. The track
// whose menu was used passes on its line breaks (its group's); without any it takes the other track's.
function linkTrackLines(doc, track, other) {
  const index = doc.tracks.indexOf(track), next = doc.tracks.indexOf(other);
  if (index < 0 || next < 0 || Math.abs(next - index) !== 1) return false;
  const mine = lineGroupOf(doc, track) ?? [track], theirs = lineGroupOf(doc, other) ?? [other];
  if (mine.includes(other)) return false;
  const order = trackLineBreaks(doc, track).length ? [track, ...mine.filter(item => item !== track), ...theirs]
    : [other, ...theirs.filter(item => item !== other), ...mine];
  const group = index < next ? [...mine, ...theirs] : [...theirs, ...mine];
  const label = group[0].lineGroup ?? group.at(-1).lineGroup ?? newLineGroupLabel(doc);
  for (const item of group) item.lineGroup = label;
  alignLineBreaks(doc, group, order);
  return true;
}

// The track leaves its group; the tracks above and below it stay groups where two or more remain together.
function leaveLineGroup(doc, track) {
  delete track.lineGroup;
  restoreLineGroups(doc);
}

function unlinkLineGroup(doc, track) {
  for (const item of lineGroupOf(doc, track) ?? []) delete item.lineGroup;
}
""")
edit('model', """    // 1.77: the partner of a track that breaks lines together (checked once every track is read).
    if (typeof track.lineLink === 'string' && /^[a-z0-9-]{1,40}$/i.test(track.lineLink)) part.lineLink = track.lineLink;
""",
     """    // 1.77: the partner of a track that breaks lines together; 1.78: the label of its line group (both checked
    // once every track is read).
    if (typeof track.lineLink === 'string' && /^[a-z0-9-]{1,40}$/i.test(track.lineLink)) part.lineLink = track.lineLink;
    if (typeof track.lineGroup === 'string' && /^[a-z0-9-]{1,40}$/i.test(track.lineGroup)) part.lineGroup = track.lineGroup;
""")
edit('model', """  restoreTrackPairs(doc);
  syncLineLinks(doc);
""",
     """  restoreTrackPairs(doc);
  readLineLinks(doc);
  syncLineGroups(doc);
""")

edit('app', """  // 1.77: tracks that break lines together get the same line breaks; when that touched another track, the
  // whole score is drawn again.
  const linked = syncLineLinks(doc, undoStack.at(-1));
""",
     """  // 1.77: tracks that break lines together get the same line breaks; when that touched another track, the
  // whole score is drawn again (1.78: line groups of any size).
  const linked = syncLineGroups(doc, undoStack.at(-1));
""")
edit('app', """// 1.77: whether a drawn track sits where its line link puts it: in a line-link box with its partner, or on
// its own. A track redrawn alone keeps its place there; otherwise the whole score is drawn again.
function lineLinkLayoutFits(track, row) {
  const box = row.parentElement?.classList.contains('staff-link') ? row.parentElement : null;
  const partner = lineLinkPartner(doc, track);
  if (!box || !partner) return !box && !partner;
  return [...box.children].some(node => node !== row && node.dataset.trackId === partner.id);
}
""",
     """// 1.77: whether a drawn track sits where its line link puts it: in a line-link box with exactly the tracks of
// its line group (1.78: two or more), or on its own. A track redrawn alone keeps its place there; otherwise
// the whole score is drawn again.
function lineLinkLayoutFits(track, row) {
  const box = row.parentElement?.classList.contains('staff-link') ? row.parentElement : null;
  const group = lineGroupOf(doc, track);
  if (!box || !group) return !box && !group;
  return String([...box.children].map(node => node.dataset.trackId)) === String(group.map(item => item.id));
}
""")
edit('app', """    // 1.77: two tracks that break lines together share one box. Below both headers their lines alternate
    // (upper line 1, lower line 1, upper line 2, …); each line shows the track name, a brace joins each pair.
    const partner = lineLinkPartner(doc, track);
    const upper = Boolean(partner) && doc.tracks.indexOf(track) < doc.tracks.indexOf(partner);
    if (partner) row.classList.add('linked', upper ? 'link-upper' : 'link-lower');
""",
     """    // 1.77: tracks that break lines together share one box (1.78: a line group of two or more). Below all
    // their headers the lines alternate (line 1 of each track, then line 2 of each, …); each line shows the
    // track name, and a brace joins the lines of one row.
    const linkGroup = lineGroupOf(doc, track);
    const member = linkGroup ? linkGroup.indexOf(track) : -1;
    const lineCounts = linkGroup?.map(item => trackLineBreaks(doc, item).length + 1);
    if (linkGroup) row.classList.add('linked', member === 0 ? 'link-upper' : 'link-lower');
""")
edit('app', """    if (partner) header.style.order = upper ? 0 : 1;
""",
     """    if (linkGroup) header.style.order = member;
""")
edit('app', """      if (partner) {
        node.style.order = 2 + lines.length * 2 + (upper ? 0 : 1);
""",
     """      if (linkGroup) {
        const index = lines.length, size = linkGroup.length;
        node.style.order = size + index * size + member;
        // The first and the last line of a row start and end its brace.
        if (!lineCounts.slice(0, member).some(count => count > index)) node.classList.add('row-first');
        if (!lineCounts.slice(member + 1).some(count => count > index)) node.classList.add('row-last');
""")
edit('app', """    if (partner && !previousRow) {
      if (upper) {
""",
     """    if (linkGroup && !previousRow) {
      if (member === 0) {
""")
edit('app', """  const partner = lineLinkPartner(doc, track);
  const position = doc.tracks.indexOf(track);
  const neighbours = [['track.linkUp', doc.tracks[position - 1]], ['track.linkDown', doc.tracks[position + 1]]]
    .filter(([, other]) => other);
""",
     """  const linkGroup = lineGroupOf(doc, track);
  const position = doc.tracks.indexOf(track);
  // 1.78: a track also links with a neighbour outside its line group; that neighbour's group joins in.
  const neighbours = [['track.linkUp', doc.tracks[position - 1]], ['track.linkDown', doc.tracks[position + 1]]]
    .filter(([, other]) => other && !linkGroup?.includes(other));
""")
edit('app', """    ...(partner ? [
      [t('track.clearLinkedBreaks'), () => {
        change(() => { setTrackLineBreaks(doc, track, []); setTrackLineBreaks(doc, partner, []); });
        renderScore();
      }, !trackLineBreaks(doc, track).length && !trackLineBreaks(doc, partner).length],
      [t('track.unlinkLines', {track: partner.name}), () => unlinkLines(track)]
    ] : [
      [t('track.clearBreaks'), () => { change(() => setTrackLineBreaks(doc, track, [])); renderScore(); }, !trackLineBreaks(doc, track).length],
      ...neighbours.map(([key, other]) => [t(key, {track: other.name}), () => linkLines(track, other), Boolean(other.lineLink)])
    ]),
""",
     """    ...(linkGroup ? [
      [linkGroup.length === 2 ? t('track.clearLinkedBreaks') : t('track.clearGroupBreaks', {count: linkGroup.length}), () => {
        change(() => { for (const item of linkGroup) setTrackLineBreaks(doc, item, []); });
        renderScore();
      }, !linkGroup.some(item => trackLineBreaks(doc, item).length)],
      ...(linkGroup.length === 2 ? [[t('track.unlinkLines', {track: linkGroup.find(item => item !== track).name}), () => unlinkLines(track)]] : [
        [t('track.leaveLines'), () => leaveLines(track)],
        [t('track.unlinkGroup', {count: linkGroup.length}), () => unlinkLines(track)]
      ])
    ] : [
      [t('track.clearBreaks'), () => { change(() => setTrackLineBreaks(doc, track, [])); renderScore(); }, !trackLineBreaks(doc, track).length]
    ]),
    ...neighbours.map(([key, other]) => [t(key, {track: other.name}), () => linkLines(track, other)]),
""")
edit('app', """  const broken = trackLineBreaks(doc, track).includes(bar);
  const partner = lineLinkPartner(doc, track);
""",
     """  const broken = trackLineBreaks(doc, track).includes(bar);
  const linkGroup = lineGroupOf(doc, track);
  const partner = linkGroup?.length === 2 ? linkGroup.find(item => item !== track) : null;
""")
edit('app', """    [partner ? t(broken ? 'bar.unbreakLinked' : 'bar.breakLinked', {track: partner.name}) : broken ? t('bar.unbreak') : t('bar.break'),
""",
     """    [partner ? t(broken ? 'bar.unbreakLinked' : 'bar.breakLinked', {track: partner.name})
      : linkGroup ? t(broken ? 'bar.unbreakGroup' : 'bar.breakGroup', {count: linkGroup.length})
      : broken ? t('bar.unbreak') : t('bar.break'),
""")
edit('app', """  // 1.77: on a track that breaks lines together the partner changes too (inside the partner's measures).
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
""",
     """  // 1.77: on a track that breaks lines together the other tracks of its line group change too (inside their
  // own measures; 1.78: groups of any size).
  const group = lineGroupOf(doc, track) ?? [];
  const others = group.filter(item => item !== track && trackLineBreaks(doc, item).includes(bar) === adding);
  if (others.length === 1) {
    notify(t(adding ? 'bar.breakOnLinked' : 'bar.breakOffLinked', {track: track.name, partner: others[0].name, bar: bar + 1}));
  } else if (others.length) {
    const tracks = trackNameList(group.filter(item => item === track || others.includes(item)));
    notify(t(adding ? 'bar.breakOnGroup' : 'bar.breakOffGroup', {tracks, bar: bar + 1}));
  } else notify(t(adding ? 'bar.breakOn' : 'bar.breakOff', {track: track.name, bar: bar + 1}));
}

// 1.78: track names for a notice: 「A」、「B」与「C」 or “A”, “B” and “C”.
function trackNameList(tracks) {
  const names = tracks.map(item => lang === 'zh' ? `「${item.name}」` : `“${item.name}”`);
  return names.length < 2 ? names.join('') :
    names.slice(0, -1).join(lang === 'zh' ? '、' : ', ') + (lang === 'zh' ? '与' : ' and ') + names.at(-1);
}

// 1.77: lock two neighbouring tracks so they break lines together (their lines alternate), or unlock them
// (1.78: the neighbour may be in a line group, which the track joins; a group can be unlocked as a whole).
// Display only, like line breaks: playback goes on.
function linkLines(track, other) {
  change(() => linkTrackLines(doc, track, other));
  renderScore();
  const group = lineGroupOf(doc, track) ?? [];
  if (group.length === 2) notify(t('track.linesLinked', {upper: group[0].name, lower: group[1].name}));
  else notify(t('track.groupLinked', {tracks: trackNameList(group)}));
}

function unlinkLines(track) {
  const group = lineGroupOf(doc, track);
  if (!group) return;
  change(() => unlinkLineGroup(doc, track));
  renderScore();
  if (group.length === 2) notify(t('track.linesUnlinked', {upper: group[0].name, lower: group[1].name}));
  else notify(t('track.groupUnlinked', {tracks: trackNameList(group)}));
}

// 1.78: one track leaves a group of three or more; the tracks above and below it stay groups where two or
// more remain together.
function leaveLines(track) {
  if (!lineGroupOf(doc, track)) return;
  change(() => leaveLineGroup(doc, track));
  renderScore();
  notify(t('track.groupLeft', {track: track.name}));
}
""")
edit('style', """.staff.link-lower .staff-line.wrapped-line { margin-top: 0; border-top: 0; }
.line-brace { position: absolute; left: 5px; width: 4px; border-radius: 2px; background: #9fb3cc; pointer-events: none; }
.link-upper .line-brace { top: 38px; bottom: 0; }
.link-lower .line-brace { top: 0; bottom: 6px; }
""",
     """/* 1.78: a row holds line n of every track in a line group; the dashed rule and gap only come before a row, and
   its brace runs from the first line's notes to the bottom of its last line. */
.staff.linked .staff-line.wrapped-line:not(.row-first) { margin-top: 0; border-top: 0; }
.line-brace { position: absolute; top: 0; bottom: 0; left: 5px; width: 4px; border-radius: 2px; background: #9fb3cc; pointer-events: none; }
.staff-line.row-first > .line-brace { top: 38px; }
.staff-line.row-last > .line-brace { bottom: 6px; }
""")
edit('i18n', """    'bar.unbreakLinked': '取消换行（与「{track}」同步）',
""",
     """    'bar.unbreakLinked': '取消换行（与「{track}」同步）',
    'bar.breakGroup': '在此换行（同步的 {count} 条轨道，只改显示）',
    'bar.unbreakGroup': '取消换行（同步的 {count} 条轨道）',
""")
edit('i18n', """    'bar.breakOffLinked': '已取消「{track}」与「{partner}」第 {bar} 小节前的换行。',
""",
     """    'bar.breakOffLinked': '已取消「{track}」与「{partner}」第 {bar} 小节前的换行。',
    'bar.breakOnGroup': '{tracks}从第 {bar} 小节起同步换行，只改变显示，播放不受影响。',
    'bar.breakOffGroup': '已取消{tracks}第 {bar} 小节前的换行。',
""")
edit('i18n', """    'track.linesUnlinked': '「{upper}」与「{lower}」已取消同步换行，两轨各自保留现在的换行。',
""",
     """    'track.linesUnlinked': '「{upper}」与「{lower}」已取消同步换行，两轨各自保留现在的换行。',
    'track.clearGroupBreaks': '清除同步的 {count} 条轨道的换行',
    'track.leaveLines': '退出同步换行（仅本轨）',
    'track.unlinkGroup': '取消全部 {count} 条轨道的同步换行',
    'track.groupLinked': '{tracks}已同步换行：各轨的行依次交替排列，换行位置保持一致，导出谱面相同。',
    'track.groupUnlinked': '{tracks}已取消同步换行，各轨保留现在的换行。',
    'track.groupLeft': '「{track}」已退出同步换行，保留现在的换行。',
""")
edit('i18n', """    'bar.unbreakLinked': 'Remove Line Break (With “{track}”)',
""",
     """    'bar.unbreakLinked': 'Remove Line Break (With “{track}”)',
    'bar.breakGroup': 'Line Break Here ({count} Synced Tracks, Display Only)',
    'bar.unbreakGroup': 'Remove Line Break ({count} Synced Tracks)',
""")
edit('i18n', """    'bar.breakOffLinked': 'Removed the line break before measure {bar} of “{track}” and “{partner}”.',
""",
     """    'bar.breakOffLinked': 'Removed the line break before measure {bar} of “{track}” and “{partner}”.',
    'bar.breakOnGroup': '{tracks} now wrap together before measure {bar}. Display only; playback is unaffected.',
    'bar.breakOffGroup': 'Removed the line break before measure {bar} of {tracks}.',
""")
edit('i18n', """    'track.linesUnlinked': '“{upper}” and “{lower}” no longer break lines together; each keeps its current line breaks.',
""",
     """    'track.linesUnlinked': '“{upper}” and “{lower}” no longer break lines together; each keeps its current line breaks.',
    'track.clearGroupBreaks': 'Clear Line Breaks ({count} Synced Tracks)',
    'track.leaveLines': 'Leave Synced Line Breaks (This Track)',
    'track.unlinkGroup': 'Stop Syncing Line Breaks for All {count} Tracks',
    'track.groupLinked': '{tracks} now break lines together: their lines alternate and wrap at the same measures, on screen and in score exports.',
    'track.groupUnlinked': '{tracks} no longer break lines together; each keeps its current line breaks.',
    'track.groupLeft': '“{track}” no longer syncs line breaks with its group and keeps its current line breaks.',
""")

# ================================================================ Guide and about text
section('common')
edit('guide', """（首尾不能继续移动，配对轨道和同步换行的两轨作为一组移动）""", """（首尾不能继续移动，配对轨道和同步换行的轨道作为一组移动）""")
edit('guide', """放在该轨（或其 Bell／Drum 配对组、同步换行的两轨）下方""", """放在该轨（或其 Bell／Drum 配对组、同步换行组）下方""")
edit('guide', """同步换行的两轨，在其中一轨换行或取消换行时另一轨随之相同。""", """同步换行的轨道，在其中一轨换行或取消换行时同组的其他轨道随之相同。""")
edit('guide', """        <dt>同步换行（两轨交替排列）</dt><dd>在轨道标题「⋯」选「与上方『轨道名』同步换行」或「与下方『轨道名』同步换行」，把相邻的两条轨道锁定在一起，例如 Dununba 与它的 Bell。锁定后两轨的行上下交替排列：上轨第 1 行、下轨第 1 行、上轨第 2 行、下轨第 2 行……两轨的对应行紧挨在一起，每行左侧标出轨道名，并用竖线把每组两行连在一起，便于对照两件乐器的配合。锁定时，打开菜单的轨道有换行就把换行位置带给另一轨，没有换行就改用另一轨的换行。锁定后在任一轨换行、取消换行、插入或删除本轨小节，另一轨的换行位置随之相同；两轨小节数不同时，较长轨道多出的小节排在它自己的最后几行。两轨上下移动时作为一组；复制轨道得到的副本不同步换行；删除其中一轨即解除锁定。选「取消与『轨道名』同步换行」恢复各自独立，两轨保留当时的换行；「清除两轨换行」同时清除两轨的换行。每条轨道同时只能与一条相邻轨道同步换行。导出 JPG／PDF 谱面时两轨同样交替排列并标注轨道名。同步换行随鼓谱保存（旧版本打开时忽略此设置），只改变显示，播放不受影响。</dd>""",
     """        <dt>同步换行（多轨交替排列）</dt><dd>在轨道标题「⋯」选「与上方『轨道名』同步换行」或「与下方『轨道名』同步换行」，把相邻的轨道锁定在一起，例如 Dununba 与它的 Bell。在组内最上或最下一轨的菜单中继续与相邻轨道同步换行，可把三条或更多轨道组成一组，例如 Kenkeni、Sangba、Dununba 与各自的 Bell；相邻轨道已在另一组时，两组合为一组。锁定后组内各轨的行依次交替排列：各轨的第 1 行、各轨的第 2 行……对应的行紧挨在一起，每行左侧标出轨道名，并用竖线把同一段的各行连在一起，便于对照各件乐器的配合。锁定时，打开菜单的轨道有换行就把换行位置带给组内其他轨道，没有换行就改用对方的换行。锁定后在任一轨换行、取消换行、插入或删除本轨小节，组内其他轨道的换行位置随之相同；各轨小节数不同时，较长轨道多出的小节排在它自己的最后几行。整组上下移动；复制轨道得到的副本不同步换行；删除组内一轨后，其余仍相邻的轨道继续同步，只剩一轨时解除。两轨一组时选「取消与『轨道名』同步换行」恢复各自独立；三轨以上时选「退出同步换行（仅本轨）」只让本轨退出（本轨上方、下方的轨道各自仍成组，只剩一轨的解除），或选「取消全部 N 条轨道的同步换行」；各轨保留当时的换行。「清除两轨换行」或「清除同步的 N 条轨道的换行」同时清除组内各轨的换行。导出 JPG／PDF 谱面时同样交替排列并标注轨道名。同步换行随鼓谱保存（旧版本打开时忽略此设置；1.77 保存的两轨同步可直接打开），只改变显示，播放不受影响。</dd>""")
edit('guide', """同步换行的两轨同样交替排列并标注轨道名；""", """同步换行的轨道同样交替排列并标注轨道名；""")
edit('guide_en', """appears below the track, its Bell/Drum pair or its pair of linked tracks,""", """appears below the track, its Bell/Drum pair or its group of linked tracks,""")
edit('guide_en', """On two tracks that sync line breaks, adding or removing a line break on one does the same on the other.""",
     """On tracks that sync line breaks, adding or removing a line break on one does the same on the others in its group.""")
edit('guide_en', """    <dt>Synchronized line breaks (alternating lines)</dt><dd>In a track header’s ⋯ menu, choose Sync Line Breaks with “…” Above or Sync Line Breaks with “…” Below to lock two neighbouring tracks together, for example Dununba and its Bell. Their lines then alternate: line 1 of the upper track, line 1 of the lower track, line 2 of the upper track, line 2 of the lower track, and so on, so matching lines sit right next to each other. Each line shows its track name on the left and a bar joins each pair of lines, which makes it easy to compare how the two instruments fit together. When you link them, the track whose menu you used passes its line breaks to the other; if it has none, it takes the other track’s. After that, adding or removing a line break, or inserting or deleting a measure in either track, gives the other the same line breaks; when the tracks have different lengths, the extra measures of the longer one stay on its own last lines. The two tracks move up and down together; a duplicated track does not sync line breaks; removing one of them ends the link. Choose Stop Syncing Line Breaks with “…” to make them independent again (both keep their current line breaks); Clear Line Breaks (Both Linked Tracks) clears both. A track syncs line breaks with one neighbour at a time. JPG and PDF score exports show the same alternating lines with track names. The link is saved with the score (older versions ignore it); it only changes the display, and playback is unaffected.</dd>""",
     """    <dt>Synchronized line breaks (alternating lines)</dt><dd>In a track header’s ⋯ menu, choose Sync Line Breaks with “…” Above or Sync Line Breaks with “…” Below to lock neighbouring tracks together, for example Dununba and its Bell. From the top or bottom track of a group, sync line breaks with the next track too to build a group of three or more, for example Kenkeni, Sangba, Dununba and their Bells; when that neighbour is already in another group, the two groups join. The lines of a group then alternate: line 1 of each track, then line 2 of each track, and so on, so matching lines sit right next to each other. Each line shows its track name on the left and a bar joins the lines of each row, which makes it easy to compare how the instruments fit together. When you link, the track whose menu you used passes its line breaks to the rest of the group; if it has none, it takes the other side’s. After that, adding or removing a line break, or inserting or deleting a measure in any track, gives the others in the group the same line breaks; when the tracks have different lengths, the extra measures of a longer one stay on its own last lines. A group moves up and down as one; a duplicated track does not sync line breaks; when one track of a group is removed, the remaining neighbours stay synced, and a track left alone is unlinked. In a group of two, choose Stop Syncing Line Breaks with “…” to make both independent again; in a larger group, choose Leave Synced Line Breaks (This Track) to take out one track (the tracks above and below it stay groups, and a track left alone is unlinked) or Stop Syncing Line Breaks for All N Tracks; every track keeps its current line breaks. Clear Line Breaks (Both Linked Tracks) or Clear Line Breaks (N Synced Tracks) clears the whole group. JPG and PDF score exports show the same alternating lines with track names. Groups are saved with the score (older versions ignore them; pairs saved by 1.77 open as groups of two); they only change the display, and playback is unaffected.</dd>""")
edit('i18n', """    'help.aboutUpdate': '本版：新增「同步换行」：在轨道标题「⋯」中选择与上方或下方相邻的轨道同步换行，把两条轨道（如 Dununba 与它的 Bell）锁定在一起。两轨的行上下交替排列（上轨第 1 行、下轨第 1 行、上轨第 2 行、下轨第 2 行……），换行位置始终一致，每行左侧标注轨道名；导出 JPG／PDF 谱面同样成对排列，便于对照两件乐器的配合。上一版（1.76）：新增「音色库」导出与导入，删除软件或换设备后导入即可恢复编号预设录音。',""",
     """    'help.aboutUpdate': '本版：「同步换行」可以把三条或更多相邻轨道组成一组（如 Kenkeni、Sangba、Dununba 与各自的 Bell）：在组内最上或最下一轨的「⋯」中继续与相邻轨道同步换行，各轨的行依次交替排列（各轨第 1 行、各轨第 2 行……），换行位置始终一致；可让一轨单独退出，或取消整组；导出 JPG／PDF 谱面同样按组排列。上一版（1.77）：新增「同步换行」，两条相邻轨道的行交替排列并标注轨道名。',""")
edit('i18n', """    'help.aboutUpdate': 'This release adds synchronized line breaks: in a track header’s ⋯ menu, sync line breaks with the track above or below to lock two neighbouring tracks (such as Dununba and its Bell) together. Their lines alternate (line 1 of each, then line 2 of each, …), always wrap at the same measures and show the track name beside each line; JPG and PDF score exports show the same pairs, so the two parts are easy to compare. 1.76 added a sound library: export every numbered preset recording as one file and import it after reinstalling or on another device.',""",
     """    'help.aboutUpdate': 'This release lets synchronized line breaks join three or more neighbouring tracks in one group (such as Kenkeni, Sangba, Dununba and their Bells): from the top or bottom track of a group, sync line breaks with the next track as well, and the lines of all its tracks alternate (line 1 of each, then line 2 of each, …) and always wrap at the same measures. One track can leave the group, or the whole group can be unlinked; JPG and PDF score exports show the same groups. 1.77 added synchronized line breaks for two neighbouring tracks, with alternating lines and track names.',""")

# ---------------------------------------------------------------- Version 1.77 -> 1.78 (released 2026-12-10)
VERSION_FILES = {'app': 2, 'index': 1, 'guide': 2, 'guide_en': 1}  # Win11 file: version strings
ANDROID_VERSION_COUNT = 6
ANDROID_APP_VERSION_COUNT = 2
DATES = {}  # 1.78 is released on 2026-12-10 like 1.77: no date changes
ANDROID_DATE_COUNT = 0
OLD_DATE, NEW_DATE = '2026-12-10', '2026-12-10'
# Package files outside source/ui: (path, occurrences of the old version).
PACKAGE_FILES = [('source/build_web.py', 1), ('source/iphone-offline/install.html', 5),
                 ('source/iphone-offline/local-fallback.html', 3), ('source/iphone-offline/sw.js', 1),
                 ('source/iphone-offline/Readme.txt', 4)]
README_LINE = ('1.78 更新：「同步换行」支持三条或更多相邻轨道组成一组（如 Kenkeni、Sangba、Dununba 与各自的 Bell），'
               '各轨的行依次交替排列、换行位置一致；可让一轨单独退出或取消整组，导出 JPG／PDF 谱面同样按组排列。')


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
