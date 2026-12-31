---
name: beast80-hub-theme
description: Creates, customizes, visually audits, and validates Format-A HTML/CSS/SVG screen themes and 4-slot freeform WFCE v1 watchfaces (clock_faces.json) for the WLKB BEAST 80 HUB 480x480 / 540x540 square LCD display (BEAST-HUB-V6.2 architecture), ready for one-click compilation, 19-page + 4-clock simulation, and USB flashing in HubThemeStudio.exe. Use whenever the user asks to design, generate, restyle, adapt, preview, or lint a BEAST 80 HUB screen theme, keyboard LCD skin, custom 4-slot watchface pack, custom V6.2 UI look, or Format-A theme bundle. Do not use for embedded C or LVGL firmware editing, STM32/RTOS debugging, USB HID flashing protocols, generic web apps, or non-WLKB keyboard displays.
license: MIT
compatibility: Works with Claude Code, Cursor, OpenAI Codex, Antigravity, Gemini CLI, and OpenCode. Requires Python 3.9+ (stdlib only) for scaffolding/linting and a local Chromium browser (Microsoft Edge or Google Chrome) for 6-page + knob/keys/muyu + 4-clock headless preview rendering.
metadata:
  author: "WLKB"
  version: "6.2.0"
  architecture: "BEAST-HUB-V6.2"
  format: "Format-A"
---

# WLKB BEAST 80 HUB Theme & 4-Watchface Designer (V6.2 Format-A)

Design, scaffold, visually self-critique, and validate production-ready screen themes **plus 4-slot freeform watchfaces** for the **WLKB BEAST 80 HUB** detachable square IPS LCD (`58.3 x 58.3 mm`, `480 x 480 px` logical design space, auto-scaled to `540 x 540 px` at compile/render time).

Every theme produced by this skill follows **Format-A**: an offline, self-contained bundle whose core V6.2 interactive runtime stays frozen while all visual identity lives in `theme.json`, `clock_faces.json`, `BEAST-HUB-V6.2/skin/`, and `BEAST-HUB-V6.2/assets/`. **`HubThemeStudio.exe`** compiles Format-A directories directly into `<slug>_480.theme` / `<slug>_540.theme`, simulates all 19 UI pages (including Custom Keys 3x3) + 4 watchfaces & picker interactively, and flashes over USB in one click.

---

## Progressive Disclosure — Read References Conditionally

Do not guess hardware budgets, probed DOM selectors, icon hooks, or watchface widget keys. Read each focused reference document at the exact step where you need it:

- **Before choosing a color palette, surface metaphor, or layout archetype**, read `references/style-archetypes.md` (verified hex palettes, border weights, nav styles, and control shapes distilled from all 10 official WLKB themes).
- **Before editing `skin/overrides.css` or styling specific page widgets**, read `references/dom-contract.md` (exact DOM selectors probed by `HubThemeStudio.exe`, static-vs-dynamic slicing rules, and structural auto-detection heuristics).
- **Before adding raster textures, gradients, watchface backgrounds, or custom fonts—or when trimming package size**, read `references/firmware-limits.md` (`3.375 MiB` Flash slot cap, `1,408 KiB` SDRAM Arena math, `116` logical asset slots `0x00..0x73`, `396 B` `LayoutExt`, Clock4 `WFCE v1`/`CLPK` + `THUMBS`, and RGB565/LZ4 tradeoffs).
- **Before authoring custom SVG icons, hero illustrations, album art, volume knob caps/pointers, 3-frame wooden fish (Muyu), `.clock-art.round`, or bundling `.ttf`/`.otf` fonts**, read `references/art-and-fonts.md` (`window.BEAST_SKIN` API, knob/muyu alignment laws, icon bounds, and 12-slot offline XIP `lv_binfont` baking rules).
- **Before authoring `clock_faces.json` (Pass D — 4-slot freeform watchfaces)**, read `references/watchfaces.md` (exact `beast-hub-clock-faces/v1` schema, 4-slot mapping `0x6C..0x6F` + `0x70 THUMBS`, all 7 `WFCE v1` widgets, all 15 live data sources, 4 ready-to-use JSON templates, and anti-overlap / `<= 900 KiB` Flash rules).

---

## Non-Negotiable Invariants

