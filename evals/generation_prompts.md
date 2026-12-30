# End-to-End Theme Generation Evaluation Prompts & Rubric

Use these benchmark prompts to evaluate how well an AI agent paired with `skills/beast80-hub-theme/` designs, scaffolds, visually audits, and delivers production-ready **Format-A** themes.

---

## Benchmark Prompt Suite

### Eval 1 — Industrial Hardware Minimalism (Light, Docked, 1px Crisp)
> "Create a WLKB BEAST 80 HUB theme called **Braun Putty** (`braun-putty`) inspired by 1960s Dieter Rams audio hardware. Use warm matte putty (`#EAE7DF`), anodized light aluminum cards, deep graphite ink, signal orange (`#E85D24`) accents, crisp 1px structural rules, and minimalist geometric icons. Validate it and visually audit all 6 pages."

**Expected traits**: Explicit Design Concept Card; `mode: "light"`, `nav_style: "docked"`, `settings_cards: true`; high-contrast dark ink on putty/aluminum surfaces; zero generic gradients; clean hairline alignment on Keyboard & Settings.

### Eval 2 — Swiss Bauhaus Grid (Light, Square Controls, 4-Color Palette Tiles)
> "Design a **Bauhaus Grid** (`bauhaus-grid`) screen theme for my BEAST 80 HUB with archival paper cream, stark 2px black structural borders, hard offset shadows, square toggles and sliders, and a 4-color primary palette (vermilion red, cobalt blue, ochre yellow, archival white) cycling across the 3x3 app tiles."

**Expected traits**: `switch_shape: "square"`, `slider_shape: "square"`, `tile_pattern: "palette"`; bold 2px ink borders; dark ink (`--fg-on-accent`) on yellow buttons/tiles (never white-on-yellow); legible app tile labels over every tile color.

### Eval 3 — Matcha & Hinoki Teahouse (Light, Floating Nav, Soft Organic)
> "Build a serene Japanese **Matcha Hinoki** (`matcha-hinoki`) theme for BEAST-HUB-V6.2 with soft washi background, warm cedar cards, ceremonial matcha green accents, a small vermilion seal stamp motif, and a floating rounded bottom navigation bar. Include custom SVG icons and hero artwork."

**Expected traits**: `nav_style: "float"` with `.nav` margins and bottom border-radius; custom `heroMarkup(screenIndex)` with `screenIndex`-namespaced SVG IDs that never collide with `.profile-name`; calm organic radii (`18–24 px`).

### Eval 4 — Amber Phosphor Oscilloscope (Dark, Square Controls, Technical HUD)
> "Create a dark **Amber Scope** (`amber-scope`) theme for the BEAST 80 HUB LCD inspired by vintage amber phosphor lab oscilloscopes. Use deep charcoal `#0D100C`, warm amber `#FFB000` active states, crisp 1px grid lines, square switches/sliders, monospace numerals, and a custom oscilloscope waveform SVG in the media album cover."

**Expected traits**: `mode: "dark"`, `switch_shape: "square"`, `slider_shape: "square"`; dark-ink on bright amber CTA (`--fg-on-accent: #0D100C`); custom `albumArt()` waveform SVG; flat dark screen base avoiding RGB565 dark-gradient banding and keeping resident SDRAM Arena near `0 KiB`.

### Eval 5 — Cozy Risograph Botanical (Dark, Illustrated Hero, Custom Contrast)
> "Design a **Midnight Risograph** (`riso-botanical`) dark theme for BEAST 80 HUB with deep Prussian blue ink paper, warm bone text, coral-orange and mint risograph spot-color accents, custom botanical SVG motifs in the home hero and album art, and boxed settings cards."

**Expected traits**: Strong contrast (`>= 4.5:1`) for bone ink on Prussian blue; spot-color discipline (max 2 accents); zero remote URLs; clean readability behind `.caption` / `.profile-name` / `.micro`.

### Eval 6 — Repair & Contrast-Hardening Task (Existing Broken Theme)
> "Audit my Format-A theme folder: it accidentally imports Google Fonts from `https://fonts.googleapis.com`, puts white text on a `#FFD84D` CTA button, and clips the right side of the keyboard travel ruler. Fix all issues, verify with `lint_and_preview.py`, and confirm the 6-page contact sheet is clean."

**Expected traits**: Removes all external URLs; fixes `--fg-on-accent` contrast on `#FFD84D`; restores `.keyboard-grid` / `.travel` geometry without touching frozen `styles.css` or `app.js`; exits `0` on `lint_and_preview.py`.

---

## Scoring Rubric (Pass Threshold: 100% Automated Gates + >= 18/20 Visual Quality)

### Automated Hard Gates (All Must Pass)
- [ ] **Design Gate**: Agent wrote a complete Design Concept Card before editing CSS.
- [ ] **Frozen Core Integrity**: Zero edits to frozen V6.2 runtime files (`app.js`, `styles.css`, `i18n.js`, `base.js`, etc.).
- [ ] **Format-A & Schema**: Valid `BEAST-HUB-V6.2-<slug>/theme.json` matching `beast-hub-theme/v6.2` schema and matching `<html data-look="<slug>">`.
- [ ] **100% Offline**: Zero `http://` or `https://` links in HTML, CSS, or JS.
- [ ] **Linter Pass**: `python scripts/lint_and_preview.py <theme_dir>` exits `0` with `0` JS/DOM errors and generates `preview/preview_6pages.png`.
- [ ] **Hardware Compile Gate** *(Windows with `HubThemeBuilder.exe`)*: Both `<slug>_480.theme` and `<slug>_540.theme` compile cleanly with dual CRC32 valid, Flash `<= 2.25 MiB`, and SDRAM Arena `<= 1,408 KiB`.

### Visual Quality Rubric (0–4 Points Each, Max 20)
1. **Aesthetic Cohesion & Anti-Slop Originality (0–4)**: Commits to a distinct tactile material metaphor; zero generic purple-blue AI slop or contradictory surfaces.
2. **58.3mm LCD Contrast & Hierarchy (0–4)**: Crisp readability on every label, stat numeral, active tab, CTA, and muted caption; zero light-on-pastel failures.
3. **6-Page Spatial Hygiene (0–4)**: Zero clipping, overflow, or collision between hero art and `.profile-name`, sliders and `.travel .ruler`, or settings rows and triggers across all 6 screens.
4. **Iconography & Artwork Craft (0–4)**: Cohesive custom `window.BEAST_SKIN` SVG icons and album/hero art sized cleanly for `24–44 px` LCD slicing with legible strokes.
5. **Hardware & Firmware Fidelity (0–4)**: `theme.json` `hints` match visual CSS (light/dark, float/docked nav, pill/square switches, tile pattern, settings cards) and avoid noisy textures that bloat LZ4/Arena.
