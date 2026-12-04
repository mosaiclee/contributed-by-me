function openTempoEditor(track = null, bar = null, group = null) {
  closePopups();
  const measure = bar === null ? null : trackGrid(doc, track).measures[bar];
  const panel = document.createElement('dialog'); panel.className = 'tempo-editor';
  const form = document.createElement('form'); form.className = 'tempo-form';
  const title = document.createElement('h3'); title.textContent = t(track ? (bar === null ? 'tempo.track' : group === null ? 'tempo.measure' : 'tempo.group') : 'tempo.score');
  const controls = document.createElement('div'); controls.className = 'tempo-controls';
  const ratio = tempoRatioFor(track, measure, group ?? 0);
  const mixed = measure && group === null &&
    measure.beats.some((_, index) => tempoRatioFor(track, measure, index) !== ratio);
  const initial = roundedTempo(doc.bpm * ratio);
  const min = track ? roundedTempo(doc.bpm * MIN_TEMPO_RATIO) : BPM_MIN;
  const max = track ? roundedTempo(doc.bpm * MAX_TEMPO_RATIO) : BPM_MAX;
  const input = document.createElement('input');
  input.type = 'number';
  input.inputMode = 'decimal';
  input.step = '0.001';
  input.min = min;
  input.max = max;
  input.required = !mixed;
  input.setAttribute('aria-label', 'BPM');
  if (mixed) input.placeholder = t('tempo.mixed');
  else input.value = initial;
  // 1.71: ±0.001 buttons and a slider for the three decimals; they edit the box, Done saves.
  const fine = fineTempoControls({
    read: () => Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial,
    write: value => { input.value = value; }, min, max
  });
  input.addEventListener('input', fine.sync);
  const bump = delta => {
    const value = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial;
    input.value = roundedTempo(clamp(value + delta, min, max));
    fine.sync();
  };
  controls.append(button('−', () => bump(-1)), input, button('+', () => bump(1)));
  const apply = () => {
    if (mixed && input.value === '' && !input.validity.badInput) { panel.close(); return; }
    const bpm = input.valueAsNumber;
    if (!input.reportValidity() || !validTempoPrecision(bpm) || !inRange(bpm, min, max)) return;
    // 1.71: confirming the value shown is not an adjustment. A measure, group or track that follows another
    // tempo keeps following it, and a locked ratio is never re-derived from its rounded readout.
    if (!mixed && bpm === initial) { panel.close(); return; }
    if (!track) {
      setScoreTempo(bpm);
    } else {
      // A manual edit locks a fresh ratio to the score tempo of this moment. Later score or other local edits
      // never change it, so the local BPM always follows that first ratio and rounding never accumulates.
      const editedRatio = clamp(bpm / doc.bpm, MIN_TEMPO_RATIO, MAX_TEMPO_RATIO);
      const values = measure?.tempoRatios;
      const unchanged = bar === null ? track.tempoRatio === editedRatio :
        group === null ? values?.every(value => value === editedRatio) : values?.[group] === editedRatio;
      if (!unchanged) change(() => {
        if (bar === null) track.tempoRatio = editedRatio;
        else {
          track.measures = structuredClone(trackGrid(doc, track).measures);
          const target = track.measures[bar];
          target.tempoRatios ??= Array(target.beats.length).fill(null);
          if (group === null) target.tempoRatios.fill(editedRatio);
          else target.tempoRatios[group] = editedRatio;
        }
      }, true);
    }
    panel.close();
  };
  const actions = document.createElement('div'); actions.className = 'tempo-actions';
  const cancel = button(t('dialog.cancel'), () => panel.close(), 'tempo-cancel');
  const confirm = document.createElement('button'); confirm.type = 'submit'; confirm.className = 'tempo-confirm';
  confirm.textContent = t('dialog.done');
  actions.append(cancel, confirm);
  form.append(title, controls, fine.node, actions);
  form.addEventListener('submit', event => { event.preventDefault(); apply(); });
  panel.append(form);
  panel.addEventListener('close', () => panel.remove(), {once:true});
  document.body.append(panel); panel.showModal();
  // Opened by a hold or a double-tap: keep the dialog's buttons away from that point.
  const frame = panel.getBoundingClientRect();
  const placed = {left: frame.left, top: frame.top, width: frame.width, height: frame.height};
  const box = clearOfMenuHold(placed, {left: 8, top: 8, right: innerWidth - 8, bottom: innerHeight - 8});
  if (box !== placed) Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', left: box.left + 'px', top: box.top + 'px'});
  keepAboveKeyboard(panel, input, controls);
}

