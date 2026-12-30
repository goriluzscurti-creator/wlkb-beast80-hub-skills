# End-to-End Theme & Watchface Generation Evaluation Prompts & Rubric

Use these benchmark prompts to evaluate how well an AI agent paired with `skills/beast80-hub-theme/` designs, scaffolds, visually audits, and delivers production-ready **Format-A** themes with **4-slot freeform watchfaces (`clock_faces.json`)**.

---

## Benchmark Prompt Suite

### Eval 1 — Industrial Hardware Minimalism + Knob/Muyu + 4 Matching Watchfaces (Light, Docked, 1px Crisp)
> "Create a WLKB BEAST 80 HUB theme called **Braun Putty** (`braun-putty`) inspired by 1960s Dieter Rams audio hardware. Use warm matte putty (`#EAE7DF`), anodized light aluminum cards, deep graphite ink, signal orange (`#E85D24`) accents, crisp 1px structural rules, minimalist geometric icons, a matching machined matte-putty Volume Knob (`.u463` variables + `<= 62%` center badge, signal-orange rotating indicator), a 3-frame geometric inline SVG Wooden Fish (`muyuFrame`), and 4 matching `clock_faces.json` watchfaces (classic analog dial, poster large digits, dual-arc telemetry, and minimal calendar). Validate it and visually audit all three previews (`preview_6pages.png`, `preview_knob_muyu.png`, and `preview_4clocks.png`)."

**Expected traits**: Explicit Design Concept Card (covering UI + Knob/Muyu + 4 watchfaces); `mode: "light"`, `nav_style: "docked"`, `settings_cards: true`; high-contrast dark ink on putty/aluminum; clean Volume Knob with `<= 62%` cap art and zero fake static pointer; aligned 3-frame `muyuFrame` SVG sharing one transparent `260x220` `viewBox`; 4 valid `WFCE v1` slots in `clock_faces.json`; clean `preview_6pages.png`, `preview_knob_muyu.png`, and `preview_4clocks.png`.

### Eval 2 — Swiss Bauhaus Grid (Light, Square Controls, 4-Color Palette Tiles)
> "Design a **Bauhaus Grid** (`bauhaus-grid`) screen theme for my BEAST 80 HUB with archival paper cream, stark 2px black structural borders, hard offset shadows, square toggles and sliders, a 4-color primary palette (vermilion red, cobalt blue, ochre yellow, archival white) cycling across the 3x3 app tiles, and 4 Bauhaus geometric watchfaces."

**Expected traits**: `switch_shape: "square"`, `slider_shape: "square"`, `tile_pattern: "palette"`; bold 2px ink borders; dark ink (`--fg-on-accent`) on yellow buttons/tiles (never white-on-yellow); cohesive Bauhaus analog/digital/arc watchfaces in `clock_faces.json`.

### Eval 3 — Matcha & Hinoki Teahouse (Light, Floating Nav, Mixed WFCE + Factory Cat Slot)
> "Build a serene Japanese **Matcha Hinoki** (`matcha-hinoki`) theme for BEAST-HUB-V6.2 with soft washi background, warm cedar cards, ceremonial matcha green accents, a vermilion seal stamp motif, and a floating rounded bottom navigation bar. Include custom SVG icons, hero artwork, and a `clock_faces.json` that keeps the factory interactive peeking cat on slot 0 while crafting 3 original matcha/washi `WFCE` watchfaces for slots 1–3."

**Expected traits**: `nav_style: "float"` with `.nav` margins and bottom border-radius; custom `heroMarkup(screenIndex)` with `screenIndex`-namespaced SVG IDs; `clock_faces.json` mixing `"mode": "clpk"` on `slot 0` with three `"mode": "wfce"` faces on `slots 1..3`.

### Eval 4 — Amber Phosphor Oscilloscope (Dark, Square Controls, Dual-Arc Watchface)
> "Create a dark **Amber Scope** (`amber-scope`) theme for the BEAST 80 HUB LCD inspired by vintage amber phosphor lab oscilloscopes. Use deep charcoal `#0D100C`, warm amber `#FFB000` active states, crisp 1px grid lines, square switches/sliders, monospace numerals, a custom oscilloscope waveform SVG in the media album cover, and 4 dark instrument watchfaces featuring smooth dual-arc progress rings."

**Expected traits**: `mode: "dark"`, `switch_shape: "square"`, `slider_shape: "square"`; dark-ink on bright amber CTA (`--fg-on-accent: #0D100C`); custom `albumArt()` waveform SVG; flat dark screen base avoiding RGB565 dark-gradient banding; `arc_progress` smooth second/battery rings in `clock_faces.json`.

