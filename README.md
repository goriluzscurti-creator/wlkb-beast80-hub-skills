# WLKB BEAST 80 HUB Skills

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Standard-agentskills.io-2ea44f.svg)](https://agentskills.io)
[![Architecture](https://img.shields.io/badge/Architecture-BEAST--HUB--V6.2-orange.svg)](skills/beast80-hub-theme/SKILL.md)
[![Display](https://img.shields.io/badge/LCD-480x480%20%7C%20540x540-purple.svg)](skills/beast80-hub-theme/references/firmware-limits.md)

Official open-source **Agent Skill** repository for designing, previewing, visually critiquing, and validating custom LCD screen themes for the **WLKB BEAST 80 HUB** detachable square display (`BEAST-HUB-V6.2`, `480x480` & `540x540`).

Turn a natural-language aesthetic prompt into a complete, 100% offline **Format-A** theme package ready for one-click compilation into hardware `.theme` firmware binaries via **`HubThemeBuilder.exe`**.

---

## How It Works

```text
  User Prompt ("Bauhaus grid" / "Dieter Rams" / "Matcha Hinoki" / "Pixel CRT")
       │
       ▼
  1. Design Concept Card (Anti-AI-Slop Gate: material metaphor + 5-color palette)
       │
       ▼
  2. scripts/init_theme.py ──► Format-A Folder (theme.json + frozen V6.2 + skin/)
       │
       ▼
  3. Author skin/tokens.css + skin/overrides.css + skin/icons.js + assets/
       │
       ▼
  4. scripts/lint_and_preview.py ──► Static Audit + 6-Page Contact Sheet PNG
       │                                (home, keyboard, media, apps, lighting, settings)
       ▼
  5. Multimodal Visual Self-Critique Loop (inspect preview_6pages.png -> fix -> re-lint)
       │
       ▼
  6. HubThemeBuilder.exe ──► <slug>_480.theme + <slug>_540.theme ──► BEAST 80 HUB LCD
```

### Key Features

- **Cross-Agent Compatible**: Follows the open [agentskills.io](https://agentskills.io) specification and works seamlessly in **Claude Code**, **Cursor**, **OpenAI Codex**, **Antigravity**, **Gemini CLI**, and **OpenCode**.
- **Self-Contained Starter & Zero-Dependency Tooling**: Includes the decoupled `v62-starter` runtime (`window.BEAST_SKIN` hook) plus Python 3.9+ stdlib scaffolding (`init_theme.py`) and browser-backed 6-page preview/linter (`lint_and_preview.py`).
- **Anti-AI-Slop Quality Gate**: Requires an explicit Design Concept Card before writing CSS and mandates a 6-page visual self-critique pass on `preview/preview_6pages.png`.
- **Hardware-Grounded Reference Docs**: Progressive-disclosure guides capture the exact `HubThemeBuilder.exe` DOM selectors, `2.25 MiB` Flash slot limit, `1,408 KiB` SDRAM Arena math, 108 logical asset slots, 12 XIP `lv_binfont` font slots, and palettes distilled from all 10 official WLKB themes.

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

- **Python 3.9+** (standard library only for `--no-browser` validation and CDP capture; optional `Pillow` for labeled PNG contact-sheet stitching).
- **Local Chromium Browser** (Microsoft Edge pre-installed on Windows, or Google Chrome) for rendering the 6-page preview contact sheet.
- **`HubThemeBuilder.exe`** (WLKB desktop compiler) to pack your finished Format-A folder into `<slug>_480.theme` and `<slug>_540.theme` hardware binaries.

---

## Quick Start

1. **Ask your AI coding agent** after installing the skill:
   > *"Design a Dieter Rams industrial matte-putty theme (`braun-putty`) for my WLKB BEAST 80 HUB with signal orange accents, crisp 1px dividers, and minimalist geometric icons. Validate it and show me the 6-page preview."*

2. **The agent executes the bundled scripts automatically** (or you can run them manually from `skills/beast80-hub-theme/`):
   ```bash
   # Scaffold a new Format-A theme
   python scripts/init_theme.py --slug braun-putty --name "Braun Putty" --out ./my-themes --mode light

   # Run offline static lint + 6-page headless Chromium preview
   python scripts/lint_and_preview.py ./my-themes/BEAST-HUB-V6.2-braun-putty
   ```

3. **Compile to `.theme` hardware packages**:
   - Open **`HubThemeBuilder.exe`**.
   - Select `./my-themes/BEAST-HUB-V6.2-braun-putty` (or its `theme.json`).
   - Pick `480x480` and/or `540x540`, click **Pack**, inspect the live firmware-decoded preview + MAD score, and flash to External Slot A or Slot B.

---

## Format-A Theme Contract

Every generated theme uses a strict separation between the **frozen V6.2 runtime** and your **editable skin layer**:

```text
BEAST-HUB-V6.2-<slug>/
├── theme.json                    # Metadata, optional font bindings, and packer hints
├── preview/
│   └── preview_6pages.png        # 6-page contact sheet for visual QA
└── BEAST-HUB-V6.2/
    ├── index.html                # <html data-look="<slug>">
    ├── app.js / styles.css / i18n.js / ...   (FROZEN core runtime — do not edit)
    ├── skin/
    │   ├── tokens.css            # Semantic CSS variables (colors, radii, borders, fonts)
    │   ├── overrides.css         # Page-scoped textures, bevels, shadows, float nav, hero
    │   └── icons.js              # window.BEAST_SKIN hook (SVG icons, heroMarkup, albumArt, profile)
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

---

## Hardware Target & Budgets

| Specification | Value |
| :--- | :--- |
| Display Canvas | `480 x 480 px` design space (`58.3 x 58.3 mm` IPS LCD), auto-scaled to `540 x 540 px` |
| Binary Format | `THPK` v1 (`HubThemeHeader 96 B`, `HubThemeTokens 160 B`, `HubThemeLayout 200 B`, `HubThemeLayoutExt 384 B`) |
| Flash Slot Limit | `2.25 MiB` (`2,359,296 B`) per external slot (Slot A / Slot B), dual IEEE 802.3 CRC32 |
| SDRAM Arena Limit | `1,408 KiB` (`1,441,792 B`) two-segment static linear arena (`shell_resident + max(page_transient)`) |
| Logical Assets & Fonts | Up to `108` logical asset slots (`RGB565` / `RGB565A8` / `A8` / `A4` + raw LZ4) & `12` XIP `lv_binfont` slots |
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
│   └── generation_prompts.md           # End-to-end theme generation benchmark prompts & rubric
├── skills/
│   └── beast80-hub-theme/              # Self-contained installable Agent Skill
│       ├── SKILL.md                    # Core workflow, Design Concept Card & Visual Self-Critique Loop
│       ├── references/
│       │   ├── dom-contract.md         # Probed selectors, slicing rules & structural heuristics
│       │   ├── firmware-limits.md      # Flash/SDRAM dual gates, binary structs & RGB565/LZ4 math
│       │   ├── style-archetypes.md     # Verified palettes & geometry from all 10 official WLKB themes
│       │   └── art-and-fonts.md        # window.BEAST_SKIN API, SVG sizing & 12-slot offline fonts
│       ├── assets/
│       │   └── v62-starter/            # Clean, decoupled BEAST-HUB-V6.2 Format-A starter template
│       └── scripts/
│           ├── init_theme.py           # Zero-dependency Format-A theme scaffolder
│           └── lint_and_preview.py     # Offline linter + headless Chromium 6-page contact-sheet generator
├── CONTRIBUTING.md
├── LICENSE
└── README.md
```

---

## Contributing & License

Contributions—including skill improvements, new evaluation prompts, starter fixes, and documentation refinements—are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a pull request.

Released under the [MIT License](LICENSE) — Copyright (c) 2026 WLKB.
