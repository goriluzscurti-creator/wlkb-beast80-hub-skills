# V6.2 DOM Contract & Packer Probing Reference

`HubThemeStudio.exe` (`html_generic_packer.py`) compiles any Format-A `BEAST-HUB-V6.2` theme into firmware `.theme` binaries (and runs interactive 19-page + 4-clock simulation plus one-click USB flashing) by loading `BEAST-HUB-V6.2/index.html?view=screen` in headless Edge/Chrome at `480x480`, executing DOM/CSS probes across 6 core states, and slicing static backgrounds, transparent icon sprites, custom 3x3 keycaps, and optional watchfaces.

Breaking any selector below causes missing tokens, mispositioned LVGL widgets, or empty icons on hardware.

---

## 1. Shell & Viewport Geometry Contract

- **Root container**: `#live` (or `.screen`) MUST remain fixed at `480 x 480 px` when `?view=screen` adds `.screen-only` to `<html>`.
- **Three vertical bands** (measured relative to `#live`):
  - `.status`: top status bar, default `34 px` (clamped `20–56 px`).
  - `.body`: main page content area, default `384 px` (`nav_top - status_h`, minimum `200 px`).
  - `.nav`: bottom 4-tab bar, default `62 px` (clamped `44–92 px`).
- **Floating nav detection**: Packer sets `HUB_THEME_FLAG_FLOAT_NAV` automatically when `.nav` has `left > 2px` (`nav_margin_x` clamped `0–32`), bottom margin `>= 2px` (`nav_margin_bottom` clamped `0–32`), or `border-bottom-left-radius > 0`—or authoritatively when `theme.json` sets `"hints": { "nav_style": "float" }`.

---

## 2. Core Preview & Slicing States (`PREVIEW_HTML_STATES`)

Both `scripts/lint_and_preview.py` and `HubThemeStudio.exe` drive `state` through these exact 6 canonical preview states plus secondary capture states:

| State Key | Runtime State Object | Captured Assets / Role |
| :--- | :--- | :--- |
| `home` | `{page:"home", section:"home", mode:"docked"}` | Status, nav, hero, stats, CTA, home quick shortcuts |
| `keyboard` | `{page:"keyboard", section:"keyboard", mode:"docked"}` | Profiles, scope segmented bar, RT toggle, 3 params, travel ruler, polling |
| `media` | `{page:"media", section:"media", mode:"docked"}` | Title, music card, album art, progress, transport (`playing: true/false`), volume, quick row |
| `apps` | `{page:"apps", section:"apps", mode:"docked", appPage:0}` | Title, 3x3 app grid (P1: 9 tiles), pagination (`appPage:1` captures P2: 3 tiles) |
| `lighting` | `{page:"lighting", section:"apps", mode:"docked", lightTab:1}` | Back button, light tabs, lamp diagram, zone options, sleep selector (+ `lightTab:0` FX sliders & color swatch) |
| `settings` | `{page:"settings", section:"apps", mode:"docked"}` | Global background sample, setting rows (cards vs dividers), pill/select controls |
| `touch` *(aux)* | `{page:"touch", section:"apps", mode:"docked"}` | Optional `TOUCHPAD_BG` from `.touch-area` (if non-flat texture) |
| `knob` *(aux)* | `{page:"knob", section:"apps", mode:"docked"}` | Volume knob dial (`KNOB_BASE 0x4C`, optional `KNOB_INDICATOR 0x4E`, optional `BG_KNOB 0x0A`, `layout.knob_dial`) |
| `keys` *(aux)* | `{page:"keys", section:"apps", mode:"docked"}` | Custom 3x3 keys (`KB_KEYCAP_EMPTY 0x4B`, `ALT 0x72`, `ALT2 0x73`, optional `BG_KEYS 0x71`, `keys_slot_style[9]`) |
| `muyu` *(aux)* | `{page:"muyu", section:"apps", mode:"docked"}` | Electronic wooden fish (`MUYU_BODY 0x50`, `MUYU_MALLET 0x51`, `MUYU_HIT 0x6A`, optional `BG_MUYU 0x6B`) |
| `clock` *(aux)* | `{page:"clock", section:"apps", mode:"docked"}` | Optional `.clock-art.round` HTML round-face slice (when customized) & `.clock-tools [data-back]` fallback |