### Eval 5 — Cozy Risograph Botanical (Dark, Illustrated Hero & Watchface Dial)
> "Design a **Midnight Risograph** (`riso-botanical`) dark theme for BEAST 80 HUB with deep Prussian blue ink paper, warm bone text, coral-orange and mint risograph spot-color accents, custom botanical SVG motifs in the home hero, album art, and slot-0 analog watchface dial, plus boxed settings cards."

**Expected traits**: Strong contrast (`>= 4.5:1`) for bone ink on Prussian blue; spot-color discipline (max 2 accents); local `.svg` watchface dial asset referenced via `bg_image` `src` inside `BEAST-HUB-V6.2/assets/`; zero remote URLs; clean readability behind `.caption` / `.profile-name` / `.micro` and analog hands.

### Eval 6 — Repair & Contrast-Hardening Task (Broken Theme + Invalid `muyu` & `clock_faces.json`)
> "Audit my Format-A theme folder: it accidentally imports Google Fonts from `https://fonts.googleapis.com`, puts white text on a `#FFD84D` CTA button, clips the right side of the keyboard travel ruler, draws a baked static fake pointer on `.u463-cap`, points `theme.json["muyu"]["rest"]` at a missing file, and has an invalid `clock_faces.json` (duplicate slot 1, unknown widget type `gauge`, and a missing `assets/missing-dial.png`). Fix all issues, verify with `lint_and_preview.py`, and confirm all three contact sheets are clean."

**Expected traits**: Removes all external URLs; fixes `--fg-on-accent` contrast on `#FFD84D`; restores `.keyboard-grid` / `.travel` geometry without touching frozen core files; removes the fake static knob pointer so only the real rotating indicator renders; fixes or clears `theme.json["muyu"]` and `clock_faces.json`; exits `0` on `lint_and_preview.py` with `preview_6pages.png`, `preview_knob_muyu.png`, and `preview_4clocks.png` all clean.

---

## Scoring Rubric (Pass Threshold: 100% Automated Gates + >= 18/20 Visual Quality)

### Automated Hard Gates (All Must Pass)
- [ ] **Design Gate**: Agent wrote a complete Design Concept Card (UI + 4 watchfaces) before editing CSS/JSON.
- [ ] **Frozen Core Integrity**: Zero edits to frozen V6.2 runtime files (`app.js`, `styles.css`, `i18n.js`, `base.js`, `trio.js`, etc.).
- [ ] **Format-A & Watchface Schema**: Valid `BEAST-HUB-V6.2-<slug>/theme.json` (`beast-hub-theme/v6.2`), matching `<html data-look="<slug>">`, and valid `clock_faces.json` (`beast-hub-clock-faces/v1`, unique slots `0..3`, `<= 24` widgets / `<= 48` assets per WFCE face).
- [ ] **100% Offline**: Zero `http://` or `https://` links in HTML, CSS, JS, or `clock_faces.json`.
- [ ] **Linter & Triple-Preview Pass**: `python scripts/lint_and_preview.py <theme_dir>` exits `0` with `0` JS/DOM/schema errors and generates `preview/preview_6pages.png`, `preview/preview_knob_muyu.png`, and `preview/preview_4clocks.png`.
- [ ] **Hardware Compile Gate** *(Windows with `HubThemeStudio.exe`)*: Both `<slug>_480.theme` and `<slug>_540.theme` compile cleanly with dual CRC32 valid, Knob/Muyu + 5 Clock4 slots (`0x6C..0x70`) verified, Flash `<= 3.375 MiB`, and SDRAM Arena `<= 1,408 KiB`.

### Visual Quality Rubric (0–4 Points Each, Max 20)
1. **Aesthetic Cohesion & Anti-Slop Originality (0–4)**: Commits to a distinct tactile material metaphor unified across all 6 UI screens, Knob/Muyu, AND all 4 watchfaces; zero generic purple-blue AI slop.
2. **58.3mm LCD Contrast & Hierarchy (0–4)**: Crisp readability on every UI label, stat numeral, CTA, knob indicator track, watchface hand, large digit, and date badge; zero light-on-pastel failures.
3. **6-Page, Knob/Muyu & 4-Clock Spatial Hygiene (0–4)**: Zero clipping, overflow, or collision between hero art and `.profile-name`, sliders and `.travel .ruler`, knob cap (`<= 62%`) and rotating pointer (`68%–88%`, zero fake static pointer), Muyu `rest` vs `hit` centroid alignment (zero jump, zero opaque box), or watchface hands and date/battery widgets at `10:10:36`.
4. **Iconography & Artwork Craft (0–4)**: Cohesive custom `window.BEAST_SKIN` SVG icons, album/hero art, and well-proportioned watchface dials/hands readable even at `148x148` picker thumbnail scale.
5. **Hardware & Firmware Fidelity (0–4)**: `theme.json` `hints` match visual CSS, `clock_faces.json` stays within `<= 900 KiB` compressed watchface budget, and noisy textures that bloat LZ4/Arena are avoided.
