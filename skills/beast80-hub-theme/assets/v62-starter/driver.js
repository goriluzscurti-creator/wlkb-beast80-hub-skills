/* Companion album manager for local browser prototype sync. */
let draft = [], busy = false, dirty = false;
const channel = 'BroadcastChannel' in window ? new BroadcastChannel(themeStorageKey('album')) : null;
const $ = s => document.querySelector(s);
const escapeHTML = s => String(s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

function notice(s) { $('#driver-status').textContent = s; }

function render() {
  $('#count').textContent = draft.length + ' / 24';
  $('#driver-grid').innerHTML = draft.map(x => `<article class="driver-item"><img src="${escapeHTML(x.src)}" alt="${escapeHTML(x.name)}"><button data-remove="${escapeHTML(x.id)}" aria-label="Remove ${escapeHTML(x.name)}">×</button><p>${escapeHTML(x.name)}</p></article>`).join('') || '<div class="driver-empty">Upload your first image to preview it on the HUB display.</div>';
}

function mark() { dirty = true; notice('Unsynced changes pending.'); render(); }

$('#driver-grid').onclick = e => {
  const b = e.target.closest('[data-remove]');
  if (b && !busy) { draft = draft.filter(x => x.id !== b.dataset.remove); mark(); }
};

$('#upload').onchange = async e => {
  if (busy) return;
  busy = true;
  $('#sync').disabled = true;
  try {
    let skipped = 0;
    for (const file of e.target.files) {
      if (draft.length >= 24 || file.size > 10 * 1024 * 1024 || !['image/jpeg', 'image/png', 'image/webp', 'image/gif'].includes(file.type)) {
        skipped++;
        continue;
      }
      try {
        const src = await new Promise((resolve, reject) => {
          const r = new FileReader();
          r.onload = () => resolve(r.result);
          r.onerror = () => reject(r.error);
          r.readAsDataURL(file);
        });
        await new Promise((resolve, reject) => {
          const img = new Image();
          img.onload = resolve;
          img.onerror = reject;
          img.src = src;
        });
        draft.push({ id: crypto.randomUUID(), name: file.name, src });
      } catch {
        skipped++;
      }
    }
    mark();
    if (skipped) notice(`Added supported images; ${skipped} file(s) skipped due to format, size, or count limits.`);
  } finally {
    busy = false;
    $('#sync').disabled = false;
    e.target.value = '';
  }
};

$('#sync').onclick = async () => {
  if (busy) return;
  busy = true;
  $('#sync').disabled = true;
  try {
    await AlbumStore.save(draft);
    dirty = false;
    channel?.postMessage('updated');
    notice(`Synced ${draft.length} image(s) to the local HUB prototype.`);
  } catch {
    notice('Could not save album. Browser storage may be full.');
  } finally {
    busy = false;
    $('#sync').disabled = false;
  }
};

$('#samples').onclick = () => {
  if (busy) return;
  for (const x of AlbumStore.defaults()) {
    if (draft.length < 24 && !draft.some(d => d.id === x.id)) draft.push(x);
  }
  mark();
};

window.addEventListener('beforeunload', e => {
  if (dirty) { e.preventDefault(); e.returnValue = ''; }
});

AlbumStore.read()
  .then(data => {
    draft = data ?? AlbumStore.defaults();
    render();
    notice(data === null ? 'Sample images ready. Upload or sync to preview.' : 'Loaded previously synced album.');
  })
  .catch(() => notice('Unable to access browser storage. Open via a local web server.'));