1. **Never modify frozen V6.2 core files**: Leave `app.js`, `base.js`, `i18n.js`, `features.js`, `tuning.js`, `todos.js`, `muyu.js`, `themes.js`, `landscape.js`, `faces.js`, `clock.js`, `trio.js`, `volume-dial.js`, `styles.css`, `controls.css`, and other core runtime files untouched. Keep all customization strictly inside `theme.json`, `clock_faces.json`, `skin/tokens.css`, `skin/overrides.css`, `skin/icons.js`, and `assets/`.
2. **Preserve the packer DOM contract**: Never remove or rename `#live`, `.screen`, `?view=screen`, `.status`, `.body`, `.nav`, `.dock-main`, `.dock-stats`, `.full-action`, `.quick`, `.profiles`, `.segmented`, `.toggle`, `.parameter-track`, `.travel .ruler`, `.music-card`, `.album-art`, `.transport`, `.apps-grid`, `.app-tile[data-go]`, `.light-tabs`, `.lamp-diagram`, or `.setting-row`.
3. **100% offline assets only**: Never reference `http://` or `https://` URLs anywhere in HTML, CSS, JS, or `clock_faces.json` (no Google Fonts, no CDN stylesheets, no remote images). Both `scripts/lint_and_preview.py` and offline `HubThemeStudio.exe` reject external URLs.
4. **Never bake dynamic values into static artwork**: Firmware draws live telemetry (connection indicator, battery percentage, profile title, RT status, polling rate `Hz`, switches, sliders, track metadata, setting values, and live watchface time/date/hands) dynamically over static backgrounds. Keep live text zones calm and high-contrast.
5. **Valid ASCII slug everywhere**: Use lowercase `^[a-z0-9][a-z0-9_-]{1,17}$` (2–18 chars). The same slug must match the outer folder (`BEAST-HUB-V6.2-<slug>`), `theme.json` `slug`, and `<html data-look="<slug>">`.
6. **Hardware readability at wrist distance**: On a `58.3 mm` LCD, small low-contrast text disappears. Maintain `>= 4.5:1` contrast for labels and `>= 3:1` for large numerals, watchface hands, and active controls; never put white text on yellow or pastel CTAs.

---

## Mandatory 6-Step Workflow

Execute all six steps in order for every new theme or major restyle.

### Step 1 — Write a Design Concept Card (Anti-AI-Slop Gate)

Before scaffolding files or writing CSS/JSON, write a concise **Design Concept Card** that locks a distinctive, cohesive visual direction across both UI pages and the 4 watchfaces:

```text
DESIGN CONCEPT CARD
- Theme Name & Slug: <Display Name> (`<slug>`)
- Aesthetic Direction & Surface Metaphor: <e.g., matte anodized putty, 16-bit cartridge paper, risograph poster, warm ceramic clay, hinoki washi>
- 5-Color High-Contrast Palette:
  1. Screen Base (`--bg-screen`):    #XXXXXX
  2. Card Surface (`--bg-card`):     #XXXXXX  (Secondary `--bg-card-2`: #XXXXXX)
  3. Primary Ink (`--fg-primary`):   #XXXXXX  (Dim Ink `--fg-dim`: #XXXXXX)
  4. Primary Accent (`--accent`):    #XXXXXX
  5. CTA / Secondary (`--accent-2`): #XXXXXX  (On-Accent Ink `--fg-on-accent`: #XXXXXX)
- Structural Architecture:
  - Mode: light | dark   |   Nav Bar: docked | float   |   Switch & Slider: pill | square
  - Borders & Radii: <0px soft | 1px crisp | 2px hard-ink>, card <N>px, btn <N>px, tile <N>px
  - App Tiles: uniform | checker | palette (or borderless)   |   Settings Rows: cards | flat
- Typography & Icon Voice: <rounded geometric / condensed tech / pixel mono / editorial display + SVG stroke/fill language>
- Volume Knob, Custom Keys (3x3) & Wooden Fish (Muyu): <e.g., brushed knob + 3-column or diagonal inverse keycaps (1..3 variants, optional corner/bottom micro-deco) + 3-frame inline SVG fish or factory fallback>
- 4-Watchface Suite (`clock_faces.json`):
  - Slot 0 (`0x6C`): <e.g., WFCE illustrated/classic analog dial — or factory CLPK cat if requested>
  - Slot 1 (`0x6D`): <e.g., WFCE bold typographic large-digit face>
  - Slot 2 (`0x6F`): <e.g., WFCE dual-arc progress telemetry face — or factory CLPK 3D flip>
  - Slot 3 (`0x6E`): <e.g., WFCE minimal calendar + battery dashboard>
```

