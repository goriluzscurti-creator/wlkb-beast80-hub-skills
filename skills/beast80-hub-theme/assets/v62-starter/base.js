/* Frozen V6.2 core icon registry with unified window.BEAST_SKIN delegation. */
const paths = {
  home: 'M3 10 12 3l9 7v11h-6v-7H9v7H3Z',
  hub: 'M12 3v13m0-9h7v8M12 10H5v5M9 17h6v4H9ZM3 15h4v4H3Zm14 0h4v4h-4Z',
  keyboard: 'M2 6h20v13H2ZM5 10h1m3 0h1m3 0h1m3 0h1M5 14h1m3 0h1m3 0h5',
  media: 'M9 18V5l11-2v13M9 7l11-2M9 18c0 4-7 4-7 0s7-4 7 0Zm11-2c0 4-7 4-7 0s7-4 7 0Z',
  monitor: 'M2 12h4l3-8 5 16 3-8h5',
  apps: 'M3 3h6v6H3Zm12 0h6v6h-6ZM3 15h6v6H3Zm12 0h6v6h-6Z',
  photo: 'M3 3h18v18H3Zm0 14 6-6 6 6 3-3 3 3M15 7h.01',
  light: 'M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2M16 12a4 4 0 1 0-8 0 4 4 0 0 0 8 0',
  bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-3.5 10.9c.6.5 1 1.2 1 2.1h5c0-.9.4-1.6 1-2.1A6 6 0 0 0 12 3Z',
  clock: 'M12 7v6l4 2M22 12a10 10 0 1 0-20 0 10 10 0 0 0 20 0',
  calc: 'M5 2h14v20H5ZM8 6h8M8 10h1m6 0h1M8 14h1m6 0h1M8 18h1m6 0h1',
  touch: 'M3 3h18v18H3Zm0 14h18m-9 0v7',
  desktop: 'M2 3h20v14H2Zm10 14v5m-5 0h10',
  settings: 'M12 2v4m0 12v4M2 12h4m12 0h4M5 5l3 3m8 8 3 3M5 19l3-3M16 8l3-3M17 12a5 5 0 1 0-10 0 5 5 0 0 0 10 0',
  key: 'M3 5h18v14H3Zm5 5 3 3-3 3m6 0h4',
  prev: 'M6 5v14m13-14L8 12l11 7Z',
  next: 'M18 5v14M5 5l11 7-11 7Z',
  play: 'm8 4 12 8-12 8Z',
  pause: 'M8 5v14m8-14v14',
  volume: 'M3 9h4l6-5v16l-6-5H3Zm14-2c4 3 4 7 0 10',
  sliders: 'M4 7h4m6 0h6M4 17h10m6 0h0M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Zm8 10a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0Z',
  check: 'M5 12l4 4L20 5M3 3h10M3 21h18',
  heart: 'M12 21S2 15 2 8a5 5 0 0 1 10-1 5 5 0 0 1 10 1c0 7-10 13-10 13Z'
};

const ICON_ALIASES = {
  album: ['photo'],
  lighting: ['bulb', 'light'],
  performance: ['monitor'],
  knob: ['key'],
  calculator: ['calc'],
  brightness: ['light'],
  todo: ['check'],
  muyu: ['heart'],
  photo: ['album'],
  monitor: ['performance'],
  key: ['knob'],
  calc: ['calculator'],
  check: ['todo'],
  heart: ['muyu'],
  bulb: ['lighting', 'light'],
  light: ['brightness']
};

function defaultIconSvg(key) {
  const candidates = [key, ...(ICON_ALIASES[key] || [])];
  const d = candidates.map(k => paths[k]).find(Boolean) || paths.apps;
  return `<svg class="icon icon-${key}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="${d}"/></svg>`;
}

function icon(key, fallbackKey) {
  const skin = window.BEAST_SKIN;
  if (skin && typeof skin.icon === 'function') {
    const tries = [key, ...(fallbackKey ? [fallbackKey] : []), ...(ICON_ALIASES[key] || [])];
    for (const k of tries) {
      const markup = skin.icon(k);
      if (typeof markup === 'string' && markup.trim()) return markup;
    }
  }
  return defaultIconSvg(paths[key] ? key : (fallbackKey || key));
}