---

## 3. Exact DOM Selectors Probed by `HubThemeStudio.exe`

For each selector below, the packer reads `getBoundingClientRect()` and `getComputedStyle()` (`backgroundColor`, `backgroundImage`, `color`, `borderTopColor/Width`, `borderBottomColor/Width`, `borderTopLeftRadius/BottomLeftRadius`, `fontSize`, `fontWeight`, `fontFamily`, `textShadow`, `-webkit-text-stroke`, plus `::before` and `::after`).

### Home & Shell (`home`)
- Shell & Status: `#live` (`.screen`), `.body`, `.status`, `.connection-state i`, `.connection-state span`, `.status-brand`, `.battery-icon`, `.battery-outline`, `.battery-fill`, `.battery-state span`
- Navigation: `.nav`, `.nav button` (`data-nav="home"|"keyboard"|"media"|"apps"`), `.nav button svg|img|i`, `.nav button span`
- Hero: `.dock-main`, `.dock-main .caption`, `.dock-main .profile-name`, `.dock-main .profile-name span|b|strong|em` (for independent `fg_profile_num` digit color), `.dock-main .micro`
- Stats & Actions: `.dock-stats`, `.dock-stats > div`, `.dock-stats > div label`, `.dock-stats > div b`, `.dock-stats small`, `.full-action`, `.home-shortcuts .quick` / `.row2 .quick`, `.quick span`

### Keyboard (`keyboard`)
- `.profiles`, `.profiles button`, `.profiles button.selected`
- `.scope-row .segmented`, `.scope-row .segmented button.active`, `.scope-row .segmented button:not(.active)`
- `.configured-entry`, `.configured-entry b`
- `.keyboard-grid`, `.tuning-controls`, `.rt-row`, `.rt-row span`, `.rt-row .toggle`
- `.param`, `.param-open`, `.param-open b`, `.param-open small`
- `.parameter-track`, `.parameter-track span`
- `.travel`, `.travel .ruler`, `.polling`, `.polling .select-trigger`

### Media (`media`)
- `.screen-title h2`, `.music-card`, `.album-art`, `.track-title`, `.progress-track`, `.track-time span`
- `.transport`, `.transport button` (`data-track="-1"`, `.play`, `data-track="1"`)
- `.volume-keys` / `.volume` / `[data-volume-step]`, `.row2`, `.row2 .quick`

### Apps (`apps`)
- `.screen-title h2`, `.apps-grid`, `.app-tile` (12 exact `data-go` keys: P1 `album`, `lighting`, `performance`, `knob`, `touch`, `desktop`, `calculator`, `brightness`, `settings`; P2 `todo`, `muyu`, `clock`)
- `.app-tile span`, `.app-tile svg|img|i`, `.app-pagination`, `.app-pagination button`, `.app-pagination span`

### Lighting (`lighting` Tab 1 & Tab 0), Settings (`settings`), Knob (`knob`), Custom Keys (`keys`) & Muyu (`muyu`)
- Lighting Tab 1: `.screen-title .back`, `.screen-title h2`, `.light-tabs`, `.light-tabs button.active`, `.light-tabs button:not(.active)`, `.lamp-diagram`, `.lamp-diagram i`, `.zone-options button` (`.active` / `:not(.active)`), `.lighting-row`, `.sleep-choice .select-trigger`
- Lighting Tab 0: `.lighting-row`, `.light-slider`, `.color-entry`, `.color-entry i`
- Settings: `.screen-title .back`, `.screen-title h2`, `.setting-row`, `.setting-row > span`, `.setting-row .pill`, `.setting-row .select-trigger`
- Volume Knob (`knob`): `.u463`, `.u463-dial`, `.u463-well`, `.u463-kb`, `.u463-cap` (`knobCapMarkup()`), `.u463-ind` / `.u463-ind.custom-ind` (`knobIndicatorMarkup()`)
- Custom Keys (`keys`): `.expansion-page`, `.expansion-page h2`, `.full-exit`, `.custom-key-grid`, `.custom-key-grid .virtual-key` (9 buttons, `<span>` label + optional `::before`/`::after` emblems), `.expansion-pager`
- Wooden Fish (`muyu`): `.muyu-page`, `.muyu-header`, `.muyu-total`, `.muyu-character`, `.muyu-frames` (`data-custom-muyu="1"`), `.muyu-frames > .muyu-frame[data-frame="rest|swing|hit"]` (or `img`), `.muyu-themes`, `.muyu-actions`

