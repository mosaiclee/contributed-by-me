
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
// 1.73: score files other apps share with RhythmDesk or open in it ("Share", "Open with"). The shell's Inbox
// activity stores each file in the IndexedDB database rhythmdesk-inbox of this page's origin, announces it on
// the BroadcastChannel of that name and brings the editor forward. Each waiting file opens like Import and is
// then deleted. The page also looks when it loads and whenever it becomes visible, so a file stored while the
// editor was closed is not missed.
(() => {
  const INBOX = 'rhythmdesk-inbox';
  let running = null, again = false;
  const take = () => new Promise((resolve, reject) => {
    const request = indexedDB.open(INBOX, 1);
    request.onupgradeneeded = () => request.result.createObjectStore('files', {autoIncrement: true});
    request.onerror = () => reject(request.error);
    request.onsuccess = () => {
      const db = request.result, files = [];
      const tx = db.transaction('files', 'readwrite');
      tx.objectStore('files').openCursor().onsuccess = event => {
        const cursor = event.target.result;
        if (!cursor) return;
        files.push(cursor.value);
        cursor.delete();
        cursor.continue();
      };
      tx.oncomplete = () => { db.close(); resolve(files); };
      tx.onerror = tx.onabort = () => { db.close(); reject(tx.error); };
    };
  });
  const text = data => new TextDecoder().decode(Uint8Array.from(atob(data), char => char.charCodeAt(0)));
  const open = file => {
    try {
      if (typeof file.data !== 'string') throw new Error(t('msg.receiveFailed', {name: file.name || '?'}));
      const score = text(file.data);
      document.querySelectorAll('dialog[open]').forEach(dialog => dialog.close());
      openScoreText(score);
    } catch (error) { notify(error.message); }
  };
  const receive = async () => {
    if (running) { again = true; return running; }
    running = (async () => {
      do {
        again = false;
        let files;
        try { files = await take(); } catch { return; }
        files.forEach(open);
      } while (again);
    })();
    try { await running; } finally { running = null; }
  };
  globalThis.rhythmDeskReceiveFiles = receive;
  addEventListener('load', receive);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) receive(); });
  try { new BroadcastChannel(INBOX).onmessage = receive; } catch { /* the visibility check still finds the files */ }
})();

