/* Frozen V6.2 local prototype storage and namespace helpers. */
const HUB_THEME_SLUG = (document.documentElement.dataset.look || 'starter').trim() || 'starter';
function themeStorageKey(suffix) {
  return `beast-hub-v6.2-${HUB_THEME_SLUG}-${suffix}`;
}

const AlbumStore = (() => {
  let dbPromise;
  const dbName = `beast-hub-v6.2-${HUB_THEME_SLUG}`;

  function open() {
    return dbPromise ||= new Promise((resolve, reject) => {
      const req = indexedDB.open(dbName, 1);
      req.onupgradeneeded = () => req.result.createObjectStore('album');
      req.onsuccess = () => resolve(req.result);
      req.onerror = () => reject(req.error);
    });
  }

  async function read() {
    const db = await open();
    return new Promise((resolve, reject) => {
      const tx = db.transaction('album');
      const req = tx.objectStore('album').get('images');
      req.onsuccess = () => resolve(req.result ?? null);
      req.onerror = () => reject(req.error);
    });
  }

  async function save(images) {
    const db = await open();
    await new Promise((resolve, reject) => {
      const tx = db.transaction('album', 'readwrite');
      tx.objectStore('album').put(images, 'images');
      tx.oncomplete = resolve;
      tx.onerror = () => reject(tx.error);
      tx.onabort = () => reject(tx.error);
    });
  }

  function sampleSvg(bg1, bg2, accent, shape) {
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="480" height="480" viewBox="0 0 480 480"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop stop-color="${bg1}"/><stop offset="1" stop-color="${bg2}"/></linearGradient></defs><rect width="480" height="480" fill="url(#g)"/>${shape.replaceAll('ACCENT', accent)}</svg>`;
    return 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(svg);
  }

  const defaults = () => [
    { id: 'sample-0', name: 'Aurora.svg', sample: true, src: sampleSvg('#0f172a', '#1e293b', '#38bdf8', '<path d="M-40 310 Q140 160 260 240 T520 180" fill="none" stroke="ACCENT" stroke-width="26" opacity=".65"/><circle cx="340" cy="140" r="56" fill="ACCENT" opacity=".2"/>') },
    { id: 'sample-1', name: 'Dune.svg', sample: true, src: sampleSvg('#2c1d14', '#16110e', '#f59e0b', '<path d="M0 320 Q160 220 320 300 T480 280 V480 H0 Z" fill="ACCENT" opacity=".45"/><circle cx="130" cy="150" r="48" fill="ACCENT" opacity=".7"/>') },
    { id: 'sample-2', name: 'Orbit.svg', sample: true, src: sampleSvg('#111827', '#090d16', '#34d399', '<circle cx="240" cy="240" r="140" fill="none" stroke="ACCENT" stroke-width="10" opacity=".45"/><circle cx="240" cy="240" r="80" fill="none" stroke="ACCENT" stroke-width="6" opacity=".75"/><circle cx="340" cy="140" r="18" fill="ACCENT"/>') },
    { id: 'sample-3', name: 'Tide.svg', sample: true, src: sampleSvg('#0b2430', '#0a141c', '#22d3ee', '<path d="M0 240 Q120 190 240 240 T480 240" fill="none" stroke="ACCENT" stroke-width="12" opacity=".75"/><path d="M0 300 Q120 250 240 300 T480 300" fill="none" stroke="ACCENT" stroke-width="12" opacity=".45"/>') },
    { id: 'sample-4', name: 'Ridge.svg', sample: true, src: sampleSvg('#1c1917', '#0c0a09', '#fb7185', '<polygon points="40,390 190,150 340,390" fill="ACCENT" opacity=".35"/><polygon points="180,390 320,190 460,390" fill="ACCENT" opacity=".55"/>') },
    { id: 'sample-5', name: 'Ember.svg', sample: true, src: sampleSvg('#271412', '#120c0c', '#fb923c', '<rect x="120" y="120" width="240" height="240" rx="48" fill="none" stroke="ACCENT" stroke-width="14" opacity=".6"/><rect x="176" y="176" width="128" height="128" rx="28" fill="ACCENT" opacity=".35"/>') }
  ];

  return { read, save, defaults };
})();
