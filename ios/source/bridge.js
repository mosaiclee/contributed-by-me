// 1.75: the iOS app (ios/app) shows this page in a WKWebView and serves the message handler "rhythmDesk".
// A WKWebView neither saves <a download> links nor gives the page a share sheet it can rely on, so the page
// hands each file to the app, which opens the iOS share sheet: Save to Files, AirDrop, WeChat, Mail and so on.
// The app replies "shared" when a choice completed, "cancelled" when the sheet was closed, otherwise "failed".
globalThis.rhythmDeskIOS = true;
(() => {
  const host = globalThis.webkit?.messageHandlers?.rhythmDesk;
  if (!host) return;
  const base64 = blob => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => { const url = String(reader.result); resolve(url.slice(url.indexOf(',') + 1)); };
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(blob);
  });
  const shareFiles = async files => {
    const items = [];
    for (const file of files) items.push({name: file.name || 'RhythmDesk', data: await base64(file)});
    const reply = await host.postMessage({type: 'share', files: items});
    if (reply === 'shared') return;
    if (reply === 'cancelled') throw new DOMException('Share canceled', 'AbortError');
    throw new DOMException('Share failed', 'DataError');
  };
  const hasFiles = data => Array.isArray(data?.files) && data.files.length > 0 &&
    data.files.every(file => file instanceof Blob);
  // Download backup, Share Rhythm…, score exports (JPG, PDF, ZIP) and Export Follow Diagnostics call
  // navigator.share({files}).
  Object.defineProperty(Navigator.prototype, 'canShare', {configurable: true, writable: true,
    value: function canShare(data) { return hasFiles(data); }});
  Object.defineProperty(Navigator.prototype, 'share', {configurable: true, writable: true,
    value: function share(data) {
      if (!hasFiles(data)) return Promise.reject(new TypeError('RhythmDesk shares files only'));
      return shareFiles(Array.from(data.files));
    }});
  // download() in the app module clicks a temporary <a download href="blob:…"> (audio export, save fallback).
  const click = HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click = function () {
    if (!this.hasAttribute('download') || !this.href.startsWith('blob:')) return click.call(this);
    const name = this.getAttribute('download') || 'RhythmDesk';
    fetch(this.href).then(response => response.blob())
      .then(blob => shareFiles([new File([blob], name, {type: blob.type})]))
      .catch(error => {
        if (error?.name !== 'AbortError') notify(t(/\.(wav|aiff|m4a)$/i.test(name) ? 'msg.exportFailed' : 'scoreExport.failed'));
      });
  };
})();
// Score files other apps open in RhythmDesk (Open in / Share from WeChat, QQ, Mail, Files…). The app reads each
// file and calls this once the page has loaded: [{name, text}], text missing when the file could not be read.
// Each opens like Import, as a new score in the library; when several arrive, the last one stays open.
globalThis.rhythmDeskOpenFiles = files => {
  for (const file of files) {
    try {
      if (typeof file.text !== 'string') throw new Error(t('msg.receiveFailed', {name: file.name || '?'}));
      document.querySelectorAll('dialog[open]').forEach(dialog => dialog.close());
      openScoreText(file.text);
    } catch (error) { notify(error.message); }
  }
  return files.length;
};
