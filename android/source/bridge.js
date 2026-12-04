
// SAF grants a real directory. Resolve only after every byte and close succeed.
globalThis.rhythmDeskAndroid = true;
(() => {
  let active;
  const finish = success => { const pending = active; active = null; pending?.resolve(success); };
  globalThis.rhythmDeskDownload = (blob, name) => {
    if (active) return Promise.resolve(false);
    return new Promise(resolve => {
      active = {blob, resolve};
      if (prompt('rhythmdesk-save', name) !== 'ok') finish(false);
    });
  };
  globalThis.rhythmDeskFinishDownload = async accepted => {
    const blob = active?.blob;
    if (!accepted || !blob) { finish(false); return; }
    try {
      const chunkSize = 48 * 1024;
      for (let start = 0; start < blob.size; start += chunkSize) {
        const bytes = new Uint8Array(await blob.slice(start, start + chunkSize).arrayBuffer());
        if (prompt('rhythmdesk-chunk', btoa(String.fromCharCode(...bytes))) !== 'ok') throw new Error('write failed');
      }
      if (prompt('rhythmdesk-end', '') !== 'ok') throw new Error('close failed');
      finish(true);
    } catch {
      prompt('rhythmdesk-end', '');
      notify(t('msg.exportFailed'));
      finish(false);
    }
  };
})();

