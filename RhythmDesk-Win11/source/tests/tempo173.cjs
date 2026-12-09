// Exercise the score reader, clock, playhead events and export scheduler from a built editor.
// Only the audio device and encoder are replaced; recorded onsets are measured in seconds.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function section(source, start, end) {
  const first = source.indexOf(start);
  const last = source.indexOf(end, first + start.length);
  assert(first >= 0 && last > first, start);
  return source.slice(first, last);
}
function near(actual, expected) {
  assert(Math.abs(actual - expected) < 1e-9, `${actual} != ${expected}`);
}

async function check(file) {
  const page = fs.readFileSync(file, 'utf8');
  const code = [...page.matchAll(/<script(?:\s[^>]*)?>([\s\S]*?)<\/script>/g)]
    .map(match => match[1]).find(script => script.includes('class Transport {'));
  const hits = [];
  const ctx = vm.createContext({
    structuredClone, t: key => key, SAMPLE_RATE: 44100,
    percussionBuffers: () => ({}), makeMix: () => ({input: {}}),
    makeChannel: () => ({gain: {}}), applyMix() {},
    strike(context, gain, buffers, track, stroke, time) {
      hits.push({id: track.id, stroke, time});
      return [];
    },
    OfflineAudioContext: class {
      constructor(channels, length) { this.length = length; }
      async startRendering() { return {}; }
    },
    assemblePCM: (buffer, total, cycle) => ({total, cycle}),
  });
  const run = js => vm.runInContext(js, ctx);
  run(section(code, 'const FORMAT =', 'const instrumentPresets ='));
  run(section(code, 'class PlaybackCursor {', 'function assemblePCM('));
  const m = ctx;
  const doc = m.makeProject(4, 2, '4/4');
  const track = doc.tracks[0];
  const reference = m.makeTrack(doc, 'djembe');
  doc.tracks.push(reference);
  doc.bpm = 120;
  track.tempoRatio = 90 / doc.bpm;
  track.measures = m.trackGrid(doc, track).measures;
  const localRatio = 180.125 / doc.bpm;
  track.measures[0].tempoRatios = [localRatio, localRatio];
  track.measures[1].tempoRatios = [null, 1];
  m.syncVersion(doc);
  assert.equal(doc.version, 10);
  const initial = m.trackTiming(doc, track, true).ticks;
  const second = m.trackTiming(doc, reference, true).ticks;
  for (const bpm of [360, 20, 120.001, 222.999, 360, 120]) {
    doc.bpm = bpm;
    m.syncVersion(doc);
    const copy = m.readProject(JSON.parse(JSON.stringify(doc)));
    const restored = copy.tracks[0];
    assert.equal(copy.version, Number.isInteger(bpm) ? 10 : 11);
    assert.equal(copy.bpm, bpm);
    assert.equal(restored.measures[0].tempoRatios[0], localRatio);
    assert.equal(m.effectiveTempo(copy, restored, restored.measures[0], 0), bpm * localRatio);
    assert.equal(m.effectiveTempo(copy, restored, restored.measures[1], 0), bpm * .75);
    assert.equal(m.effectiveTempo(copy, restored, restored.measures[1], 1), bpm);
    assert.equal(m.effectiveTempo(copy, copy.tracks[1]), bpm);
    const live = m.trackTiming(copy, restored, true);
    assert.deepEqual(live.ticks, initial);
    assert.deepEqual(m.trackTiming(copy, copy.tracks[1], true).ticks, second);
    near(run('playbackSeconds')(live.ticks[4], bpm), 120 / (bpm * localRatio));
  }
  const bare = m.makeProject(4, 1, '4/4');
  m.syncVersion(bare); assert.equal(bare.version, 3);
  for (const bpm of [19.999, 360.001, 120.0001, Infinity, null, '120.125']) {
    assert.throws(() => m.readProject({...bare, bpm}));
  }
  for (const bpm of [20, 20.001, 359.999, 360]) {
    bare.bpm = bpm; m.syncVersion(bare);
    assert.equal(m.readProject(bare).bpm, bpm);
  }
  // Existing v10 extremes stay exact, even below 20 or above 360.
  for (const [bpm, ratio, expected] of [[20, 1/18, 20/18], [360, 18, 6480]]) {
    doc.bpm = bpm;
    track.measures[0].tempoRatios[0] = ratio;
    near(m.effectiveTempo(doc, track, track.measures[0], 0), expected);
    assert.equal(m.readProject(doc).tracks[0].measures[0].tempoRatios[0], ratio);
  }
  // 1.71: a ratio locked by a manual edit stays exact through any number of score changes and edits
  // of other measures, so the local readout returns to the typed value whenever the score does.
  const lockDoc = m.makeProject(4, 2, '4/4');
  const lockTrack = lockDoc.tracks[0];
  lockDoc.bpm = 97.3;
  lockTrack.measures = m.trackGrid(lockDoc, lockTrack).measures;
  const typed = 123.457;
  const locked = run('clamp')(typed / lockDoc.bpm, run('MIN_TEMPO_RATIO'), run('MAX_TEMPO_RATIO'));
  lockTrack.measures[0].tempoRatios = [locked, locked];
  let seed = 7;
  const random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  for (let i = 0; i < 5000; i++) {
    lockDoc.bpm = m.roundedTempo(20 + random() * 340);
    const other = m.roundedTempo(lockDoc.bpm * (.5 + random()));
    lockTrack.measures[1].tempoRatios = [other / lockDoc.bpm, other / lockDoc.bpm];
    assert.equal(m.roundedTempo(m.effectiveTempo(lockDoc, lockTrack, lockTrack.measures[1], 0)), other);
    m.syncVersion(lockDoc);
    const saved = m.readProject(JSON.parse(JSON.stringify(lockDoc)));
    assert.equal(saved.tracks[0].measures[0].tempoRatios[0], locked);
    near(m.effectiveTempo(saved, saved.tracks[0], saved.tracks[0].measures[0], 0), lockDoc.bpm * locked);
  }
  lockDoc.bpm = 97.3;
  assert.equal(lockTrack.measures[0].tempoRatios[0], locked);
  assert.equal(m.roundedTempo(m.effectiveTempo(lockDoc, lockTrack, lockTrack.measures[0], 1)), typed);
  // 1.71: 8/8 (groups of 8 cells) and 12/8 (four groups of 3) are saved as version 12, whether used as the
  // score meter, a measure meter or a group meter, and read back unchanged. Other scores keep their version.
  // Values made in the page's realm: compare as JSON.
  const same = (actual, expected) => assert.equal(JSON.stringify(actual), JSON.stringify(expected));
  for (const [meter, beats] of [['8/8', [8, 8]], ['12/8', [3, 3, 3, 3]]]) {
    const score = m.makeProject(3, 1, meter);
    same(score.beats, beats);
    assert.equal(score.tracks[0].cells.length, beats.reduce((sum, size) => sum + size));
    m.syncVersion(score);
    assert.equal(score.version, 12);
    score.bpm = 123.457;
    m.syncVersion(score);
    assert.equal(score.version, 12);
    const copy = m.readProject(JSON.parse(JSON.stringify(score)));
    same([copy.meter, copy.beats, copy.version, copy.bpm], [meter, beats, 12, 123.457]);
    const reset = m.makeProject(4, 1, '4/4');
    m.resetScoreMeter(reset, meter);
    m.syncVersion(reset);
    same([reset.meter, reset.beats, reset.version], [meter, beats, 12]);
    // One measure of a 4/4 score in the new meter.
    const mixed = m.makeProject(4, 2, '4/4');
    const lane = mixed.tracks[0];
    const grid = m.trackGrid(mixed, lane);
    const changed = m.measureMeterChange(lane, grid, 1, meter);
    lane.measures = grid.measures.slice();
    lane.measures[1] = changed.measure;
    lane.cells.splice(grid.barSteps[1], grid.barSteps[2] - grid.barSteps[1], ...changed.cells);
    m.syncVersion(mixed);
    assert.equal(mixed.version, 12);
    const back = m.readProject(JSON.parse(JSON.stringify(mixed)));
    same([back.version, back.tracks[0].measures[1].meter, back.tracks[0].measures[1].beats], [12, meter, beats]);
    // A group meter.
    const grouped = m.makeProject(4, 1, '4/4');
    const groupLane = grouped.tracks[0];
    groupLane.measures = m.trackGrid(grouped, groupLane).measures;
    groupLane.measures[0].beats[1] = beats[0];
    groupLane.measures[0].groupMeters = [null, meter];
    groupLane.cells.splice(4, 4, ...Array(beats[0]).fill(null));
    m.syncVersion(grouped);
    assert.equal(grouped.version, 12);
    assert.equal(m.readProject(JSON.parse(JSON.stringify(grouped))).tracks[0].measures[0].groupMeters[1], meter);
    // A timed span of the new meter.
    const spanned = m.makeProject(4, 1, '4/4');
    m.changeTrackSpanMeter(spanned, spanned.tracks[0], 0, 2, meter);
    m.syncVersion(spanned);
    assert.equal(spanned.version, 12);
    m.readProject(JSON.parse(JSON.stringify(spanned)));
    // Clearing the meter again returns to the older versions.
    m.resetScoreMeter(spanned, '6/8');
    m.syncVersion(spanned);
    assert.equal(spanned.version, 3);
  }
  assert.throws(() => m.readProject({...bare, version: 13}));
  // The rendered BPM and note spacing apply the same overrides as the WAV / real-time schedulers.
  const song = m.makeProject(4, 1, '4/4');
  const lead = song.tracks[0];
  song.bpm = 360;
  lead.measures = m.trackGrid(song, lead).measures;
  lead.measures[0].tempoRatios = [localRatio, 1];
  lead.cells.fill('B');
  const quarterGroup = (120 / 540.375) / 4;
  const groupDuration = quarterGroup * 4;
  const times = [0, quarterGroup, 2*quarterGroup, 3*quarterGroup, groupDuration,
    groupDuration + 1/12, groupDuration + 2/12, groupDuration + 3/12];
  const {cycle} = await m.exportBacking(song, 1, 'wav');
  assert.equal(cycle, Math.round((groupDuration + 1/3) * 44100));
  for (const [i, time] of times.entries()) near(hits[i].time, time);
  hits.length = 0;
  const Transport = run('Transport');
  const engine = new Transport(() => {}, err => {throw err}, () => {});
  const timing = m.trackTiming(song, lead, true);
  const path = new (run('PlaybackCursor'))(0, 8, []);
  const lane = {track: lead, ticks: timing.ticks, path, nextTick: 0, queue: [], step: -1,
    stepGroups: Array.from({length:8}, (_,i) => i<4 ? {from:0,to:4} : {from:4,to:8})};
  Object.assign(engine, {doc: song, running:true, scheduledUntil:0, lanes:[lane], context:{currentTime:0},
    tempos:[{time:0,tick:0,bpm:360}], channels:new Map([[lead.id,{gain:{}}]])});
  engine.scheduleLane(lane, 0);
  for (let i = 0; i < hits.length; i++) near(hits[i].time, times[i]);
  const queued = lane.queue.map(e => e.when);
  const before = engine.scheduledUntil;
  const nextStep = hits.length;
  const oldOriginTick = before * 360 * run('TICKS_PER_PULSE') / 60;
  song.bpm = 120.001;
  engine.setTempo(song.bpm);
  assert.strictEqual(lane.ticks, timing.ticks);
  assert.deepEqual(lane.queue.map(e => e.when), queued);
  near(lane.queue[0].group.tempos.at(-1).tick, oldOriginTick);
  engine.context.currentTime = .8;
  engine.scheduleLane(lane, .8);
  assert(hits.length > nextStep);
  near(hits[nextStep].time, before + 60 * (timing.ticks[nextStep]-oldOriginTick)/(run('TICKS_PER_PULSE')*song.bpm));
  engine.advancePlayhead(quarterGroup * 2 + .00001);
  assert.equal(lane.step, 2);
  engine.context.currentTime = quarterGroup * 2;
  near(engine.playheadGroupMotion(lead.id).progress, .5);
  console.log('PASS proportional local BPM, tempo inheritance, raw ratios, locked ratios (5000 changes), 8/8 and 12/8 as v12, v10/v11/v12 round trip, decimal validation, live clock and audio-export onsets:', require('node:path').basename(file));
}
(async () => {
  assert(process.argv.length >= 3, 'Pass a built editor HTML file.');
  for (const file of process.argv.slice(2)) await check(file);
})().catch(error => {console.error(error); process.exitCode = 1;});