**Anti-AI-Slop Rules**:
- **Ban generic AI clichés**: Do NOT default to purple-to-blue gradient backgrounds, muddy dark-glass overlays with faint gray text, generic glowing cyan borders on `#0f172a` without intentional HUD discipline, or rainbow clutter.
- **Commit to one tactile metaphor**: Every surface across all 6 screens AND all 4 watchfaces must obey the same palette, typography, and edge/elevation grammar—never ship mismatched default black clocks inside a warm ceramic or pixel-paper theme.
- **Read `references/style-archetypes.md`** before finalizing colors or control geometry for proven contrast pairs.

### Step 2 — Scaffold the Format-A Directory

Run the bundled zero-dependency Python 3.9+ scaffolder from this skill directory:

```bash
python scripts/init_theme.py \
  --slug <slug> \
  --name "<Theme Display Name>" \
  --out <parent_output_dir> \
  --author "<author_name>" \
  --mode <light|dark|auto>
```

Optional CLI flags: `--description "<short description>"`, `--no-clock-faces` (skip default `clock_faces.json`), `--force` (overwrite an existing directory).

This creates the exact **Format-A** directory contract:

```text
BEAST-HUB-V6.2-<slug>/
├── theme.json                    # Includes "clock_faces": "clock_faces.json"
├── clock_faces.json              # 4-slot freeform WFCE v1 watchface manifest
├── preview/
│   ├── preview_6pages.png        # 6-page UI contact sheet (lint_and_preview.py)
│   ├── preview_knob_muyu.png     # 2x2 Volume Knob + Custom Keys (3x3) + Muyu Rest/Hit sheet
│   └── preview_4clocks.png       # 2x2 4-watchface contact sheet @ 10:10:36 (lint_and_preview.py)
└── BEAST-HUB-V6.2/
    ├── index.html                # <html data-look="<slug>">
    ├── app.js / styles.css / trio.js / ...   (FROZEN core — read-only!)
    ├── skin/
    │   ├── tokens.css            # Semantic CSS tokens (edit first)
    │   ├── overrides.css         # Page-scoped textures, bevels, shadows, float nav, hero, knob/muyu
    │   └── icons.js              # window.BEAST_SKIN hooks (icons, hero, album, clock, knob, muyu)
    └── assets/                   # Local .png/.svg art & optional .ttf/.otf fonts
```

### Step 3 — Configure `theme.json`

Edit `BEAST-HUB-V6.2-<slug>/theme.json` so `HubThemeStudio.exe` receives authoritative metadata, optional local font paths, `clock_faces` link, and structural hints:

```json
{
  "schema": "beast-hub-theme/v6.2",
  "slug": "<slug>",
  "name": "<Theme Display Name>",
  "author": "<author_name>",
  "version": "1.0.0",
  "description": "<One-sentence summary of the aesthetic>",
  "entry": "BEAST-HUB-V6.2/index.html",
  "clock_faces": "clock_faces.json",
  "fonts": { "cjk": "", "ascii": "" },
  "hints": {
    "mode": "light",
    "nav_style": "docked",
    "switch_shape": "pill",
    "slider_shape": "pill",
    "tile_pattern": "uniform",
    "profile_accent": "auto",
    "settings_cards": true
  }
}
```

