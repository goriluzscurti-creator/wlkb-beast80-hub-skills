# WLKB BEAST 80 HUB Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Standard-agentskills.io-2ea44f.svg)](https://agentskills.io)
[![Architecture](https://img.shields.io/badge/Architecture-BEAST--HUB--V6.2-orange.svg)](skills/beast80-hub-theme/SKILL.md)
[![Display](https://img.shields.io/badge/LCD-480x480%20%7C%20540x540-purple.svg)](skills/beast80-hub-theme/references/firmware-limits.md)

Official open-source **Agent Skill** repository for designing, previewing, visually critiquing, and validating custom LCD screen themes and **4-slot freeform watchfaces (`WFCE v1`)** for the **WLKB BEAST 80 HUB** detachable square display (`BEAST-HUB-V6.2`, `480x480` & `540x540`).

Turn a natural-language aesthetic prompt into a complete, 100% offline **Format-A** theme package — including all UI screens (plus Custom Keys 3x3, Volume Knob, and Wooden Fish) and 4 custom watchfaces (`clock_faces.json`) — ready for one-click compilation, 19-page + 4-clock interactive simulation, and USB flashing via **`HubThemeStudio.exe`**.

---

## How It Works

```text
  User Prompt ("Bauhaus grid" / "Dieter Rams" / "Matcha Hinoki" / "Pixel CRT")
       │
       ▼
  1. Design Concept Card (Anti-AI-Slop Gate: material metaphor + 5-color palette)
       │
       ▼
  2. scripts/init_theme.py ──► Format-A Folder (theme.json + clock_faces.json + frozen V6.2 + skin/)
       │
       ▼
  3. Author skin/tokens.css + skin/overrides.css + skin/icons.js + clock_faces.json + assets/
       │
       ▼
  4. scripts/lint_and_preview.py ──► Static Audit + Triple Contact Sheets:
       │                              • preview/preview_6pages.png    (6 core UI screens)
       │                              • preview/preview_knob_muyu.png (2x2 Knob + Custom Keys + Muyu)
       │                              • preview/preview_4clocks.png   (4 custom watchfaces @ 10:10:36)
       ▼
  5. Multimodal Visual Self-Critique Loop (inspect all 3 contact sheets -> fix -> re-lint)
       │
       ▼
  6. HubThemeStudio.exe ──► <slug>_480.theme + <slug>_540.theme ──► 19-Page/4-Clock Sim & USB Flash
```

### Key Features

- **Cross-Agent Compatible**: Follows the open [agentskills.io](https://agentskills.io) specification and works seamlessly in **Claude Code**, **Cursor**, **OpenAI Codex**, **Antigravity**, **Gemini CLI**, and **OpenCode**.
- **Full 4-Slot Freeform Watchfaces (`WFCE v1` + `CLPK`)**: Configure up to 4 independent watchface slots (`0x6C..0x6F`) in `clock_faces.json` with 7 declarative widgets, 15 live data sources, vector analog hands, auto-baked bitmap digits, gradients, and custom picker titles (`0x70 THUMBS`) — or mix in factory interactive Cat / 3D Flip faces.
- **Self-Contained Starter & Zero-Dependency Tooling**: Includes the decoupled `v62-starter` runtime (`window.BEAST_SKIN` including `clockRoundMarkup`, `knobCapMarkup`, `knobIndicatorMarkup`, and 3-frame `muyuFrame`) plus Python 3.9+ stdlib-only scaffolding (`init_theme.py`) and browser-backed triple contact-sheet preview/linter (`lint_and_preview.py`).
- **Anti-AI-Slop Quality Gate**: Requires an explicit Design Concept Card before writing CSS and mandates visual self-critique passes on `preview/preview_6pages.png`, `preview/preview_knob_muyu.png`, and `preview/preview_4clocks.png`.
- **Hardware-Grounded Reference Docs**: Progressive-disclosure guides capture the exact `HubThemeStudio.exe` DOM selectors, **`3.375 MiB`** Flash slot limit, `1,408 KiB` SDRAM Arena math, **`116`** logical asset slots (`0x00..0x73`, including Custom Keys 1:1 `0x4B/0x71..0x73`), 12 XIP `lv_binfont` font slots, full `WFCE v1` watchface reference, and palettes distilled from all 10 official WLKB themes.

---

## Installation

### Option 1 — Universal CLI (`npx skills add`)

Works with Claude Code, Cursor, Codex, Antigravity, Gemini CLI, OpenCode, and other Agent Skills hosts:

```bash
npx skills add goriluzscurti-creator/wlkb-beast80-hub-skills
```

### Option 2 — Claude Code Plugin Marketplace

Inside Claude Code, add this repository as a marketplace and install the skill plugin:

```text
/plugin marketplace add goriluzscurti-creator/wlkb-beast80-hub-skills
/plugin install beast80-hub-theme@wlkb-beast80-hub-skills
```

### Option 3 — Manual Copy / Local Clone (Including Google Antigravity `/` Slash Command)

Clone this repository and copy `skills/beast80-hub-theme/` into your agent's skills directory (for example `.claude/skills/`, `.cursor/skills/`, `.agents/skills/`, or `.codex/skills/`):

```bash
git clone https://github.com/goriluzscurti-creator/wlkb-beast80-hub-skills.git
```

For **Google Antigravity** (enables direct `/beast80-hub-theme` slash command globally across all workspaces), copy this repository (or `plugin.json` + `skills/beast80-hub-theme/`) to `~/.gemini/config/plugins/beast80-hub-theme/` (`%USERPROFILE%\.gemini\config\plugins\beast80-hub-theme\` on Windows).

### Prerequisites

- **Python 3.9+** (100% standard library — zero pip packages required for scaffolding, static linting, or CDP contact-sheet stitching).
- **Local Chromium Browser** (Microsoft Edge pre-installed on Windows, or Google Chrome) for rendering `preview_6pages.png`, `preview_knob_muyu.png`, and `preview_4clocks.png`.
- **`HubThemeStudio.exe`** (all-in-one WLKB desktop workbench: theme compiler + 19-page & 4-clock interactive simulator + one-click USB flasher).

---

## Quick Start

1. **Ask your AI coding agent** after installing the skill:
   > *"Design a Dieter Rams industrial matte-putty theme (`braun-putty`) for my WLKB BEAST 80 HUB with signal orange accents, crisp 1px dividers, minimalist geometric icons, and 4 matching custom watchfaces. Validate it and show me both the 6-page and 4-clock previews."*

2. **The agent executes the bundled scripts automatically** (or you can run them manually from `skills/beast80-hub-theme/`):
   ```bash
   # Scaffold a new Format-A theme (includes starter 4-slot clock_faces.json)
   python scripts/init_theme.py --slug braun-putty --name "Braun Putty" --out ./my-themes --mode light

   # Run offline static lint + headless Chromium 6-page, knob/muyu & 4-clock previews
   python scripts/lint_and_preview.py ./my-themes/BEAST-HUB-V6.2-braun-putty
   ```

3. **Compile, simulate & flash in `HubThemeStudio.exe`**:
   - Open **`HubThemeStudio.exe`**.
   - Select `./my-themes/BEAST-HUB-V6.2-braun-putty` (or its `theme.json`).
   - Pick `480x480` and/or `540x540`, click **Pack**, test all 19 UI pages (including Custom Keys 3x3) + 4 watchfaces & picker inside the live simulator, verify Flash (`<= 3.375 MiB`) and SDRAM Arena (`<= 1,408 KiB`), and flash to External Slot A or Slot B over USB.

---

## Format-A Theme Contract

Every generated theme uses a strict separation between the **frozen V6.2 runtime**, your **editable skin layer**, and your **4-slot watchface manifest**:

```text
BEAST-HUB-V6.2-<slug>/
├── theme.json                    # Metadata, optional font bindings, clock_faces link & packer hints
├── clock_faces.json              # Optional 4-slot freeform watchface spec (beast-hub-clock-faces/v1)
├── preview/
│   ├── preview_6pages.png        # 6-page UI contact sheet for visual QA
│   ├── preview_knob_muyu.png     # 2x2 Volume Knob + Custom Keys (3x3) + Muyu (Rest / Hit) sheet
│   └── preview_4clocks.png       # 2x2 4-watchface contact sheet (@ 10:10:36) when clock_faces.json exists
└── BEAST-HUB-V6.2/
    ├── index.html                # <html data-look="<slug>">
    ├── app.js / styles.css / i18n.js / ...   (FROZEN core runtime — do not edit)
    ├── skin/
    │   ├── tokens.css            # Semantic CSS variables (colors, radii, borders, fonts)
    │   ├── overrides.css         # Page-scoped textures, bevels, shadows, float nav, hero, knob/muyu
    │   └── icons.js              # window.BEAST_SKIN hooks (icons, hero, album, clock, knob, muyu)
    └── assets/                   # Local .svg/.png artwork & optional .ttf/.otf fonts (100% offline)
```

### `theme.json` Schema

```json
{
  "schema": "beast-hub-theme/v6.2",
  "slug": "braun-putty",
  "name": "Braun Putty",
  "author": "community",
  "version": "1.0.0",
  "description": "Industrial matte-putty hardware aesthetic with signal orange accents.",
  "entry": "BEAST-HUB-V6.2/index.html",
  "clock_faces": "clock_faces.json",
  "muyu": {
    "rest": "",
    "swing": "",
    "hit": "",
    "bg": ""
  },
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

> **Note**: The `"muyu"` object in `theme.json` is optional. Omit it (or leave entries empty) to use inline 3-frame SVGs via `window.BEAST_SKIN.muyuFrame()`, convention files in `assets/muyu/{rest,swing,hit}.{png,svg}`, or the factory 6-stage wooden fish.

---

## Hardware Target & Budgets

| Specification | Value |
| :--- | :--- |
| Display Canvas | `480 x 480 px` design space (`58.3 x 58.3 mm` IPS LCD), auto-scaled to `540 x 540 px` |
| Binary Format | `THPK` v1 (`HubThemeHeader 96 B`, `HubThemeTokens 160 B`, `HubThemeLayout 200 B`, `HubThemeLayoutExt 396 B`) |
| Flash Slot Limit | **`3.375 MiB`** (`3,538,944 B` / `0x00360000`) per external slot (Slot A / Slot B), dual IEEE 802.3 CRC32 |
| SDRAM Arena Limit | `1,408 KiB` (`1,441,792 B`) two-segment static linear arena (`shell_resident + max(page_transient)`) |
| Logical Assets & Fonts | Up to **`116`** logical asset slots (`0x00..0x73`, including `0x6C..0x70` Clock4 `WFCE v1`/`CLPK` + `THUMBS` and `0x71..0x73` Custom Keys 1:1) & `12` XIP `lv_binfont` slots |
| Network Policy | **100% offline** — external `http://` and `https://` URLs are forbidden |

---

## Repository Structure

```text
wlkb-beast80-hub-skills/
├── .claude-plugin/
│   └── marketplace.json                # Claude Code plugin marketplace manifest
├── .github/
│   └── workflows/
│       └── validate-skill.yml          # CI: frontmatter, line caps, self-containment & CLI smoke tests
├── evals/
│   ├── trigger_cases.json              # Positive & negative skill trigger evaluation suite
│   └── generation_prompts.md           # End-to-end theme & watchface generation benchmark prompts & rubric
├── skills/
│   └── beast80-hub-theme/              # Self-contained installable Agent Skill
│       ├── SKILL.md                    # Core workflow, Design Concept Card, Watchfaces & Visual QA Loop
│       ├── references/
│       │   ├── dom-contract.md         # Probed selectors, slicing rules & structural heuristics
│       │   ├── firmware-limits.md      # Flash/SDRAM dual gates, 116 slots & RGB565/LZ4 math
│       │   ├── style-archetypes.md     # Verified palettes & geometry from all 10 official WLKB themes
│       │   ├── art-and-fonts.md        # window.BEAST_SKIN API, SVG sizing & 12-slot offline fonts
│       │   └── watchfaces.md           # 4-slot freeform WFCE v1 watchface guide, schema & 4 JSON templates
│       ├── assets/
│       │   └── v62-starter/            # Clean, decoupled BEAST-HUB-V6.2 Format-A starter template
│       └── scripts/
│           ├── init_theme.py           # Zero-dependency Format-A theme & clock_faces.json scaffolder
│           └── lint_and_preview.py     # Offline linter + headless Chromium 6-page, knob/keys/muyu & 4-clock preview generator
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Contributing & License

Contributions—including skill improvements, new watchface archetypes, evaluation prompts, starter fixes, and documentation refinements—are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

Released under the [MIT License](LICENSE) — Copyright (c) 2026 WLKB.
