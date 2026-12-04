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
  const bump = delta => {
    const value = Number.isFinite(input.valueAsNumber) ? input.valueAsNumber : initial;
    input.value = roundedTempo(clamp(value + delta, min, max));
  };
  controls.append(button('−', () => bump(-1)), input, button('+', () => bump(1)));
  const apply = () => {
    if (mixed && input.value === '' && !input.validity.badInput) { panel.close(); return; }
    const bpm = input.valueAsNumber;
    if (!input.reportValidity() || !validTempoPrecision(bpm) || !inRange(bpm, min, max)) return;
    if (!track) {
      setScoreTempo(bpm);
    } else {
      // Keep the exact stored ratio when a rounded readout was simply confirmed.
      const editedRatio = !mixed && bpm === initial ? ratio :
        clamp(bpm / doc.bpm, MIN_TEMPO_RATIO, MAX_TEMPO_RATIO);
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
  form.append(title, controls, actions);
  form.addEventListener('submit', event => { event.preventDefault(); apply(); });
  panel.append(form);
  panel.addEventListener('close', () => panel.remove(), {once:true});
  document.body.append(panel); panel.showModal();
  // Opened by a hold or a double-tap: keep the dialog's buttons away from that point.
  const frame = panel.getBoundingClientRect();
  const placed = {left: frame.left, top: frame.top, width: frame.width, height: frame.height};
  const box = clearOfMenuHold(placed, {left: 8, top: 8, right: innerWidth - 8, bottom: innerHeight - 8});
  if (box !== placed) Object.assign(panel.style, {position: 'fixed', inset: 'auto', margin: '0', left: box.left + 'px', top: box.top + 'px'});
}

function setScoreTempo(bpm) {
  if (bpm === doc.bpm) return;
  change(() => { doc.bpm = bpm; });
  syncTempo();
}

bindRange(el.swingBpm, value => {
  doc.bpm = value;
  syncTempo();
}, () => syncVersion(doc));

el.swingBpmLabel.addEventListener('click', () => openTempoEditor());
for (const [id, delta] of [['tempoMinus', -1], ['tempoPlus', 1]]) {
  el[id].addEventListener('click', () => {
    setScoreTempo(roundedTempo(clamp(doc.bpm + delta, BPM_MIN, BPM_MAX)));
  });
}
