# Style Archetypes & Palette Reference (10 Official WLKB Benchmarks)

Use this reference before drafting your Design Concept Card to anchor contrast, structural geometry, border weights, and material coherence in proven hardware-validated patterns from the 10 official WLKB BEAST 80 HUB themes (Schemes C through L).

Do not clone an official theme verbatim unless the user explicitly asks for a variant—use these as structural benchmarks to invent fresh, cohesive aesthetics.

---

## 1. Benchmark Matrix of All 10 Official V6.2 Themes

All hex values, border widths, corner radii (`rCard / rBtn / rTile` in 480-space px), and control shapes below come directly from verified production `.theme` packages:

| Archetype (Official Scheme) | Mode / Nav | Controls (`sw/sl`) | Border & Radii (`C/B/T`) | Verified Core Palette (`bg` / `card` / `fg` / `accent` / `cta`) | Dim / Border / Accent-2 & Signature |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Clay Pillow Pastel** (C · `cream`) | Light / Docked | Pill / Pill | `0px` · `25/22/23` | `#EFE3DE` / `#FFFAF7` / `#534954` / `#766FA7` / `#E3DFF9` | Dim `#746472`, bdr `#DCCED4`, acc2 `#F3B5C5`; 3D inset pillows, 0 KiB resident Arena |
| **Retro Pixel Cartridge** (D · `arcade`) | Light / Docked | **Square / Square** | `2px` · `8/7/9` | `#FFF5D9` / `#FFFDF3` / `#361B34` / `#12765E` / `#FFCA48` | Dim `#63405A`, bdr `#361B34`, acc2 `#AC3D36`; hard 2px ink outline + 2–3px drop shadow, pixel digits |
| **Stitched Wool Craft** (E · `wool`) | Light / Docked | Pill / Pill | `0px` · `23/21/21` | `#F4E9D7` / `#FBF4E7` / `#4B2D1D` / `#58712B` / `#BACB82` | Dim `#72503B`, bdr `#D6C4AC`, acc2 `#C33321`; warm parchment, olive & berry craft accents |
| **Editorial Ink Minimal** (F · `ink`) | Light / Docked | Pill / Pill | `0px` · `27/24/21` | `#EDE9E7` / `#FFFDFC` / `#292729` / `#302E30` / `#302E30` | Dim `#666263`, bdr `#D8D3D0`, acc2 `#F5A09F`; stone monochrome + blush pop, ultra-lean `354 KiB` Arena |
| **Alpine Frosted Glass** (G · `frost`) | Light / **Float** | Pill / Pill | `1px` · `25/23/21` | `#E4EDF8` / `#F7FBFF` / `#283950` / `#354E6C` / `#203753` | Dim `#4C6078`, bdr `#B2C3D9`, acc2 `#AEDFFF`; floating nav, inverted dark keyboard panel |
| **Cybernetic HUD** (H · `neon`) | Dark / Docked | Pill / Pill | `1px` · `2/2/2` | `#141021` / `#281326` / `#FF9EB9` / `#60F5F2` / `#FF467F` | Dim `#DB7B9A`, bdr `#923352`, acc2 `#FF467F`; 8px chamfered `clip-path`, Bahnschrift + Consolas |
| **Risograph Street Zine** (I-3 · `press`) | Dark / Docked | Pill / Pill | `2px` · `5/3/4` | `#050504` / `#111110` / `#FFF9E9` / `#FFD000` / `#FFD000` | Dim `#C2BCB0`, bdr `#E8E1CF`, acc2 `#FFF9E9`; stark black + signal yellow, 10-deg skewed headlines |
| **Storybook Night Indigo** (J · `starry`) | Dark / Docked | Pill / Pill | `1px` · `16/12/16` | `#1B1C30` / `#2D304B` / `#FFF5DC` / `#FFC464` / `#FFC37B` | Dim `#BFBEE6`, bdr `#505579`, acc2 `#BCBFFD`; twilight indigo + starlight gold, 0 KiB resident Arena |
| **Festive Paper Cream** (K-5 · `lucky`) | Light / Docked | Pill / Pill | `1px` · `16/17/16` | `#FFF9F3` / `#FFF8F2` / `#612E26` / `#E52B36` / `#F44550` | Dim `#87594B`, bdr `#F4B6A7`, acc2 `#F37D76`; warm espresso ink + vermilion CTA |
| **Pastoral Pixel Wood** (L · `farm`) | Light / Docked | **Square / Square** | `2px` · `5/5/4` | `#FFECBD` / `#FFE5A8` / `#50250F` / `#4E9614` / `#6BAE22` | Dim `#855225`, bdr `#984D15`, acc2 `#FFCB23`; wood-frame borders, leaf CTA, bundled pixel `.ttf` |

---

