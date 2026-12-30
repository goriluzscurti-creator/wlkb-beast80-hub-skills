# Custom Artwork, SVG Icons (`window.BEAST_SKIN`) & Offline Font Guide

Use this reference when customizing `BEAST-HUB-V6.2/skin/icons.js`, authoring local illustrations in `BEAST-HUB-V6.2/assets/`, or bundling custom `.ttf`/`.otf` fonts.

---

## 1. The `window.BEAST_SKIN` Hook Contract (`skin/icons.js`)

The frozen V6.2 runtime reads optional overrides from `window.BEAST_SKIN` (falling back cleanly to built-in geometric SVGs for any omitted key or empty string `""`):

```js
window.BEAST_SKIN = {
  // 1) Custom inline SVG for nav bar, app tiles, media controls, and quick actions
  icon(key) { /* return '<svg class="icon" viewBox="0 0 24 24">...</svg>' or '' */ },

  // 2) Custom Home Hero profile heading (preserves multi-language tr() and highlights digit)
  profile(num) { /* return esc(labelWithoutDigit) + '<span class="one">' + num + '</span>' */ },

  // 3) Optional hero illustration injected inside .dock-main (mode='docked') or .hub-hero (mode='hub')
  heroMarkup(screenIndex, mode) { /* namespace SVG <defs> IDs using screenIndex! */ },

  // 4) Optional custom artwork rendered inside .album-art (93x93 default)
  albumArt() { /* return '<svg viewBox="0 0 96 96">...</svg>' or '' */ },

  // 5) Optional custom markup for HTML round clock face (.clock-art.round); append `hands` to keep live hands
  clockRoundMarkup(hands) { /* return '<svg class="face-svg" ...>...</svg>' + hands or '' */ },

  // 6) Optional Volume Knob center cap emblem (.u463-cap, <= 62% dial dia, NO fake static pointer!)
  knobCapMarkup() { /* return '<svg width="136" height="136" viewBox="0 0 136 136">...</svg>' or '' */ },

  // 7) Optional Volume Knob rotating indicator (.u463-ind, <= 36x44 px, upright at 12 o'clock / 0 deg)
  knobIndicatorMarkup() { /* return '<svg width="18" height="30" viewBox="0 0 18 30">...</svg>' or '' */ },

  // 8) Optional 3-frame Wooden Fish (Muyu) SVG/HTML ('rest' | 'swing' | 'hit', shared transparent 260x220 viewBox)
  muyuFrame(frame) { /* return '<svg viewBox="0 0 260 220">...</svg>' or '' */ },

  // 9) Optional small decorative SVG snippets (string or empty string '')
  homeCaptionBadge: '',
  titleBadge: '',
  slidersIcon: '',
};
```

### Exact `icon(key)` Keys Supported
- **Bottom Nav (4)**: `home`, `keyboard`, `media`, `apps`
- **App Grid Page 1 (9)**: `album`, `lighting`, `performance`, `knob`, `touch`, `desktop`, `calculator`, `brightness`, `settings`
- **App Grid Page 2 (3)**: `todo`, `muyu`, `clock`
- **Media Transport & Utilities (7)**: `prev`, `next`, `play`, `pause`, `volume`, `sliders`, `hub`

### Critical Multi-Screen SVG ID Rule
In desktop gallery view, multiple `.screen` previews exist in the same HTML document simultaneously. Inside `heroMarkup(screenIndex, mode)` and `albumArt()`, **always suffix `<clipPath id="...">`, `<linearGradient id="...">`, and `<pattern id="...">` with `screenIndex`** (for example `id="hero-clip-${screenIndex}"`) or avoid `url(#id)` references altogether so SVG defs never collide.

### Sizing Wide Hero Illustrations (`.keyboard-art` Override)
Frozen `styles.css` caps `.keyboard-art` (the container wrapping docked `heroMarkup(screenIndex, 'docked')`) at `82 x 74 px` with a boxed background and border by default. When designing a wide right-half Hero SVG or illustration, expand and unbox `.keyboard-art` in `skin/overrides.css` while leaving `x = 0..220 px` clear for the left profile text column:

```css
.screen .dock-main .keyboard-art {
  width: 204px;
  height: 118px;
  flex: 0 0 auto;
  background: transparent;
  border: 0;
}
```

---

## 2. SVG Icon & Sprite Sizing for `HubThemeStudio.exe`

The packer slices each icon element via headless Chromium onto a transparent canvas, crops to its non-zero alpha bounding box, and fits it proportionally into these 480-space maximum bounds (auto-scaled `1.125x` on `540x540`):