// 1.72: touching the BPM box brings up the on-screen keyboard over the lower part of the screen, and the
// Android app's window is not made smaller for it. So the dialog moves to the top of the screen and keeps
// itself above the keyboard: inside the visible area when the browser reports a smaller one (iPhone,
// Chrome), otherwise above a keyboard of usual size. It stays up until it closes; moving back when the
// keyboard hides could put another button under a finger that is tapping Done. Mouse clicks change nothing.
const KEYBOARD_GAP = 8;                                  // px kept free above the dialog and above the keyboard
const KEYBOARD_SHARE = {portrait: 0.45, landscape: 0.6}; // page height taken by a keyboard nobody reports
const KEYBOARD_REPORTED = 0.85;                          // a visible height below this share of the page is a keyboard
const KEYBOARD_MIN_ROOM = 96;                            // the dialog never gets shorter than this (px)

function keepAboveKeyboard(panel, input, keep = input) {
  const view = window.visualViewport;
  let fullWidth = innerWidth, fullHeight = innerHeight, lifted = false, room = null, touch = false;
  const fit = () => {
    // Turning the screen gives a new full page height.
    if (innerWidth !== fullWidth) { fullWidth = innerWidth; fullHeight = innerHeight; }
    if (!lifted || !panel.open) return;
    const top = view?.offsetTop ?? 0;
    const seen = Math.min(innerHeight - top, view?.height ?? innerHeight);
    const share = innerHeight > innerWidth ? KEYBOARD_SHARE.portrait : KEYBOARD_SHARE.landscape;
    const bottom = seen < fullHeight * KEYBOARD_REPORTED ? top + seen : Math.min(top + seen, fullHeight * (1 - share));
    const next = Math.max(KEYBOARD_MIN_ROOM, Math.floor(bottom - top - 2 * KEYBOARD_GAP));
    const left = (view?.offsetLeft ?? 0) + ((view?.width ?? innerWidth) - panel.offsetWidth) / 2;
    Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', maxHeight: next + 'px',
      left: Math.max(KEYBOARD_GAP, Math.round(left)) + 'px', top: Math.round(top + KEYBOARD_GAP) + 'px'});
    if (next === room) return;
    room = next;
    // A shortened dialog scrolls so the BPM box and its −/+ buttons stay in sight.
    const frame = panel.getBoundingClientRect(), row = keep.getBoundingClientRect();
    const shown = frame.top + panel.clientHeight;
    if (row.bottom > shown) panel.scrollTop += row.bottom - shown;
    else if (row.top < frame.top) panel.scrollTop -= frame.top - row.top;
  };
  const lift = () => { lifted = true; fit(); };
  input.addEventListener('pointerdown', event => { touch = event.pointerType !== 'mouse'; });
  // After the tap's own mouseup and click, so they still land on the box.
  input.addEventListener('focus', () => { if (touch || matchMedia('(pointer: coarse)').matches) setTimeout(lift); });
  // Touching the box again after the keyboard was put away brings the keyboard back without a new focus.
  input.addEventListener('click', () => { if (touch) lift(); });
  view?.addEventListener('resize', fit);
  view?.addEventListener('scroll', fit);
  addEventListener('resize', fit);
  panel.addEventListener('close', () => {
    view?.removeEventListener('resize', fit);
    view?.removeEventListener('scroll', fit);
    removeEventListener('resize', fit);
  }, {once: true});
}

function setScoreTempo(bpm) {
  if (bpm === doc.bpm) return;
  change(() => { doc.bpm = bpm; });
  syncTempo();
}

// 1.71: fine tempo controls. Two ±0.001 BPM buttons (hold to repeat) around a slider for the three decimals
// (0–999 thousandths); the whole BPM stays. Used in the Swing panel and in every tempo dialog.
const FINE_TEMPO_DELAY_MS = 400;
const FINE_TEMPO_REPEAT_MS = 60;
const tempoThousandths = value => Math.round((value - Math.floor(value)) * 1000) % 1000;

