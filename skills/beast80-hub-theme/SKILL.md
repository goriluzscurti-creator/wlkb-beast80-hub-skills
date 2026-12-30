---
name: beast80-hub-theme
description: Creates, customizes, visually audits, and validates Format-A HTML/CSS/SVG screen themes for the WLKB BEAST 80 HUB 480x480 / 540x540 square LCD display (BEAST-HUB-V6.2 architecture), ready for one-click compilation into hardware .theme packages by HubThemeBuilder.exe. Use whenever the user asks to design, generate, restyle, adapt, preview, or lint a BEAST 80 HUB screen theme, keyboard LCD skin, custom V6.2 UI look, or Format-A theme bundle (for example retro pixel, Bauhaus, cybernetic HUD, cozy illustrated, minimalist monochrome, editorial print, or seasonal aesthetics). Do not use for embedded C or LVGL firmware editing, STM32/RTOS debugging, USB HID flashing protocols, generic web apps, or non-WLKB keyboard displays.
license: MIT
compatibility: Works with Claude Code, Cursor, OpenAI Codex, Antigravity, Gemini CLI, and OpenCode. Requires Python 3.9+ for scaffolding/linting and a local Chromium browser (Microsoft Edge or Google Chrome) for 6-page headless preview rendering.
metadata:
  author: "WLKB"
  version: "6.2.0"
  architecture: "BEAST-HUB-V6.2"
  format: "Format-A"
---

# WLKB BEAST 80 HUB Theme Designer (V6.2 Format-A)

Design, scaffold, visually self-critique, and validate production-ready screen themes for the **WLKB BEAST 80 HUB** detachable square IPS LCD (`58.3 x 58.3 mm`, `480 x 480 px` logical design space, auto-scaled to `540 x 540 px` at compile time).

Every theme produced by this skill follows **Format-A**: an offline, self-contained bundle whose core V6.2 interactive runtime stays frozen while all visual identity lives in `theme.json`, `BEAST-HUB-V6.2/skin/`, and `BEAST-HUB-V6.2/assets/`. `HubThemeBuilder.exe` consumes a Format-A directory directly—no custom Python packer module is required.

---

## Progressive Disclosure — Read References Conditionally

Do not guess hardware budgets, probed DOM selectors, or icon hooks. Read each focused reference document at the exact step where you need it:

- **Before choosing a color palette, surface metaphor, or layout archetype**, read `references/style-archetypes.md` (verified hex palettes, border weights, nav styles, and control shapes distilled from all 10 official WLKB themes).
- **Before editing `skin/overrides.css` or styling specific page widgets**, read `references/dom-contract.md` (exact DOM selectors probed by `HubThemeBuilder.exe`, static-vs-dynamic slicing rules, and structural auto-detection heuristics).
- **Before adding raster textures, gradients, or custom fonts—or when trimming package size**, read `references/firmware-limits.md` (`2.25 MiB` Flash slot cap, `1,408 KiB` SDRAM Arena math, 108 logical asset slots, and RGB565/LZ4 tradeoffs).
- **Before authoring custom SVG icons, hero illustrations, album art, or bundling `.ttf`/`.otf` fonts**, read `references/art-and-fonts.md` (`window.BEAST_SKIN` API, icon bounding boxes, and 12-slot offline XIP `lv_binfont` baking rules).

---

## Non-Negotiable Invariants

1. **Never modify frozen V6.2 core files**: Leave `app.js`, `base.js`, `i18n.js`, `features.js`, `tuning.js`, `todos.js`, `muyu.js`, `themes.js`, `landscape.js`, `faces.js`, `clock.js`, `volume-dial.js`, `styles.css`, `controls.css`, and other core runtime files untouched. Keep all customization strictly inside `theme.json`, `skin/tokens.css`, `skin/overrides.css`, `skin/icons.js`, and `assets/`.
2. **Preserve the packer DOM contract**: Never remove or rename `#live`, `.screen`, `?view=screen`, `.status`, `.body`, `.nav`, `.dock-main`, `.dock-stats`, `.full-action`, `.quick`, `.profiles`, `.segmented`, `.toggle`, `.parameter-track`, `.travel .ruler`, `.music-card`, `.album-art`, `.transport`, `.apps-grid`, `.app-tile[data-go]`, `.light-tabs`, `.lamp-diagram`, or `.setting-row`.
3. **100% offline assets only**: Never reference `http://` or `https://` URLs anywhere in HTML, CSS, or JS (no Google Fonts, no external CDN stylesheets, no remote images). Both `scripts/lint_and_preview.py` and offline `HubThemeBuilder.exe` reject external URLs.
4. **Never bake dynamic values into static artwork**: Firmware draws live telemetry (connection indicator, battery percentage, profile title, RT status, polling rate `Hz`, toggle switches, actuation sliders, track metadata, progress bars, and setting values) dynamically over sliced static backgrounds. Keep live text zones visually calm and high-contrast.
5. **Valid ASCII slug everywhere**: Use lowercase `^[a-z0-9][a-z0-9_-]{1,17}$` (2–18 chars). The same slug must match the outer folder (`BEAST-HUB-V6.2-<slug>`), `theme.json` `slug`, and `<html data-look="<slug>">`.
6. **Hardware readability at wrist distance**: On a `58.3 mm` LCD, small low-contrast text disappears. Maintain `>= 4.5:1` contrast for labels and `>= 3:1` for large numerals and active controls; never put white text on yellow or pastel CTAs.