| Slot Group | Packer Max Bounds (480 space) | Authoring Best Practices |
| :--- | :--- | :--- |
| **Bottom Nav (`NAV_*` + `*_ACTIVE`)** | `32 x 32 px` (min `14 px`) | Use `viewBox="0 0 24 24"`, `stroke-width="1.8"` to `"2.2"`, or clean filled silhouettes. Packer captures both inactive and `.active` states separately—make active icons visibly distinct (accent color, filled variant, or highlight dot). |
| **App Tiles (`APP_*`, framed)** | `44 x 44 px` (min `18 px`) | Packer slices `.app-tile[data-go="..."] svg` (or `img`) directly inside framed tiles. Use bold geometry or two-tone fills that read cleanly at `28–36 px`. |
| **App Tiles (borderless mode)** | `88 x 68 px` (scaled to ~`62 px` tall) | Only when `.app-tile` has transparent bg + no border; leave clean vertical room below for the `span` label. |
| **Media Transport (`MEDIA_*`)** | `30 x 30 px` | Keep `PREV`, `PLAY`, `PAUSE`, `NEXT` centered; avoid subtle thin strokes inside the circular `.play` button. |
| **Quick Actions (`QUICK_*`)** | `28 x 28 px` | Captured from `.home-shortcuts .quick svg`; use `currentColor` or theme accent so icon matches button contrast. |
| **Album Cover (`MEDIA_COVER_0`)** | `93 x 93 px` (exact `.album-art` box) | Rich custom SVG illustration or crisp local PNG; avoid putting tiny text inside the cover. |
| **Lamp Diagram Deco** | `34 x 34 px` | Captured from `.lamp-diagram` with `.lamp-diagram i` hidden; omit or use a crisp center motif. |
| **Volume Knob (`KNOB_BASE` / `INDICATOR`)** | Base `280–360 px` square; Indicator `<= 36 x 44 px` | Center cap emblem `<= 62%` of knob diameter; clean `68%–88%` indicator track; never bake a fake pointer. |
| **Wooden Fish (`MUYU_BODY/MALLET/HIT`)** | `<= 260 x 220 px` shared box | All 3 frames share one transparent `viewBox` and center of mass; zero background box. |

**Icon Pitfalls to Avoid**:
- Never use hairline strokes `< 1.2 px` (they flicker or vanish at `480x480`).
- Avoid CSS `filter: blur(...)` or `drop-shadow(...)` on small SVG icons—blur halos expand the alpha bounding box and produce muddy fringes in `RGB565A8`.
- For pixel-art themes, add `shape-rendering="crispEdges"` on `<svg>` and snap coordinates to integer grid pixels.

---

## 3. Volume Knob & Wooden Fish (Muyu) Customization