| `theme.json` Field | Allowed Values | Effect in `HubThemeStudio.exe` |
| :--- | :--- | :--- |
| `clock_faces` | `""` or relative path (`"clock_faces.json"`) | Declares 4-slot watchface manifest compiled into `0x6C..0x70` |
| `muyu` *(optional)* | Object `{ "rest", "swing", "hit", "bg" }` (relative `.png/.svg/.jpg/.jpeg/.webp`) | Explicit local paths for custom 3-frame wooden fish + backdrop (`0x50/0x51/0x6A/0x6B`); omit to use `assets/muyu/`, `muyuFrame()`, or factory 6-stage fish |
| `fonts.cjk` / `fonts.ascii` | `""` or relative path (`"assets/digits.ttf"`) | Overrides auto-scan for 12-slot XIP `lv_binfont` baking |
| `hints.mode` | `"light"` \| `"dark"` \| `"auto"` | Sets `HUB_THEME_FLAG_LIGHT_MODE` authoritatively |
| `hints.nav_style` | `"float"` \| `"docked"` \| `"auto"` | Controls `HUB_THEME_FLAG_FLOAT_NAV` |
| `hints.switch_shape` / `slider_shape` | `"pill"` \| `"square"` \| `"auto"` | Sets `HUB_THEME_EXT2_SWITCH_SQUARE` / `SLIDER_SQUARE` |
| `hints.tile_pattern` | `"uniform"` \| `"checker"` \| `"palette"` \| `"auto"` | Sets `HubThemeTokens.tile_alt_pattern` |
| `hints.profile_accent` / `settings_cards` | `true` \| `false` \| `"auto"` | Sets `PROFILE_ACCENT` / `SETTINGS_CARDS` flags |

### Step 4 — Author the Skin Layer & 4 Custom Watchfaces (`skin/` + `clock_faces.json` + `assets/`)

Work in four disciplined passes while staying inside the `480 x 480 px` budget (`.status` `34 px`, `.body` `384 px`, `.nav` `62 px`; inner width `440 px` with `20 px` side padding):

#### Pass A — Semantic Tokens (`skin/tokens.css`)

Edit the palette block between `/* === THEME PALETTE START === */` and `/* === THEME PALETTE END === */` to synchronize all 6 screens immediately: surfaces (`--bg-screen`, `--bg-card`, `--bg-card-2`, `--bg-wash`, `--bg-pressed`), inks/accents (`--fg-primary`, `--fg-dim`, `--fg-on-accent`, `--accent`, `--accent-2`), borders/radii (`--border-color`, `--border-width`, `--radius-*`), status/nav, switches/sliders, and offline `--font-cjk` / `--font-num`. For bundled local fonts in `assets/`, declare `@font-face` with `url("../assets/my-digits.ttf")`.

#### Pass B — Page & Widget Craft (`skin/overrides.css`)

Read `references/dom-contract.md` before writing custom selectors, and scope every rule under `.screen` (or `html[data-look="<slug>"] .screen`):

- **Floating navigation**: Add `.nav` horizontal/bottom margins + rounded bottom corners, adjust `.body` height, and set `"nav_style": "float"` in `theme.json`.
- **Square retro/pixel controls**: Set `.toggle` border-radius `< height * 0.36`, style `.toggle::after` square with `2px` border, and set `"switch_shape": "square"` + `"slider_shape": "square"`.
- **Checkered or 4-color palette tiles**: Style `.screen[data-page="apps"] .app-tile:nth-child(...)` and set `"tile_pattern": "checker"` or `"palette"`.
- **Volume Knob & Muyu material styling**: Restyle `.screen .u463` using `--well`, `--rim`, `--edge`, `--ridge`, `--groove`, `--cap`, `--glint`, `--ux-accent` (and `.screen .muyu-page[data-muyu-theme]` tokens `--m-bg`, `--m-surface`, `--m-accent`, etc.) so both subpages match your theme palette.
- **Custom Keys 3x3 page (`.screen[data-page="keys"]`)**: Design cohesive 1:1 keycaps using **1–3 distinct visual variants** (e.g., uniform with corner ornament, 3-column palette, or diagonal inverse-color keys + center ornament). `HubThemeStudio.exe` automatically clusters the 9 `.virtual-key` buttons into `0x4B / 0x72 / 0x73` (XIP), detects inverse text (`--fg-on-accent` vs `--fg-primary`), preserves `::before`/`::after` corner or bottom ornaments (use `padding-bottom` on bottom-ornament keys so firmware auto-lifts the label), and synthesizes frosted blur onto `BG_KEYS (0x71)` when `backdrop-filter: blur(...)` is used. Keep keycap shadows `<= 6px` so nothing clips outside the `134x91` tile, and never depend on the top-right HTML edit button (firmware triggers host-configured shortcuts directly).
- **Hero & multi-language hygiene**: Keep `.caption`, `.profile-name`, and `.micro` over clean space or a contrast scrim; leave horizontal room inside `.profiles button`, `.segmented button`, `.quick`, and `.setting-row` for EN/RU/JA/KO/ZH labels.