---

## Mandatory 6-Step Workflow

Execute all six steps in order for every new theme or major restyle.

### Step 1 — Write a Design Concept Card (Anti-AI-Slop Gate)

Before scaffolding files or writing CSS, write a concise **Design Concept Card** that locks a distinctive, cohesive visual direction:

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
  - Mode: light | dark
  - Nav Bar: docked | float
  - Switch & Slider Shape: pill | square
  - Borders & Radii: <0px soft | 1px crisp | 2px hard-ink>, card <N>px, btn <N>px, tile <N>px
  - App Tiles: uniform | checker | palette (or borderless illustrated)
  - Settings Rows: cards (boxed) | flat dividers
- Typography & Icon Voice: <rounded geometric / condensed tech / pixel mono / editorial display + matching SVG stroke or fill language>
```

**Anti-AI-Slop Rules**:
- **Ban generic AI clichés**: Do NOT default to purple-to-blue gradient backgrounds, muddy dark-glass overlays with faint gray text, generic glowing cyan borders on `#0f172a` without intentional HUD discipline, or rainbow clutter.
- **Commit to one tactile metaphor**: Every surface across all 6 screens (status bar, hero, stat cards, primary CTA, keyboard controls, media card, 3x3 app grid, lighting diagram, settings rows, bottom nav) must obey the same edge/elevation grammar—never mix soft clay pillows with harsh 2px pixel outlines.
- **Read `references/style-archetypes.md`** before finalizing colors or control geometry if you want proven contrast pairs from the 10 official WLKB benchmarks.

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

Optional CLI flags: `--description "<short description>"`, `--force` (overwrite an existing directory).

This creates the exact **Format-A** directory contract:

```text
BEAST-HUB-V6.2-<slug>/
├── theme.json
├── preview/
│   └── preview_6pages.png        # Rendered by scripts/lint_and_preview.py
└── BEAST-HUB-V6.2/
    ├── index.html                # <html data-look="<slug>">
    ├── app.js / styles.css / i18n.js / ...   (FROZEN core — read-only!)
    ├── skin/
    │   ├── tokens.css            # Semantic CSS tokens (edit first)
    │   ├── overrides.css         # Page-scoped textures, bevels, shadows, float nav, hero
    │   └── icons.js              # window.BEAST_SKIN hook (SVG icons, heroMarkup, albumArt, profile)
    └── assets/                   # Local .png/.svg art & optional .ttf/.otf fonts
```

### Step 3 — Configure `theme.json`

Edit `BEAST-HUB-V6.2-<slug>/theme.json` so `HubThemeBuilder.exe` receives authoritative metadata, optional local font paths, and structural hints:

```json
{
  "schema": "beast-hub-theme/v6.2",
  "slug": "<slug>",
  "name": "<Theme Display Name>",
  "author": "<author_name>",
  "version": "1.0.0",
  "description": "<One-sentence summary of the aesthetic>",
  "entry": "BEAST-HUB-V6.2/index.html",
  "fonts": {
    "cjk": "",
    "ascii": ""
  },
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

| `theme.json` Field | Allowed Values | Effect in `HubThemeBuilder.exe` |
| :--- | :--- | :--- |
| `fonts.cjk` / `fonts.ascii` | `""` or relative path (e.g. `"assets/digits.ttf"`) | Overrides auto-scan for 12-slot XIP `lv_binfont` baking |
| `hints.mode` | `"light"` \| `"dark"` \| `"auto"` | Sets `HUB_THEME_FLAG_LIGHT_MODE` authoritatively |
| `hints.nav_style` | `"float"` \| `"docked"` \| `"auto"` | Controls `HUB_THEME_FLAG_FLOAT_NAV` |
| `hints.switch_shape` | `"pill"` \| `"square"` \| `"auto"` | Sets `HUB_THEME_EXT2_SWITCH_SQUARE` |
| `hints.slider_shape` | `"pill"` \| `"square"` \| `"auto"` | Sets `HUB_THEME_EXT2_SLIDER_SQUARE` |
| `hints.tile_pattern` | `"uniform"` \| `"checker"` \| `"palette"` \| `"auto"` | Sets `HubThemeTokens.tile_alt_pattern` |
| `hints.profile_accent` | `true` \| `false` \| `"auto"` | Sets `HUB_THEME_STYLE_PROFILE_ACCENT` |
| `hints.settings_cards` | `true` \| `false` \| `"auto"` | Sets `HUB_THEME_EXT_FLAG_SETTINGS_CARDS` |

### Step 4 — Author the Skin Layer (`skin/` + `assets/`)

Work in three disciplined passes and keep all layout geometry inside the `480 x 480 px` budget:

- **Shell budget**: `.status` `34 px` (valid `20–56`), `.body` `384 px` (`>= 200`), `.nav` `62 px` (valid `44–92`).
- **Page budgets inside `.body` (`480 x 384 px`, `20 px` side padding -> `440 px` inner width)**:
  - **Home**: `.dock-main` `~146 px`, `.dock-stats` `~86 px`, `.full-action` `~43 px`, `.home-shortcuts .quick` `~48 px`.
  - **Keyboard**: `.tuning-toolbar` `37 px`, `.scope-row` `36 px`, `.keyboard-grid` `210 px` (left `.tuning-controls` + right `48 px` `.travel .ruler`), `.polling` `36 px`.
  - **Media**: `.screen-title` `34 px`, `.music-card` (`.album-art` `93 x 93 px`), `.transport` `~96–102 px`, volume row `~42 px`, `.row2 .quick` `~48 px`.
  - **Apps**: `.screen-title` `34 px`, `.apps-grid` `255 px` (`3 x 3` tiles, `79 px` each, `9 px` gap), `.app-pagination` `30 px`.
  - **Lighting & Settings**: `.screen-title` (with `.back` `36 x 34 px`), `.light-tabs` `~35 px`, `.zone-layout` `112 px`, `.setting-row` `54–58 px`.

#### Pass A — Semantic Tokens (`skin/tokens.css`)

Edit the palette block between `/* === THEME PALETTE START === */` and `/* === THEME PALETTE END === */`. Because `tokens.css` already wires every core screen to these variables, updating them synchronizes all 6 screens immediately:

- **Surfaces**: `--bg-screen`, `--bg-card`, `--bg-card-2`, `--bg-wash`, `--bg-pressed`
- **Ink & Accents**: `--fg-primary`, `--fg-dim`, `--fg-on-accent`, `--accent`, `--accent-2`
- **Borders & Radii**: `--border-color`, `--border-width`, `--radius-card`, `--radius-card-sm`, `--radius-btn`, `--radius-tile`, `--radius-pill`, `--radius-input`
- **Status & Nav**: `--status-bg`, `--status-fg`, `--status-brand-fg`, `--status-dot-ok`, `--status-dot-off`, `--batt-fg`, `--batt-fill`, `--batt-low`, `--nav-bg`, `--nav-fg`, `--nav-active-fg`, `--nav-border-color`, `--nav-border-width`, `--nav-radius-top`, `--nav-radius-bottom`
- **Controls & Fonts**: `--switch-off-bg`, `--switch-on-bg`, `--switch-knob`, `--slider-track`, `--slider-fill`, `--slider-knob`, `--font-cjk`, `--font-num`
- If bundling a local display font in `assets/`, declare `@font-face` at the top of `skin/tokens.css` using a relative path from `skin/` to `assets/` (for example `url("../assets/my-digits.ttf")` in CSS, and `assets/hero.png` inside `skin/icons.js`).

#### Pass B — Page & Widget Craft (`skin/overrides.css`)

Read `references/dom-contract.md` before writing custom selectors, and organize overrides under the starter's 6 commented sections (`Status & Navigation`, `Home Hero & Cards`, `Keyboard`, `Media`, `Apps`, `Lighting & Settings`):

- Scope every rule under `.screen` (or `html[data-look="<slug>"] .screen`) so the host desktop preview frame stays intact.
- **Floating navigation**: Add horizontal and bottom margin + rounded bottom corners to `.screen .nav`, adjust `.screen .body` height cleanly, and set `"nav_style": "float"` in `theme.json`.
- **Square retro/pixel controls**: Set `.screen .toggle` border-radius `< height * 0.36`, style `.screen .toggle::after` square with `2px` border, and set `"switch_shape": "square"` and `"slider_shape": "square"` in `theme.json`.
- **Checkered or 4-color palette tiles**: Style `.screen[data-page="apps"] .app-tile` with `:nth-child(...)` surface colors and set `"tile_pattern": "checker"` or `"palette"` in `theme.json`.
- **Hero text legibility**: Keep `.caption`, `.profile-name`, and `.micro` over clean negative space or a subtle contrast scrim—never let artwork cross behind the profile heading.
- **Multi-language resilience**: Keep horizontal breathing room inside `.profiles button`, `.segmented button`, `.quick`, and `.setting-row` so English, Russian, Japanese, Korean, and Chinese labels never clip.

**High-Leverage Override Recipes (`skin/overrides.css`)**:

```css
/* Floating pill bottom nav (pair with theme.json hints.nav_style = "float") */
.screen .body { height: 374px; }
.screen .nav {
  margin: 0 12px 8px;
  height: 60px;
  border: 1px solid var(--border-color);
  border-radius: 26px;
}