---

## 4. Static vs Dynamic Slicing Map (`_capture_generic_assets`)

When baking page backgrounds, the packer hides dynamic text/widgets so only static frames, textures, and artwork enter RGB565/RGB565A8 bitmaps:

| Logical Asset Slot | Source DOM / Clip | Automatically Hidden Selectors / Behavior |
| :--- | :--- | :--- |
| `BG_GLOBAL` | `settings` full `480x480` | Hides `.body > *`, `.status`, `.nav`; skipped (0 Arena) if flat (`stddev <= 2.5`) |
| `BG_STATUS_BAR` | `home` `[0, 0, 480, status_h]` | Hides `.status > *`; included if non-flat or `status_bg_opa > 0` |
| `BG_NAV_BAR` | `home` nav rect | Hides `.nav button`; transparent `RGB565A8` when floating nav |
| `BG_HOME_DOCKED` | `home` body `[0, body_y, 480, body_h]` | Hides `.caption`, `.profile-name`, `.micro`, `.dock-stats label\|b\|small`, `.full-action > *`, `.quick > *`; bakes hero art & card shadows |
| `BG_KEYBOARD` | `keyboard` body | Hides `.configured-entry`, `.param-open`, `.parameter-track`, `.toggle`, labels, `.travel-reading\|max\|fill\|marker`, `.polling` text/trigger; keeps frames & `.travel .ruler` |
| `BG_MEDIA` | `media` body | Hides `.screen-title`, `.album-art`, track text, `.progress-track`, `.track-time`, transport/volume button children, `.row2`/`.quick` |
| `BG_APPS_HEADER` | `apps` `[0, body_y, 480, apps_grid_y-2]` | Hides `h2`, `.apps-grid`, `.app-pagination`; skipped if flat (`stddev <= 4.0`) |
| `FRAME_QUICK_BTN` (`_R`) | `home` `.quick:nth-child(1)` / `(2)` | Hides `.quick > *`; slices separate `FRAME_QUICK_BTN_R` if right button differs (`RGB mean diff > 8.0`) |
| `FRAME_LIST_ROW` | `settings` `.setting-row` | Sliced only when settings card mode is active; hides `.setting-row > *` |
| `FRAME_APP_TILE` | `apps` `.app-tile` | Sliced for non-flat uniform framed tiles; skipped for borderless or flat tiles |
| `NAV_*` / `*_ACTIVE` | `.nav button[data-nav="..."]` | Hides `span`, strips button bg/border; captures inactive & active states separately |
| `APP_*` (12 tiles) | `.app-tile[data-go="..."] svg\|img` | Slices inner SVG/IMG for framed tiles, or whole tile (label hidden) for borderless tiles |
| `MEDIA_*` & `MEDIA_COVER_0` | `.transport` buttons & `.album-art` | Captures `PLAY` (`playing:false`), `PAUSE` (`playing:true`), `PREV`, `NEXT`, and cover; volume `-/+` & chevrons/arrows generated crisply from theme colors |
| `DECO_LIGHT_DIAGRAM` | `.lamp-diagram` (bars hidden) | Falls back to an accent 4-point star if empty |
| `TOUCHPAD_BG` | `touch` `.touch-area` (`.touch-dot` hidden) | Included only if non-flat texture (`stddev > 3.0`) |
| `KNOB_BASE` (`0x4C`) / `KNOB_INDICATOR` (`0x4E`) / `BG_KNOB` (`0x0A`) | `knob` `.u463-dial`, `.u463-ind`, `.u463` | `.u463-dial` (hides `.u463-ind`/`.full-exit`/`.expansion-pager`, centered `280–360 px` square) -> `KNOB_BASE` + `layout.knob_dial`; custom `svg`/`img` in `.u463-ind` at `0deg` (`<= 36x44 px`) -> `KNOB_INDICATOR` (sprite mode, else crisp vector bar); non-flat or distinct `.u463` backdrop (`stddev > 3.0` or diff `> 12`) -> `BG_KNOB` |
| `KB_KEYCAP_EMPTY` (`0x4B`) / `ALT` (`0x72`) / `ALT2` (`0x73`) / `BG_KEYS` (`0x71`) | `keys` `.custom-key-grid .virtual-key` & `.expansion-page` | Clusters 9 keycaps into `1–3` XIP `RGB565A8` sprites (`visibility:hidden` zero-shift capture with `<= 6px` symmetric shadow pad; hides label text while preserving `::before`/`::after` emblems); auto-encodes `keys_slot_style[9]` (variant + `INVERSE_TEXT` + `DECO_BOTTOM`), `keys_text_y_ofs`, `keys_deco_lift_px`; slices `BG_KEYS` (with auto 9-slot Gaussian blur for `backdrop-filter: blur()`) if distinct from `BG_GLOBAL`/flat screen |
| `MUYU_BODY` (`0x50`) / `MALLET` (`0x51`) / `HIT` (`0x6A`) / `BG_MUYU` (`0x6B`) | `theme.json["muyu"]`, `assets/muyu/`, or `muyu` `.muyu-frames` | 3-tier priority (`theme.json["muyu"]` -> `assets/muyu/{rest,swing,hit}.{png,svg}` -> `muyuFrame()` via `.muyu-frames`); shared bbox fitted to `<= 260x220` (`rest`/`swing`/`hit`); non-flat `.muyu-page` backdrop or `muyu.bg` -> `BG_MUYU`; omitted falls back to factory 6-stage fish with theme chrome |
| `CLOCK_CAT..CLOCK_THUMBS` (`0x6C–0x70`) | `clock_faces.json` (or `.clock-art.round` HTML override) | Compiled by `wfce_packer.py` per slot (`WFCE v1` or `CLPK`); `0x70 THUMBS` merges all 4 `148x148` thumbnails + optional `A8` titles (`references/watchfaces.md`) |

