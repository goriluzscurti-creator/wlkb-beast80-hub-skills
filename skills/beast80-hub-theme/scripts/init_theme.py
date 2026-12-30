#!/usr/bin/env python3
"""Scaffold a self-contained Format-A theme project for WLKB BEAST 80 HUB (V6.2).

Creates:
  <out>/BEAST-HUB-V6.2-<slug>/
    ├── theme.json
    ├── preview/
    └── BEAST-HUB-V6.2/
        ├── index.html          (frozen V6.2 runtime + data-look="<slug>")
        ├── skin/
        │   ├── tokens.css      (semantic palette & geometry tokens)
        │   ├── overrides.css   (custom layout, borders, textures, nav)
        │   └── icons.js        (window.BEAST_SKIN SVG icons & hero hooks)
        └── assets/             (local images & optional .ttf/.otf fonts)

Zero third-party dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import html
import json
from pathlib import Path
import re
import shutil
import sys

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,17}$")
PALETTE_START_MARKER = "/* === THEME PALETTE START === */"
PALETTE_END_MARKER = "/* === THEME PALETTE END === */"

LIGHT_PALETTE_BLOCK = """/* === THEME PALETTE START === */
:root,
.screen {
  color-scheme: light;

  /* Core surfaces */
  --bg-screen: #f6f4ef;
  --bg-card: #ffffff;
  --bg-card-2: #ede9e0;
  --bg-wash: #e2edea;
  --bg-pressed: #e5e0d6;

  /* Foregrounds & accents */
  --fg-primary: #1b2028;
  --fg-dim: #646d7a;
  --fg-on-accent: #ffffff;
  --accent: #0f766e;
  --accent-2: #0d9488;

  /* Borders & shape geometry */
  --border-color: #ddd6ca;
  --border-width: 1px;
  --radius-card: 12px;
  --radius-card-sm: 10px;
  --radius-btn: 10px;
  --radius-tile: 12px;
  --radius-pill: 8px;
  --radius-input: 8px;

  /* Status bar & bottom navigation */
  --status-bg: transparent;
  --status-fg: #2b323c;
  --status-brand-fg: #646d7a;
  --status-dot-ok: #15803d;
  --status-dot-off: #94a3b8;
  --batt-fg: #334155;
  --batt-fill: #15803d;
  --batt-low: #dc2626;

  --nav-bg: #ffffff;
  --nav-fg: #64748b;
  --nav-active-fg: var(--accent);
  --nav-border-color: var(--border-color);
  --nav-border-width: 1px;
  --nav-radius-top: 0px;
  --nav-radius-bottom: 0px;

  /* Interactive controls (switches & sliders) */
  --switch-off-bg: #d4cec2;
  --switch-on-bg: var(--accent);
  --switch-knob: #ffffff;
  --slider-track: #d9d3c7;
  --slider-fill: var(--accent);
  --slider-knob: #ffffff;

  /* Typography (offline system or local ../assets/*.ttf stacks only) */
  --font-cjk: "Microsoft YaHei", "PingFang SC", "Noto Sans SC", system-ui, sans-serif;
  --font-num: "Bahnschrift", "Segoe UI", "Helvetica Neue", Arial, sans-serif;
}
/* === THEME PALETTE END === */"""


def default_display_name(slug: str) -> str:
    parts = [p for p in re.split(r"[-_]+", slug) if p]
    return " ".join(p.capitalize() for p in parts) or slug


def replace_palette_block(tokens_css: str, new_block: str) -> str:
    start = tokens_css.find(PALETTE_START_MARKER)
    end = tokens_css.find(PALETTE_END_MARKER)
    if start == -1 or end == -1 or end < start:
        return tokens_css
    end_after = end + len(PALETTE_END_MARKER)
    return tokens_css[:start] + new_block + tokens_css[end_after:]


def patch_index_html(html_text: str, slug: str, name: str) -> str:
    esc_name = html.escape(name, quote=True)
    out = re.sub(
        r'data-look="[^"]*"',
        f'data-look="{slug}"',
        html_text,
        count=1,
    )
    out = re.sub(
        r"<title>.*?</title>",
        f"<title>BEAST HUB · V6.2 · {esc_name}</title>",
        out,
        count=1,
        flags=re.S,
    )
    out = re.sub(
        r'(<span class="tag">).*?(</span>)',
        rf"\g<1>{esc_name} / V6.2\g<2>",
        out,
        count=1,
        flags=re.S,
    )
    out = re.sub(
        r'(<footer class="footer">\s*<span>).*?(</span>)',
        rf"\g<1>BEAST HUB / {esc_name} V6.2\g<2>",
        out,
        count=1,
        flags=re.S,
    )
    return out


def patch_driver_html(html_text: str, slug: str, name: str) -> str:
    esc_name = html.escape(name, quote=True)
    out = re.sub(
        r'data-look="[^"]*"',
        f'data-look="{slug}"',
        html_text,
        count=1,
    )
    out = re.sub(
        r"<title>.*?</title>",
        f"<title>BEAST HUB · Web Album Manager · V6.2 · {esc_name}</title>",
        out,
        count=1,
        flags=re.S,
    )
    out = re.sub(
        r'(<span class="tag">).*?(</span>)',
        rf"\g<1>{esc_name} / Album V6.2\g<2>",
        out,
        count=1,
        flags=re.S,
    )
    return out


def build_manifest(
    *,
    slug: str,
    name: str,
    author: str,
    description: str,
    mode: str,
) -> dict:
    return {
        "schema": "beast-hub-theme/v6.2",
        "slug": slug,
        "name": name,
        "author": author,
        "version": "1.0.0",
        "description": description,
        "entry": "BEAST-HUB-V6.2/index.html",
        "fonts": {
            "cjk": "",
            "ascii": "",
        },
        "hints": {
            "mode": mode,
            "nav_style": "auto",
            "switch_shape": "auto",
            "slider_shape": "auto",
            "tile_pattern": "auto",
            "profile_accent": "auto",
            "settings_cards": "auto",
        },
    }


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Scaffold a self-contained Format-A WLKB BEAST 80 HUB (V6.2) theme.",
    )
    parser.add_argument(
        "--slug",
        required=True,
        help="Lowercase theme identifier matching ^[a-z0-9][a-z0-9_-]{1,17}$ (e.g. 'nordic-slate').",
    )
    parser.add_argument(
        "--name",
        default="",
        help="Human-readable display title (defaults to title-cased slug).",
    )
    parser.add_argument(
        "--out",
        default=".",
        help="Parent output directory where BEAST-HUB-V6.2-<slug>/ will be created (default: current dir).",
    )
    parser.add_argument(
        "--author",
        default="community",
        help="Theme author name recorded in theme.json (default: community).",
    )
    parser.add_argument(
        "--description",
        default="",
        help="Short theme description recorded in theme.json.",
    )
    parser.add_argument(
        "--mode",
        choices=("light", "dark", "auto"),
        default="auto",
        help="Initial light/dark palette mode and theme.json hint (default: auto).",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Overwrite the destination folder if it already exists.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    slug = args.slug.strip()
    if not SLUG_RE.match(slug):
        print(
            f"Error: Invalid --slug '{slug}'. Must match ^[a-z0-9][a-z0-9_-]{{1,17}}$ "
            "(2-18 lowercase letters, digits, '-' or '_', starting with a letter or digit).",
            file=sys.stderr,
        )
        return 2

    name = args.name.strip() or default_display_name(slug)
    author = args.author.strip() or "community"
    description = args.description.strip() or f"Custom {name} theme for WLKB BEAST 80 HUB (V6.2)."

    script_dir = Path(__file__).resolve().parent
    starter_dir = script_dir.parent / "assets" / "v62-starter"
    if not (starter_dir / "index.html").is_file():
        print(
            f"Error: Bundled V6.2 starter template not found at: {starter_dir}",
            file=sys.stderr,
        )
        return 2

    out_parent = Path(args.out).resolve()
    theme_root = out_parent / f"BEAST-HUB-V6.2-{slug}"
    web_dir = theme_root / "BEAST-HUB-V6.2"
    preview_dir = theme_root / "preview"

    if theme_root.exists():
        if not args.force:
            print(
                f"Error: Destination already exists: {theme_root}\n"
                "Re-run with --force to overwrite it.",
                file=sys.stderr,
            )
            return 1
        shutil.rmtree(theme_root)

    theme_root.mkdir(parents=True, exist_ok=True)
    preview_dir.mkdir(parents=True, exist_ok=True)

    shutil.copytree(
        starter_dir,
        web_dir,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
    )

    # Patch index.html and driver.html with theme slug and display title
    index_path = web_dir / "index.html"
    index_path.write_text(
        patch_index_html(index_path.read_text(encoding="utf-8"), slug, name),
        encoding="utf-8",
    )

    driver_path = web_dir / "driver.html"
    if driver_path.is_file():
        driver_path.write_text(
            patch_driver_html(driver_path.read_text(encoding="utf-8"), slug, name),
            encoding="utf-8",
        )

    # Apply light starter palette tokens when --mode light is selected
    tokens_path = web_dir / "skin" / "tokens.css"
    if args.mode == "light" and tokens_path.is_file():
        tokens_css = tokens_path.read_text(encoding="utf-8")
        tokens_path.write_text(
            replace_palette_block(tokens_css, LIGHT_PALETTE_BLOCK),
            encoding="utf-8",
        )

    # Write shared Format-A theme.json manifest
    manifest = build_manifest(
        slug=slug,
        name=name,
        author=author,
        description=description,
        mode=args.mode,
    )
    manifest_path = theme_root / "theme.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    print(f"Created Format-A V6.2 theme: {theme_root}")
    print(f"  Manifest : {manifest_path}")
    print(f"  Entry    : {index_path}")
    print(f"  Skin dir : {web_dir / 'skin'}")
    print(f"  Mode hint: {args.mode}")
    print()
    print("Next steps:")
    print("  1. Customize skin/tokens.css, skin/overrides.css, and skin/icons.js")
    print(f'  2. Lint & render 6-page preview: python "{script_dir / "lint_and_preview.py"}" "{theme_root}"')
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