/* Square retro/pixel toggle & slider (pair with switch_shape/slider_shape = "square") */
.screen .toggle { border-radius: 4px; border: 2px solid var(--fg-primary); padding: 2px; }
.screen .toggle::after { border-radius: 2px; border: 2px solid var(--fg-primary); width: 16px; height: 16px; }
.screen .parameter-track > span::after { border-radius: 3px; border: 2px solid var(--fg-primary); }

/* 4-color Bauhaus / palette app tiles (pair with hints.tile_pattern = "palette") */
.screen[data-page="apps"] .app-tile:nth-child(4n+1) { background: #fff8eb; }
.screen[data-page="apps"] .app-tile:nth-child(4n+2) { background: #fde2dd; }
.screen[data-page="apps"] .app-tile:nth-child(4n+3) { background: #dce9fb; }
.screen[data-page="apps"] .app-tile:nth-child(4n+4) { background: #fef1c7; }
```

#### Pass C — Custom Icons & Illustrations (`skin/icons.js` + `assets/`)

Read `references/art-and-fonts.md` before modifying `skin/icons.js` or adding images:

- Customize `window.BEAST_SKIN`: `icon(key)` (4 nav + 12 app tiles + media/quick keys), `profile(num)`, `heroMarkup(screenIndex, mode)`, `albumArt()`, and optional `homeCaptionBadge` / `titleBadge` / `slidersIcon`.
- Always suffix every SVG `<clipPath>`, `<linearGradient>`, or `<pattern>` ID inside `heroMarkup(screenIndex, mode)` using `screenIndex` so multi-screen gallery views never collide.
- Read `references/firmware-limits.md` before adding large full-screen PNGs—prefer flat solid screen colors (`0 KiB` resident SDRAM Arena!) or clean CSS gradients over noisy full-page photographic grain.

### Step 5 — Lint, Preview & Visual Self-Critique Loop (Mandatory)

Never hand off a theme before running the automated validator and visually inspecting all 6 rendered screens.

1. **Run the linter and 6-page contact-sheet renderer**:
   ```bash
   python scripts/lint_and_preview.py <path/to/BEAST-HUB-V6.2-slug>
   ```
   - CLI options:
     - `--no-browser`: Static-only audit (zero external dependencies; ideal for headless CI).
     - `--out-preview <path>`: Override default `<theme_dir>/preview/preview_6pages.png`.
     - `--json`: Emit machine-readable diagnostic report.
2. **Fix every static and DOM error first**: Eliminate schema violations, broken local asset paths, accidental `http(s)://` URLs, JS console/page exceptions, or missing DOM selectors until exit code is `0`.
3. **Open and visually inspect `preview/preview_6pages.png`**:
   Read the rendered 6-page contact sheet with your image-viewing tool and audit every page against this **6-Point Visual Critique Checklist**:
   - **Home**: Is the hero heading (`Profile 1`) cleanly separated from artwork? Are RT status and polling rate numerals crisp? Do the CTA bar and two quick shortcut buttons show clear hierarchy and readable ink?
   - **Keyboard**: Are profile tabs, All-Keys/Single-Key segmented toggle, RT switch, three actuation value boxes, slider tracks/knobs, right-hand vertical travel ruler, and polling dropdown all aligned with zero overlap or clipping?
   - **Media**: Does custom `albumArt()` sit cleanly inside `.album-art`? Are track title, progress bar, prev/play/next buttons, wide volume keys, and bottom quick buttons well-spaced and high-contrast?
   - **Apps**: Are all 9 page-1 tiles evenly aligned in the `3 x 3` grid? Are SVG icons centered, bold, and clearly readable against each tile surface? Is the pagination control legible?
   - **Lighting**: Are the back button, segmented tabs, lamp zone diagram bars, zone option buttons, and sleep dropdown distinct with unmistakable active-vs-inactive states?
   - **Settings**: Are row labels and right-hand pill/dropdown controls cleanly aligned, unobstructed, and properly contrasted?
   - **Secondary views (beyond the 6-page contact sheet)**: Note that `preview_6pages.png` renders **Apps Page 1** (first 9 tiles) and **Lighting Tab 1** (lamp zones & sleep). Before finishing, double-check your CSS and `skin/icons.js` coverage for **Apps Page 2** (`todo`, `muyu`, `clock` tiles and SVG icons) and **Lighting Tab 0** (`.lighting-row`, `.light-slider`, `.color-entry`, `.recent-colors`) so secondary screens match the same visual standard.
4. **Iterate until spotless**: Fix every visual defect in `skin/tokens.css`, `skin/overrides.css`, or `skin/icons.js`, then re-run `scripts/lint_and_preview.py` and re-inspect `preview/preview_6pages.png` until all 6 pages pass with **0 lint errors**.

### Step 6 — Handoff to `HubThemeBuilder.exe`

Deliver a concise handoff summary containing:

1. **Output path**: `BEAST-HUB-V6.2-<slug>/` (including `theme.json`, `preview/preview_6pages.png`, and `BEAST-HUB-V6.2/`).
2. **Design & verification summary**: Final 5-color palette, `theme.json` hints, custom icons/fonts bundled, and `lint_and_preview.py` pass confirmation (`0 errors`).
3. **Compilation steps for the user**:
   - Launch **`HubThemeBuilder.exe`** on Windows.
   - Select the `BEAST-HUB-V6.2-<slug>` directory (or its `theme.json` / `BEAST-HUB-V6.2/index.html`).
   - Select target resolutions (`480x480`, `540x540`, or both) and click **Pack** to compile `<slug>_480.theme` and `<slug>_540.theme`.
   - Inspect the built-in 6-page firmware-decoded preview, MAD score, Flash slot usage (`<= 2.25 MiB`), and SDRAM Arena peak (`<= 1,408 KiB`), then flash the `.theme` package to External Slot A or Slot B via the WLKB HUB utility.

---

## Troubleshooting Quick Reference

| Symptom | Cause | Fix |
| :--- | :--- | :--- |
| Lint fails: external URL detected | Google Fonts `@import` or `https://` asset link in CSS/HTML/JS | Remove all remote URLs; bundle local `.ttf`/`.svg`/`.png` in `assets/` |
| Lint fails: missing local asset | Broken relative path in `url(...)` or `theme.json` `fonts.*` | Verify path relative to file (`skin/*.css` -> `assets/`; `theme.json` -> `assets/` or `BEAST-HUB-V6.2/assets/`) |
| Hero text clipped or obscured | Hero SVG/PNG extends across the left text column of `.dock-main` | Anchor focal art to the right half of `.dock-main` or add a clean contrast scrim |
| Wrong light/dark or nav style after packing | Transparent CSS backgrounds fooled DOM auto-heuristics | Set `hints.mode` and `hints.nav_style` explicitly in `theme.json` |
| Square switches compile as pills | `.toggle` border-radius `>= height * 0.36` | Reduce `.toggle` radius and set `"switch_shape": "square"` in `theme.json` |
| `540x540` build approaches Arena or Flash cap | High-noise full-screen raster PNGs across pages | Use flat solid base color (`0 KiB` resident Arena) or clean gradients; see `references/firmware-limits.md` |
| Custom SVG icon looks faint or jagged | Hairline stroke `< 1.2 px` or `filter: blur()` halo | Use `stroke-width` `1.8–2.4` or crisp fills; remove blur filters on small icons |
| Gallery preview shows broken clip paths | Duplicate `<clipPath id="...">` across screens | Suffix all SVG `<defs>` IDs with `screenIndex` inside `heroMarkup(screenIndex, mode)` |