### Volume Knob (`.u463`) — Two Design Tiers
- **Tier 1 — Lightweight CSS Material Override** *(fastest, crispest)*: Restyle `.screen .u463` in `skin/overrides.css` using `--well`, `--rim`, `--edge`, `--ridge`, `--groove`, `--cap`, `--glint`, `--ux-accent`, and page `background`. Leaves `knobIndicatorMarkup()` empty so firmware draws the high-DPI hardware vector indicator (`HUB_THEME_KNOB_IND_VECTOR`).
- **Tier 2 — Illustrated Cap & Optional Sprite Pointer**: Implement `knobCapMarkup()` in `skin/icons.js` to inject a centered inline SVG or local `<img>` into `.u463-cap` (sliced into `KNOB_BASE`). Optionally implement `knobIndicatorMarkup()` for a custom rotating pointer (`<= 36 x 44 px`, drawn upright at 12 o'clock / `0deg`, compiled to `KNOB_INDICATOR` sprite mode `HUB_THEME_KNOB_IND_SPRITE`); `.u463-ind.custom-ind` automatically hides the built-in `::before` bar to prevent double pointers.

**Volume Knob Anti-Misalignment Iron Laws**:
1. **Center emblem `<= 62%` diameter**: Keep decorative art inside `.u463-cap` within `62%` of the knob diameter (`~140–160 px` inside the `236 px` cap).
2. **Reserve the `68%–88%` outer track**: Leave a clean, high-contrast ring at `68%–88%` radius so the rotating pointer stays unmistakably legible at every angle.
3. **NEVER draw a static fake pointer**: Do NOT paint a notch, dot, arrow, or accent tick onto `.u463-cap` or the dial base — it creates double pointers when the real hardware indicator rotates.

### Wooden Fish / Muyu (`.muyu-page`) — Two Design Tiers + Factory Fallback
- **Tier 1 — Inline Vector SVG (`muyuFrame`, Recommended for AI)**: Return transparent `<svg viewBox="0 0 260 220">` strings from `window.BEAST_SKIN.muyuFrame(frame)` for `'rest'`, `'swing'`, and `'hit'`. Always crisp, zero broken-image risk, and sliced directly from `.muyu-frames[data-custom-muyu="1"]`.
- **Tier 2 — Local Raster/SVG Files**: Place `assets/muyu/{rest,swing,hit}.{png,svg}` (convention path) or declare explicit relative paths in `theme.json["muyu"]` (`{"rest", "swing", "hit", "bg"}`, extensions `.png/.svg/.jpg/.jpeg/.webp`).
- **Factory Fallback**: Leave `muyuFrame()` returning `""` and omit `assets/muyu/` / `theme.json["muyu"]` to keep the built-in 6-stage firmware fish while automatically tinting the page chrome to your theme.

**Muyu 3-Frame Alignment Iron Laws**:
1. **Identical transparent `viewBox` & center of mass**: `rest`, `swing`, and `hit` MUST share the exact same transparent canvas (recommended `viewBox="0 0 260 220"`) and base anchor coordinates — `HubThemeStudio.exe` packs all frames under one shared bounding box so strikes never jump.
2. **Subtle in-place motion only**:
   - `hit`: anchor near the base with gentle vertical squash (`scaleY ~0.93`), mallet making contact, plus 2–3 light impact sparks/lines.
   - `swing`: gentle mallet lift/rebound while keeping the fish body pinned to the exact resting anchor.
3. **No drifting or solid backdrop cards**: Never shift body coordinates between frames, never clip strokes against the `viewBox` border, and never add opaque boxes behind the fish.

---

## 4. Local Raster Images (`BEAST-HUB-V6.2/assets/`)

- **Hero illustrations**: Keep source PNGs at `<= 960 x 480 px` (2x of 480 space) with clean alpha transparency and zero outer empty padding. Place the focal artwork on the right side of `.dock-main` so the left text column (`.caption`, `.profile-name`, `.micro`) remains completely readable.
- **Watchface artwork (`clock_faces.json`)**: Store watchface dial PNG/SVG backgrounds, hand sprites, and icons under `BEAST-HUB-V6.2/assets/` (for example `assets/clock-bg-0.png` or `assets/clock-dial.svg`) and reference them with relative paths; see `references/watchfaces.md` for full 4-slot `WFCE v1` authoring.
- **Relative paths**:
  - Inside `skin/tokens.css` or `skin/overrides.css`: reference `assets/` as `url("../assets/filename.png")`.
  - Inside `skin/icons.js` (injected into `index.html` DOM): reference `assets/` as `assets/filename.png`.
  - Never use absolute paths or external `http(s)://` URLs.

---

## 5. Offline Font Pipeline & 12-Slot XIP `lv_binfont` Baking

`HubThemeStudio.exe` bakes **12 uncompressed 4-bpp XIP `lv_binfont` tables** directly from TrueType/OpenType fonts (zero Node.js required; runs offline in pure Python):

- **9 Multi-Language UI Slots**: `12, 14, 16, 20, 22, 24 px` (full I18n set: ASCII + 512+ CJK & UI symbols), `28` (default `26 px` big page titles), `32 px` (stat/telemetry text), and `46 px` (Hero profile heading).
- **3 Numeric / Display Slots**: `NUM_SM` (`12 px` ASCII), `NUM_MD` (`28–48 px`, Home RT/Hz stats), and `NUM_LG` (`22 px`, keyboard actuation `mm` readouts).

### Font Resolution Priority in `HubThemeStudio.exe`
1. **User GUI/CLI override** (if user manually picks a font in `HubThemeStudio.exe`).
2. **`theme.json` declaration**: `"fonts": { "cjk": "assets/...", "ascii": "assets/..." }` (resolved relative to `BEAST-HUB-V6.2/` or the Format-A root).
3. **Auto-scan `BEAST-HUB-V6.2/assets/*.ttf|*.otf`**: Inspects each font's `cmap` automatically—fonts containing CJK (`U+4E00..U+9FFF`) map to `cjk`; fonts with digits `0-9` and no CJK map to `ascii` (display/numeral font).
4. **CSS `font-family` keyword fallback**: Matches system fonts (`YouYuan`, `MiSans`, `Noto Sans SC`, `Microsoft YaHei` for CJK; `Consolas`, `Impact`, `Outfit`, `Bahnschrift`, `Arial`, `Trebuchet MS`, `Segoe UI` for ASCII/numerals).

### Best Practices for Bundling Fonts
- **Recommended**: Bundle one small, distinctive **ASCII/display `.ttf` or `.otf`** (`15–150 KiB`, e.g., geometric display, condensed tech, or pixel numerals) inside `assets/`, declare `"fonts": { "ascii": "assets/my-digits.ttf" }` in `theme.json`, and wire `@font-face` + `--font-num` in `skin/tokens.css`. Let CJK text inherit clean system sans/rounded fonts automatically.
- **Avoid giant CJK font commits**: Full CJK `.ttf` files are `8–20 MiB` and bloat git repos; only bundle a CJK font if strictly required and properly licensed.
- **Verify licenses**: Only bundle fonts under permissive open licenses (`SIL OFL 1.1`, `MIT`, `Apache-2.0`) and never copy proprietary system fonts into a public repository.
- **Check glyph coverage**: Ensure any custom `ascii` font includes `0-9`, `A-Z`, `a-z`, `.`, `%`, `:`, `/`, `+`, `-`, and `m` (`mm`, `Hz`, `ON`, `OFF`) with clear open counters (for example `0` and `8` must not plug up at `22–34 px`).
