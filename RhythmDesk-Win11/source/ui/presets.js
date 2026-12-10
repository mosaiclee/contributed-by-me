const instrumentPresets = new Map();
const presetKey = (type, slot, stroke) => `${type}:${slot}:${stroke}`;
const presetSlots = Array.from({length: PRESET_COUNT}, (_, index) => index + 1);
const presetSample = (type, slot, stroke) => instrumentPresets.get(presetKey(type, slot, stroke));
const hasPreset = (type, slot) => TYPES[type].strokes.some(stroke => presetSample(type, slot, stroke));

function presetDatabase() {
  return new Promise((resolve, reject) => {
    const request = indexedDB.open('rhythm-desk.presets', 1);
    request.onupgradeneeded = () => request.result.createObjectStore('strokes', {keyPath: 'key'});
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
    request.onblocked = () => reject(new Error('Preset database is blocked'));
  });
}

async function loadInstrumentPresets() {
  const database = await presetDatabase();
  try {
    const entries = await new Promise((resolve, reject) => {
      const request = database.transaction('strokes').objectStore('strokes').getAll();
      request.onsuccess = () => resolve(request.result);
      request.onerror = () => reject(request.error);
    });
    instrumentPresets.clear();
    for (const {key, sample} of entries) instrumentPresets.set(key, sample);
  } finally {
    database.close();
  }
}

async function writePresetSample(type, slot, stroke, sample) {
  const key = presetKey(type, slot, stroke);
  const database = await presetDatabase();
  try {
    await new Promise((resolve, reject) => {
      const transaction = database.transaction('strokes', 'readwrite');
      const store = transaction.objectStore('strokes');
      if (sample) store.put({key, sample}); else store.delete(key);
      transaction.oncomplete = resolve;
      transaction.onabort = () => reject(transaction.error);
    });
    if (sample) instrumentPresets.set(key, sample); else instrumentPresets.delete(key);
  } finally {
    database.close();
  }
}

// 1.76: every recorded preset slot, in instrument and slot order, for the sound library file.
function recordedPresetSlots() {
  const slots = [];
  for (const type of Object.keys(TYPES)) for (const slot of presetSlots) {
    const samples = {};
    for (const stroke of TYPES[type].strokes) {
      const sample = stroke.length === 1 && presetSample(type, slot, stroke);
      if (sample) samples[stroke] = {name: sample.name, rate: sample.rate, pcm: sample.pcm};
    }
    if (Object.keys(samples).length) slots.push({type, slot, samples});
  }
  return slots;
}

// 1.76: replace whole preset slots (sound library import) in one transaction: each stroke of a slot becomes
// the one in `samples`, or built-in where `samples` has none, so a slot never mixes two recordings.
async function writePresetSlots(entries) {
  const database = await presetDatabase();
  const strokes = entries.flatMap(({type, slot, samples}) =>
    TYPES[type].strokes.map(stroke => [presetKey(type, slot, stroke), samples[stroke]]));
  try {
    await new Promise((resolve, reject) => {
      const transaction = database.transaction('strokes', 'readwrite');
      const store = transaction.objectStore('strokes');
      for (const [key, sample] of strokes) {
        if (sample) store.put({key, sample}); else store.delete(key);
      }
      transaction.oncomplete = resolve;
      transaction.onabort = () => reject(transaction.error);
    });
    for (const [key, sample] of strokes) {
      if (sample) instrumentPresets.set(key, sample); else instrumentPresets.delete(key);
    }
  } finally {
    database.close();
  }
}

function customStrokeSample(track, stroke) {
  if (track.preset > 0) return presetSample(track.type, track.preset, stroke);
  return track.preset === -1 ? undefined : track.samples[stroke];
}