---

## 5. Automatic Structural Detection Heuristics

Override any heuristic authoritatively via `theme.json` `hints` if your CSS uses subtle transparency or gradients:

| Feature | Auto-Detection Rule in `html_generic_packer.py` | `theme.json` Override |
| :--- | :--- | :--- |
| Light vs Dark mode | Perceived luma (`0.299R + 0.587G + 0.114B`) of screen bg `>= 140` | `hints.mode` |
| Split vs Merged Stats | Horizontal gap between `.dock-stats > div:nth-child(1)` and `(2)` `>= 4px` | CSS layout |
| Square vs Pill Toggle | `.rt-row .toggle` `border-top-left-radius < height * 0.36` | `hints.switch_shape` |
| Square vs Pill Slider | Mirrors square toggle by default | `hints.slider_shape` |
| Dark Keyboard Panel | Light theme where `.rt-row span` color luma `> 190` | CSS `.rt-row span` color |
| Borderless App Tiles | `.app-tile` alpha `< 20`, no `background-image`, and `border-width < 0.5px` | CSS `.app-tile` |
| Tile Color Pattern | `>= 3` distinct tile colors -> `palette`; 2 alternating colors (`dist > 45`) -> `checker`; else `uniform` | `hints.tile_pattern` |
| Settings Cards Mode | `.setting-row` has bg alpha `>= 40`, radius `>= 4px`, or border `>= 1px` | `hints.settings_cards` |
| Circular Color Swatch | `.color-entry i` `border-radius >= width * 0.45` | CSS `.color-entry i` |
| Outlined/Shadow Hero | `.profile-name` `-webkit-text-stroke-width >= 1px` or opaque `text-shadow` (`alpha >= 180`) | CSS `.profile-name` |