```css
/* Floating pill nav (pair with hints.nav_style = "float") */
.screen .body { height: 374px; }
.screen .nav { margin: 0 12px 8px; height: 60px; border: 1px solid var(--border-color); border-radius: 26px; }

/* Square retro/pixel toggle & slider (pair with switch_shape/slider_shape = "square") */
.screen .toggle { border-radius: 4px; border: 2px solid var(--fg-primary); padding: 2px; }
.screen .toggle::after { border-radius: 2px; border: 2px solid var(--fg-primary); width: 16px; height: 16px; }
.screen .parameter-track > span::after { border-radius: 3px; border: 2px solid var(--fg-primary); }
```

#### Pass C — Custom Icons & Illustrations (`skin/icons.js` + `assets/`)

Read `references/art-and-fonts.md` before editing `skin/icons.js` or adding images:

- Customize `window.BEAST_SKIN`: `icon(key)` (4 nav + 12 app tiles + media/quick keys), `profile(num)`, `heroMarkup(screenIndex, mode)`, `albumArt()`, optional `clockRoundMarkup(hands)`, optional `knobCapMarkup()` / `knobIndicatorMarkup()`, optional `muyuFrame('rest'|'swing'|'hit')`, and optional `homeCaptionBadge` / `titleBadge` / `slidersIcon`.
- **Volume Knob rules**: Keep `knobCapMarkup()` center emblems `<= 62%` of the knob diameter, leave the outer `68%–88%` ring clean for the rotating indicator, and **never draw a static fake pointer** on the cap. If implementing `knobIndicatorMarkup()`, draw it upright at `0deg` (`<= 36x44 px`); `.u463-ind.custom-ind` hides the default bar automatically.
- **Wooden Fish (Muyu) rules**: Prefer inline vector SVGs via `muyuFrame('rest'|'swing'|'hit')` sharing one exact transparent `viewBox="0 0 260 220"` and center of mass (`hit` uses in-place `scaleY ~0.93` squash + strike contact + 2–3 light sparks; `swing` lifts mallet gently; never shift coordinates or add solid backdrop boxes). Alternatively bundle `assets/muyu/{rest,swing,hit}.{png,svg}` or configure `theme.json["muyu"]`, or omit all to keep the factory 6-stage fish.
- Always suffix every SVG `<clipPath>`, `<linearGradient>`, or `<pattern>` ID inside `heroMarkup(screenIndex, mode)` using `screenIndex` so multi-screen gallery views never collide.
- Read `references/firmware-limits.md` before adding large full-screen PNGs—prefer flat solid screen colors (`0 KiB` resident SDRAM Arena) or clean gradients over noisy photographic grain.

#### Pass D — Custom Watchfaces (`clock_faces.json` + optional `.clock-art.round`)

Read `references/watchfaces.md` before authoring watchfaces. Craft a cohesive **4-watchface suite** in `clock_faces.json` (`schema: "beast-hub-clock-faces/v1"`) that extends your theme's exact palette, material metaphor, and typography into all 4 clock slots (`0..3`):

- **Default creative recommendation**: Author **all 4 slots in `mode: "wfce"`** with distinct functional archetypes (e.g., Slot 0 illustrated/geometric analog dial, Slot 1 bold poster/editorial `img_digits` face, Slot 2 dual-`arc_progress` telemetry dashboard, Slot 3 minimal calendar + battery face), naming each face concisely in `face.name` so `HubThemeStudio.exe` bakes crisp `A8` picker titles into `0x70 THUMBS`.
- **Flexible per-slot mixing**: If the user requests keeping the factory interactive peeking black cat (`slot 0`) or theme-adapted 3D flip clock (`slot 2`), set `"mode": "clpk"` on those slots while crafting custom `wfce` dials for the remaining slots.
- **HTML Round Clock hook (`.clock-art.round`)**: If using `"mode": "html_round"` (or customizing the in-browser clock prototype), implement `window.BEAST_SKIN.clockRoundMarkup(hands)` in `skin/icons.js` and style `.screen .clock-art.round` in `skin/overrides.css`; omitting it preserves the default Round Candy dial.
- **Budget discipline**: Keep `<= 24` widgets and `<= 48` assets per face, avoid noisy raster backgrounds, and target **`<= 900 KiB` compressed total across all 4 watchfaces + `THUMBS`**.