## 2. Structural Design Levers (`theme.json` `hints` + CSS)

Combine these orthogonal architectural choices intentionally rather than leaving starter defaults untouched:

1. **Navigation Chrome (`nav_style`)**:
   - `docked`: Full-width `480 x 62 px` bottom bar with top `1–2 px` border (best for pixel, industrial, HUD, editorial, and print themes).
   - `float`: Inset pill bar (`margin: 0 12px 8px`, rounded top & bottom `22–30 px`, crisp border or soft shadow) over a continuous canvas (best for frosted glass, ceramic, botanical, and airy minimal themes).
2. **Control Silhouette (`switch_shape` & `slider_shape`)**:
   - `pill`: Circular thumb + full-radius toggle track (organic, soft, glass, modern instrument).
   - `square`: `2–6 px` corner radius + `2 px` dark outline + block thumb (retro pixel, Bauhaus, brutalist, mechanical synth, hardware console).
3. **Edge & Elevation Grammar (`border_width` + shadows)**:
   - **Soft Depth (`0 px` border, `22–28 px` radius)**: Rely on luminance separation (`bg_screen` vs `bg_card`) plus soft inset/drop shadows (`cream`, `ink`, `wool`).
   - **Precision Instrument (`1 px` border, `4–16 px` radius)**: Clean hairline rules and crisp separation (`frost`, `neon`, `starry`, `lucky`).
   - **Neo-Brutalist / Pixel Print (`2 px` border, `2–9 px` radius)**: High-contrast ink stroke + unblurred `0 2px` or `2px 3px` solid offset shadow (`arcade`, `press`, `farm`).
4. **App Grid Rhythm (`tile_pattern`)**:
   - `uniform`: All 9 tiles share one card surface (calm, lets iconography carry color).
   - `checker`: Alternating 2-tone card surfaces (playful retro / woven rhythm).
   - `palette`: 4 coordinated surface tints cycling across tiles (Bauhaus, candy pop, color-coded workbench).
   - *Borderless Illustrated*: Transparent `.app-tile` with bold standalone `60–68 px` artwork badges and crisp label underneath.
5. **Settings Density (`settings_cards`)**:
   - `true`: Each `.setting-row` is an elevated rounded card (`54–58 px` tall, `8–12 px` gap) — clearest touch-target hierarchy.
   - `false`: Flat list rows separated by `1 px` hairlines — sleeker for ultra-minimal or terminal aesthetics.

---

## 3. Fresh Original Direction Seeds (Beyond the 10 Official Themes)

When a user asks for a brand-new original aesthetic without naming a specific look, explore distinct territories such as:

- **Dieter Rams / Braun Hardware**: Warm matte putty `#EAE7DF`, anodized aluminum `#F7F5F0`, graphite ink `#222426`, signal orange `#E85D24` accent, `1px` crisp dividers, tabular monospace numerals, tactile recessed dots.
- **Swiss Bauhaus Grid**: Archival cream `#F4EFE4`, primary red `#D93829`, cobalt `#1E4D92`, ochre `#EAB308`, `2px` black rules `#141413`, square switches, 4-color `palette` app tiles.
- **Matcha & Hinoki Teahouse**: Soft washi `#F2EFE6`, cedar card `#FBF9F2`, sumi ink `#2B2E28`, ceremonial matcha `#4B7344`, vermilion seal stamp `#C84B31`, floating pill nav.
- **Amber Phosphor CRT / Oscilloscope**: Deep phosphor charcoal `#0D100C`, instrument bezel `#161B14`, warm amber `#FFB000`, dim olive `#7D6A2E`, `1px` grid borders, square `2px` corners, monospace digits.
- **Deep Sea Sonar / Aviation Avionics**: Slate cockpit `#0E161E`, instrument panel `#16222D`, crisp ice-white `#E8F1F8`, radar emerald `#2CE59B`, warning amber `#F6A623`.

---

## 4. Anti-Slop Palette & Contrast Rules

- **Verify contrast on a `58.3 mm` display**: Keep `fg_primary` vs `bg_card` at `>= 7:1` where possible (`>= 4.5:1` hard minimum); keep `fg_dim` vs `bg_card` at `>= 3.5:1` so `10–12 px` captions remain legible.
- **Never put light text on bright or pastel CTAs**: If `--accent` / CTA is bright yellow (`#FFD000`, `#FFCA48`, `#FFB000`) or pastel lavender (`#E3DFF9`), `--fg-on-accent` MUST be dark ink (`#141413` / `#361B34` / `#534954`), never `#FFFFFF`.
- **Discipline the palette to 5 core roles**: One screen base, one elevated card surface, one ink family (`fg_primary` + `fg_dim`), one primary accent, and at most one secondary accent. Let iconography, border rhythm, and typography deliver personality instead of clashing multi-stop gradients.
