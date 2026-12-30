# Contributing to WLKB BEAST 80 HUB Skills

Thank you for helping make the **WLKB BEAST 80 HUB** Agent Skill ecosystem sharper, cleaner, and more reliable across every AI coding host.

---

## What You Can Contribute

- **Skill & Reference Improvements**: Clarify DOM selectors, expand anti-slop visual checks, or tighten hardware budget guidance inside `skills/beast80-hub-theme/`.
- **Starter & Tooling Enhancements**: Improve `skills/beast80-hub-theme/assets/v62-starter/` or the zero-dependency Python CLI tools in `skills/beast80-hub-theme/scripts/`.
- **Evaluation Coverage**: Add realistic positive/negative trigger cases to `evals/trigger_cases.json` or new end-to-end theme benchmark prompts to `evals/generation_prompts.md`.
- **Bug Reports**: Report mismatches between `lint_and_preview.py` checks and `HubThemeStudio.exe` firmware compilation.

---

## Strict Skill & Repository Standards

All pull requests are automatically validated by `.github/workflows/validate-skill.yml`. Before submitting, verify that your changes respect these rules:

1. **100% English Documentation & Tooling**: Keep `SKILL.md`, `references/*.md`, root docs, CLI output, and comments in clear, idiomatic technical English. (The frozen V6.2 `i18n.js` runtime preserves multi-language UI strings for end users on hardware.)
2. **Strict `agentskills.io` Self-Containment**:
   - `skills/beast80-hub-theme/` must remain completely standalone when installed via `npx skills add` or Claude Code marketplace.
   - Never add a `README.md` inside `skills/beast80-hub-theme/` (keep `README.md` at repository root only).
   - Never reference files outside `skills/beast80-hub-theme/` using `../../` or escaping markdown links.
3. **Progressive-Disclosure Size Caps**:
   - `skills/beast80-hub-theme/SKILL.md`: strictly **< 500 lines** (target **240–380 lines**); frontmatter `description` **<= 1024 chars**; `compatibility` **<= 500 chars**; `name` must match folder name `beast80-hub-theme`.
   - Every file in `skills/beast80-hub-theme/references/*.md`: strictly **<= 200 lines**, dense with verified engineering facts.
4. **Zero External Dependencies for CI Scripts**:
   - `scripts/init_theme.py` and `scripts/lint_and_preview.py --no-browser` must run on stock **Python 3.9+** with zero third-party packages.
   - Never commit `__pycache__/`, `*.pyc`, or temporary preview artifacts.
5. **100% Offline & Clean Licensing**:
   - Never introduce `http://` or `https://` font, image, or CDN links inside `v62-starter/` or example themes.
   - Only contribute artwork and fonts that are original or permissively licensed (`MIT`, `Apache-2.0`, `CC0`, `SIL OFL 1.1`). Never commit proprietary system fonts or trademarked characters.

---

## Local Verification Checklist

Run these commands from the repository root before opening a pull request:

```bash
# 1. Scaffold a temporary Format-A theme
python skills/beast80-hub-theme/scripts/init_theme.py \
  --slug pr-smoke \
  --name "PR Smoke Test" \
  --out /tmp/beast80-pr-check \
  --mode light \
  --force

# 2. Validate static rules (CI mode)
python skills/beast80-hub-theme/scripts/lint_and_preview.py \
  /tmp/beast80-pr-check/BEAST-HUB-V6.2-pr-smoke \
  --no-browser

# 3. Validate full 6-page Chromium preview (when Edge or Chrome is installed locally)
python skills/beast80-hub-theme/scripts/lint_and_preview.py \
  /tmp/beast80-pr-check/BEAST-HUB-V6.2-pr-smoke

# 4. Validate JSON manifests
python -m json.tool .claude-plugin/marketplace.json > /dev/null
python -m json.tool evals/trigger_cases.json > /dev/null
```

If your change affects `v62-starter/`, `theme.json`, or `clock_faces.json` schemas, also test compiling the scaffolded folder with **`HubThemeStudio.exe`** on Windows (both `480x480` and `540x540`) and confirm `0` errors and both Flash (`<= 3.375 MiB`) and SDRAM Arena (`<= 1,408 KiB`) gates pass.

---

## Pull Request Process

1. Fork the repository and create a focused feature branch (`git checkout -b feat/short-description`).
2. Keep commits atomic and descriptive.
3. In your PR description, summarize the motivation, list the checks you ran, and attach screenshots of `preview/preview_6pages.png` (and `preview/preview_4clocks.png` when watchfaces change) if your change alters starter styling or preview rendering.