### Step 5 — Lint, Triple Previews & Visual Self-Critique Loop (Mandatory)

Never hand off a theme before running the automated validator and visually inspecting **all three** rendered contact sheets (`preview_6pages.png`, `preview_knob_muyu.png`, and `preview_4clocks.png`).

1. **Run the linter and triple contact-sheet renderer**:
   ```bash
   python scripts/lint_and_preview.py <path/to/BEAST-HUB-V6.2-slug>
   ```
   - CLI options: `--no-browser` (static-only CI audit including `theme.json["muyu"]` and `clock_faces.json` validation), `--out-preview <path>`, `--out-knob-muyu-preview <path>`, `--out-clocks-preview <path>`, `--json`.
2. **Fix every static, schema, and DOM error first**: Eliminate `theme.json` (`muyu` / `fonts` / `hints`) & `clock_faces.json` schema errors, invalid widget types or data sources, missing local `src`/`font` files, accidental `http(s)://` URLs, JS exceptions, or missing DOM selectors until exit code is `0`.
3. **Visually inspect `preview/preview_6pages.png` (6-Point UI Checklist)**:
   - **Home**: Hero heading (`Profile 1`) separated from artwork; crisp RT/Hz numerals; clear CTA and quick button ink contrast.
   - **Keyboard**: Profile tabs, scope segmented bar, RT toggle, 3 actuation boxes, sliders, right travel ruler, and polling dropdown aligned with zero clipping.
   - **Media**: Custom `albumArt()` clean inside `.album-art`; track title, progress bar, transport, volume keys, and bottom quick buttons well-spaced.
   - **Apps**: All 9 page-1 tiles evenly aligned; bold centered SVG icons; legible pagination. (Also verify CSS/icon coverage for Apps Page 2 `todo`/`muyu`/`clock` and Lighting Tab 0 FX controls.)
   - **Lighting**: Back button, tabs, lamp diagram, zone buttons, and sleep dropdown distinct with unmistakable active states.
   - **Settings**: Row labels and right-hand pill/dropdown controls aligned and high-contrast.
4. **Visually inspect `preview/preview_knob_muyu.png` (2x2 Knob, Custom Keys & Muyu Checklist)**:
   - **`01 · KNOB`**: Center emblem stays `<= 62%` of knob diameter; outer `68%–88%` track is clean and high-contrast; exactly one rotating pointer is visible (zero double-pointer ghosting or baked fake pointer); crisp bezel and zero clipping.
   - **`02 · CUSTOM KEYS (3×3)`**: All 9 `.virtual-key` caps follow your theme metaphor (not stock dark metallic keycaps), stay within `1–3` distinct keycap styles, keep crisp label contrast (inverse keys match `--fg-on-accent`), avoid text overlapping any bottom/corner `::before`/`::after` emblem, and keep shadows `<= 6px`.
   - **`03 · MUYU (REST)` vs `04 · MUYU (HIT)`**: Compare side-by-side — both frames share the exact same center of mass and transparent footprint (zero horizontal/vertical jumping between rest and hit), clean in-place squash/contact, and zero opaque backdrop box or broken-image icon.
5. **Visually inspect `preview/preview_4clocks.png` (4-Watchface Checklist @ `10:10:36`)**:
   - **Dial Balance & Pivots**: Are analog hand pivots centered cleanly beneath the axle cap? Do hands avoid colliding with date/battery pills at `10:10:36`?
   - **Legibility & Contrast**: Do large `img_digits`, `text_label` dates, and `arc_progress` tracks pop crisply against `bg_color`/`bg_image` at `58.3 mm` wrist scale (and still read clearly shrunk to `148x148` picker thumbnails)?
   - **Safe Margins & Theme Cohesion**: Are ticks, arcs, and corner cards comfortably inside `[20..460]` with zero edge clipping, and do all 4 watchfaces unmistakably belong to the same theme palette?
