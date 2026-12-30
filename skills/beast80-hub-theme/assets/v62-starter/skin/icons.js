/* ============================================================================
 * BEAST HUB V6.2 — Editable Theme Icon & Markup Hooks (window.BEAST_SKIN)
 * ----------------------------------------------------------------------------
 * Customize any hook below to replace default icons or inject custom SVG/HTML
 * into the Home hero, Media album cover, profile title, or page headers.
 * Every hook is optional; omit a key or return "" to use built-in defaults.
 * ============================================================================ */

window.BEAST_SKIN = (() => {
  const svg = (body, cls = 'icon', box = '0 0 24 24') =>
    `<svg class="${cls}" viewBox="${box}" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">${body}</svg>`;

  const ICONS = {
    // Bottom navigation
    home: '<path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5.5v-6.5h-5V21H4a1 1 0 0 1-1-1Z"/>',
    keyboard: '<rect x="2" y="5.5" width="20" height="13" rx="2.2"/><path d="M5.5 9.5h1m3 0h1m3 0h1m3 0h1M5.5 13h1m11 0h1M8.5 15.5h7"/>',
    media: '<path d="M9 17.5V6l11-2v11.5M9 9.5l11-2"/><circle cx="6.5" cy="17.5" r="2.5"/><circle cx="17.5" cy="15.5" r="2.5"/>',
    apps: '<rect x="3" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="3" width="7.5" height="7.5" rx="1.8"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.8"/><rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.8"/>',

    // App grid tiles & quick actions
    album: '<rect x="3" y="3.5" width="18" height="17" rx="2.2"/><path d="m3.5 16.5 5-5 4.2 4.2 2.8-2.8 5 4.6"/><circle cx="15.5" cy="8.5" r="1.4" fill="currentColor" stroke="none"/>',
    lighting: '<path d="M9 18h6M10 21h4M12 3a6 6 0 0 0-3.6 10.8c.7.6 1.1 1.3 1.1 2.2h5c0-.9.4-1.6 1.1-2.2A6 6 0 0 0 12 3Z"/>',
    performance: '<path d="M2.5 12.5h4l2.8-7 4.4 13 2.8-6h5"/>',
    knob: '<rect x="3" y="5" width="18" height="14" rx="2.2"/><path d="m8 10 3 2.5-3 2.5m5.5 0H17"/>',
    touch: '<rect x="3" y="3.5" width="18" height="17" rx="2.2"/><path d="M3 15.5h18M12 15.5v5"/>',
    desktop: '<rect x="2.5" y="3.5" width="19" height="13" rx="2"/><path d="M12 16.5v4M8 20.5h8"/>',
    calculator: '<rect x="4.5" y="2.5" width="15" height="19" rx="2.2"/><path d="M8 6.5h8M8.5 11h.5m3 0h.5m3 0h.5M8.5 14.5h.5m3 0h.5m3 0h.5M8.5 18h.5m3 0h4"/>',
    brightness: '<circle cx="12" cy="12" r="4"/><path d="M12 2.5v2.2M12 19.3v2.2M2.5 12h2.2M19.3 12h2.2M5.3 5.3l1.6 1.6M17.1 17.1l1.6 1.6M5.3 18.7l1.6-1.6M17.1 6.9l1.6-1.6"/>',
    settings: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09a1.65 1.65 0 0 0-1-1.51 1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09a1.65 1.65 0 0 0 1.51-1 1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.85 1 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1Z"/>',
    todo: '<rect x="3.5" y="3.5" width="17" height="17" rx="2.5"/><path d="m8 12.2 2.8 2.8 5.4-5.6"/>',
    muyu: '<path d="M12 20.5C7 17.2 3 13.6 3 9a4.8 4.8 0 0 1 9-2.2A4.8 4.8 0 0 1 21 9c0 4.6-4 8.2-9 11.5Z"/>',
    clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5.2l3.5 2"/>',

    // Media transport & utilities
    prev: '<path d="M6 5.5v13"/><path fill="currentColor" stroke="none" d="M19 5.5 8.5 12 19 18.5Z"/>',
    next: '<path d="M18 5.5v13"/><path fill="currentColor" stroke="none" d="M5 5.5 15.5 12 5 18.5Z"/>',
    play: '<path fill="currentColor" stroke="none" d="M7.5 4.8 19.5 12 7.5 19.2Z"/>',
    pause: '<rect x="6.5" y="5" width="3.8" height="14" rx="1" fill="currentColor" stroke="none"/><rect x="13.7" y="5" width="3.8" height="14" rx="1" fill="currentColor" stroke="none"/>',
    volume: '<path d="M3 9.5h4l5.5-4.5v14L7 14.5H3Z"/><path d="M16.2 8.2c2.8 2.1 2.8 5.5 0 7.6"/>',
    sliders: '<path d="M4 7.5h4m6 0h6M4 16.5h10m6 0h0"/><circle cx="11" cy="7.5" r="2.5"/><circle cx="17" cy="16.5" r="2.5"/>',
    hub: '<path d="M12 3.5v12.5m0-8.5h6.5v7.5M12 10H5.5v5"/><rect x="9" y="16" width="6" height="4.5" rx="1"/><rect x="3" y="15" width="4.5" height="4.5" rx="1"/><rect x="16.5" y="15" width="4.5" height="4.5" rx="1"/>'
  };

  return {
    /** Return SVG/HTML markup for any nav, app tile, quick action, or media icon key. */
    icon(key) {
      if (!Object.hasOwn(ICONS, key)) return '';
      return svg(ICONS[key], `icon icon-${key}`);
    },

    /** Customize the Home hero profile heading markup (preserves multi-language tr()). */
    profile(num) {
      const label = tr('配置' + num);
      return `${esc(label.slice(0, -1))}<span class="one">${esc(label.slice(-1))}</span>`;
    },

    /** Optional hero badge or illustration injected inside .dock-main / .hub-hero. */
    heroMarkup(screenIndex, mode) {
      const uid = `hero-${String(screenIndex || 'live').replace(/[^a-zA-Z0-9_-]/g, '')}`;
      if (mode === 'hub') {
        return `<svg width="34" height="34" viewBox="0 0 36 36" fill="none" aria-hidden="true">
          <rect x="4" y="6" width="28" height="24" rx="5" stroke="currentColor" stroke-width="2"/>
          <path d="M11 18h14M18 12v12" stroke="currentColor" stroke-width="2" stroke-linecap="round"/>
        </svg>`;
      }
      return `<svg width="56" height="56" viewBox="0 0 56 56" fill="none" aria-hidden="true" data-uid="${uid}">
        <rect x="4" y="11" width="48" height="34" rx="7" stroke="currentColor" stroke-width="2.2"/>
        <rect x="10" y="18" width="7" height="6" rx="1.5" fill="currentColor" opacity="0.9"/>
        <rect x="20" y="18" width="7" height="6" rx="1.5" fill="currentColor" opacity="0.55"/>
        <rect x="30" y="18" width="7" height="6" rx="1.5" fill="currentColor" opacity="0.55"/>
        <rect x="40" y="18" width="6" height="6" rx="1.5" fill="currentColor" opacity="0.9"/>
        <rect x="10" y="27" width="11" height="6" rx="1.5" fill="currentColor" opacity="0.4"/>
        <rect x="24" y="27" width="11" height="6" rx="1.5" fill="currentColor" opacity="0.4"/>
        <rect x="38" y="27" width="8" height="6" rx="1.5" fill="currentColor" opacity="0.75"/>
        <rect x="15" y="36" width="26" height="4" rx="2" fill="currentColor"/>
      </svg>`;
    },

    /** Optional custom SVG/HTML artwork inside Media .album-art (return "" for CSS default). */
    albumArt() {
      return `<svg viewBox="0 0 96 96" fill="none" aria-hidden="true">
        <rect width="96" height="96" fill="var(--bg-card-2)"/>
        <circle cx="48" cy="48" r="34" stroke="var(--border-color)" stroke-width="2"/>
        <circle cx="48" cy="48" r="24" stroke="var(--accent)" stroke-width="2" opacity="0.75"/>
        <circle cx="48" cy="48" r="14" stroke="var(--accent-2)" stroke-width="1.5" opacity="0.6"/>
        <circle cx="48" cy="48" r="5" fill="var(--accent)"/>
      </svg>`;
    },

    /**
     * Optional custom markup for the HTML round watchface (.clock-art.round).
     * Return "" to keep the built-in Round Candy dial. When customizing, append
     * `hands` (or your own .hand.hour-arm/.min-arm/.sec-arm elements) so live
     * ticking continues to work. For full 4-slot freeform hardware watchfaces,
     * configure clock_faces.json (schema: "beast-hub-clock-faces/v1").
     */
    clockRoundMarkup(hands) {
      void hands;
      return '';
    },

    /**
     * Optional custom SVG/HTML emblem rendered centered inside the volume knob cap (.u463-cap).
     * Keep center artwork <= 62% of the knob diameter so the outer 68%-88% ring stays clean for
     * the rotating indicator. Never draw a static fake pointer inside the cap.
     * Return "" to keep the built-in machined cap finish.
     */
    knobCapMarkup() {
      return '';
    },

    /**
     * Optional custom rotating indicator SVG/HTML rendered inside .u463-ind (<= 36x44 px, upright
     * at 12 o'clock / 0 deg). When non-empty, .u463-ind receives `.custom-ind` and hides the
     * default luminous bar to avoid double pointers. Return "" to use the crisp vector bar.
     */
    knobIndicatorMarkup() {
      return '';
    },

    /**
     * Optional 3-frame custom electronic wooden fish (Muyu) artwork.
     * Called with frame = 'rest' | 'swing' | 'hit'. All 3 frames MUST share the exact same
     * transparent viewBox (recommended 260x220) and center of mass so strikes never jump.
     * Return "" to fall back to assets/muyu/{rest,swing,hit}.png or the factory 6-stage fish.
     */
    muyuFrame(frame) {
      void frame;
      return '';
    },

    /** Optional decorative badge appended inside the Home caption label. */
    homeCaptionBadge: '',

    /** Optional decorative badge placed inside .screen-title headers. */
    titleBadge: '',

    /** Leading icon on the Home primary CTA button (set "" to hide). */
    slidersIcon: svg(ICONS.sliders, 'icon action-sliders')
  };
})();