function fineStepButton(text, labelKey, step, start, end) {
  const node = document.createElement('button');
  node.type = 'button';
  node.className = 'tempo-fine-step';
  node.textContent = text;
  node.title = t(labelKey);
  node.dataset.i18nTitle = labelKey;
  node.setAttribute('aria-label', t(labelKey));
  node.dataset.i18nAria = labelKey;
  let delay, repeat;
  const stop = () => {
    if (delay === undefined) return;
    clearTimeout(delay);
    clearInterval(repeat);
    delay = repeat = undefined;
    end();
  };
  node.addEventListener('pointerdown', event => {
    if (event.button !== 0 || delay !== undefined) return;
    start();
    step();
    delay = setTimeout(() => { repeat = setInterval(step, FINE_TEMPO_REPEAT_MS); }, FINE_TEMPO_DELAY_MS);
  });
  for (const type of ['pointerup', 'pointercancel', 'pointerleave']) node.addEventListener(type, stop);
  // Enter, Space and assistive technology click without a pointer: one step each.
  node.addEventListener('click', event => {
    if (event.detail !== 0) return;
    start();
    step();
    end();
  });
  node.addEventListener('contextmenu', event => event.preventDefault());
  return node;
}

function fineTempoControls({read, write, min, max, start = () => {}, end = () => {}}) {
  const node = document.createElement('div');
  node.className = 'tempo-fine';
  const label = document.createElement('div');
  label.className = 'tempo-fine-label';
  const name = document.createElement('span');
  name.dataset.i18n = 'tempo.fine';
  name.textContent = t('tempo.fine');
  const shown = document.createElement('output');
  label.append(name, ' ', shown);
  const range = document.createElement('input');
  range.type = 'range';
  range.className = 'tempo-fine-range';
  range.min = '0';
  range.max = '999';
  range.step = '1';
  range.dataset.i18nAria = 'tempo.fineRange';
  range.setAttribute('aria-label', t('tempo.fineRange'));
  const sync = () => {
    const part = tempoThousandths(read());
    if (range.valueAsNumber !== part) range.value = part;
    shown.textContent = '.' + String(part).padStart(3, '0');
  };
  const set = value => {
    const next = roundedTempo(clamp(value, min, max));
    if (next !== read()) write(next);
    sync();
  };
  const step = delta => () => set(read() + delta);
  range.addEventListener('input', () => {
    start();
    set(Math.floor(read()) + range.valueAsNumber / 1000);
  });
  range.addEventListener('change', end);
  const row = document.createElement('div');
  row.className = 'tempo-fine-row';
  row.append(fineStepButton('−0.001', 'tempo.fineMinus', step(-.001), start, end), range,
    fineStepButton('+0.001', 'tempo.finePlus', step(.001), start, end));
  node.append(label, row);
  sync();
  return {node, sync};
}

// 1.71: the Swing panel slider moves whole BPM and keeps the decimals (within one drag, also past 360 and back).
let swingDrag;
bindRange(el.swingBpm, value => {
  if (swingDrag?.bpm !== doc.bpm) swingDrag = {fraction: roundedTempo(doc.bpm - Math.floor(doc.bpm))};
  doc.bpm = swingDrag.bpm = roundedTempo(clamp(value + swingDrag.fraction, BPM_MIN, BPM_MAX));
  syncTempo();
}, () => {
  swingDrag = undefined;
  syncVersion(doc);
});

// The fine row below it: a hold or a slider drag is one undo step.
let fineTempoBefore;
const scoreFineTempo = fineTempoControls({
  read: () => doc.bpm,
  write: value => { doc.bpm = value; syncTempo(); },
  min: BPM_MIN, max: BPM_MAX,
  start: () => { fineTempoBefore ??= structuredClone(doc); },
  end: () => {
    const previous = fineTempoBefore;
    fineTempoBefore = undefined;
    if (!previous || previous.bpm === doc.bpm) return;
    record(previous);
    syncVersion(doc);
    persist();
  }
});
el.swingBpm.after(scoreFineTempo.node);
// syncTempo() (in app.js, which each platform has its own copy of) rewrites the BPM readout whenever the
// score tempo changes: dragging, −/+, the dialog, undo, opening a score. Follow it here: the slider shows
// the whole BPM (a range input would round 120.6 up to 121) and the fine row shows the decimals.
const showScoreTempoParts = () => {
  const whole = Math.floor(doc.bpm);
  if (el.swingBpm.valueAsNumber !== whole) el.swingBpm.value = whole;
  scoreFineTempo.sync();
};
new MutationObserver(showScoreTempoParts).observe(el.swingBpmLabel, {childList: true, characterData: true, subtree: true});
showScoreTempoParts();

el.swingBpmLabel.addEventListener('click', () => openTempoEditor());
for (const [id, delta] of [['tempoMinus', -1], ['tempoPlus', 1]]) {
  el[id].addEventListener('click', () => {
    setScoreTempo(roundedTempo(clamp(doc.bpm + delta, BPM_MIN, BPM_MAX)));
  });
}