6. **Iterate until spotless**: Fix every defect in `skin/*`, `theme.json`, or `clock_faces.json`, re-run `scripts/lint_and_preview.py`, and re-inspect all contact sheets until every check passes with **0 lint errors**.

### Step 6 — Handoff to `HubThemeStudio.exe`

Deliver a concise handoff summary containing:

1. **Output path**: `BEAST-HUB-V6.2-<slug>/` (including `theme.json`, `clock_faces.json`, `preview/preview_6pages.png`, `preview/preview_knob_muyu.png`, `preview/preview_4clocks.png`, and `BEAST-HUB-V6.2/`).
2. **Design & verification summary**: Final 5-color palette, `theme.json` hints, 4 watchface slot summaries (`mode`, title, visual style), bundled icons/fonts, and `lint_and_preview.py` pass confirmation (`0 errors`).
3. **Compilation, simulation & flashing steps for the user**:
   - Launch **`HubThemeStudio.exe`** on Windows (all-in-one theme compiler, 19-page + 4-clock simulator, and USB flasher).
   - Select `BEAST-HUB-V6.2-<slug>` (or its `theme.json` / `BEAST-HUB-V6.2/index.html`).
   - Pick target resolutions (`480x480`, `540x540`, or both) and click **Pack** to compile `<slug>_480.theme` and `<slug>_540.theme` (including Custom Keys 3x3 keycaps `0x4B/0x72/0x73` + optional `BG_KEYS 0x71` and all 5 Clock4 LZ4 slots `0x6C..0x70`).
   - Test all 19 UI pages (including Custom Keys 3x3) plus all 4 watchfaces and the 2x2 clock picker inside the interactive simulator, verify Flash usage (`<= 3.375 MiB`) and SDRAM Arena peak (`<= 1,408 KiB`), then flash directly to External Slot A or Slot B via one-click USB flashing.

---

## Troubleshooting Quick Reference

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Lint fails: external URL detected | Google Fonts `@import` or `https://` asset link in CSS/HTML/JS/JSON | Remove all remote URLs; bundle local `.ttf`/`.svg`/`.png` in `assets/` |
| Lint fails: missing local asset | Broken relative path in `url(...)`, `theme.json`, or `clock_faces.json` | Verify path relative to file (`skin/*.css` -> `../assets/`; `theme.json`/`clock_faces.json` -> `assets/` or `BEAST-HUB-V6.2/assets/`) |
| `clock_faces.json` widget error | Invalid `type` (not in 7), invalid `source` (not in 16), or `> 24` widgets | Check `references/watchfaces.md` for exact enums and widget caps |
| Analog hands or digits clip at edge | Coordinates outside `[20..460]` or oversized `diameter` / `length` | Keep `diameter <= 440`, hand `length <= 190`, and margins `>= 20 px` |
| Hero text clipped or obscured | Hero SVG/PNG extends across the left text column of `.dock-main` | Anchor focal art to the right half of `.dock-main` or add a clean scrim |
| Wrong light/dark or nav style after packing | Transparent CSS backgrounds fooled DOM auto-heuristics | Set `hints.mode` and `hints.nav_style` explicitly in `theme.json` |
| `540x540` build approaches Arena or Flash cap | Noisy full-screen PNGs across UI pages or watchfaces | Use flat solid screen base (`0 KiB` resident Arena) + procedural `arc_progress`/`ticks` watchfaces; see `references/firmware-limits.md` |
| Double pointer on Volume Knob | Static pointer drawn inside `.u463-cap` or missing `.custom-ind` | Never draw a pointer inside `knobCapMarkup()`; put custom pointers exclusively in `knobIndicatorMarkup()` (`<= 36x44 px` at `0deg`) |
| Muyu jumps or shifts when tapped | `rest`/`swing`/`hit` use different `viewBox` sizes or centroids | Share one identical transparent `viewBox="0 0 260 220"` and anchor across all 3 frames; verify side-by-side in `preview_knob_muyu.png` |
| Gallery preview shows broken clip paths | Duplicate `<clipPath id="...">` across screens | Suffix all SVG `<defs>` IDs with `screenIndex` inside `heroMarkup(screenIndex, mode)` |
