#!/usr/bin/env python3
"""Scaffold a self-contained Format-A theme project for WLKB BEAST 80 HUB (V6.2).

Creates:
  <out>/BEAST-HUB-V6.2-<slug>/
    ├── theme.json              (manifest, font bindings, clock_faces link & packer hints)
    ├── clock_faces.json        (4-slot freeform WFCE v1 watchfaces; omit with --no-clock-faces)
    ├── preview/
    └── BEAST-HUB-V6.2/
        ├── index.html          (frozen V6.2 runtime + data-look="<slug>")
        ├── skin/
        │   ├── tokens.css      (semantic palette & geometry tokens)
        │   ├── overrides.css   (custom layout, borders, textures, nav)
        │   └── icons.js        (window.BEAST_SKIN SVG icons, hero, clock, knob & muyu hooks)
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


def build_default_clock_faces(*, mode: str) -> dict:
    """Build a clean, cohesive 4-slot WFCE v1 starter clock_faces.json."""
    if mode == "light":
        bg = "#F6F4EF"
        bg_top = "#FAF8F4"
        bg_bot = "#EAE4D8"
        card = "#FFFFFF"
        card2 = "#EDE9E0"
        border = "#D6CEC0"
        fg = "#1B2028"
        dim = "#646D7A"
        accent = "#0F766E"
        accent2 = "#D97706"
        track = "#DDD6C8"
    else:
        bg = "#0E1318"
        bg_top = "#18212C"
        bg_bot = "#0B0F14"
        card = "#161E26"
        card2 = "#111820"
        border = "#283543"
        fg = "#F1F5F9"
        dim = "#8C9BA8"
        accent = "#F59E0B"
        accent2 = "#34D399"
        track = "#232F3B"

    return {
        "schema": "beast-hub-clock-faces/v1",
        "faces": [
            {
                "slot": 0,
                "name": "Classic Dial",
                "mode": "wfce",
                "bg_color": bg,
                "smooth_second": True,
                "supports_12h": True,
                "widgets": [
                    {
                        "type": "bg_image",
                        "gradient": {
                            "type": "radial",
                            "from": bg_top,
                            "to": bg_bot,
                        },
                    },
                    {
                        "type": "static_image",
                        "cx": 240,
                        "cy": 240,
                        "shape": "ticks",
                        "diameter": 436,
                        "count": 60,
                        "major_every": 5,
                        "length": 10,
                        "major_length": 22,
                        "width": 2,
                        "major_width": 5,
                        "color": dim,
                        "major_color": fg,
                    },
                    {
                        "type": "static_image",
                        "cx": 240,
                        "cy": 334,
                        "shape": "rounded_rect",
                        "w": 164,
                        "h": 34,
                        "radius": 17,
                        "color": card,
                        "border_color": border,
                        "border_width": 1,
                    },
                    {
                        "type": "text_label",
                        "source": "date_week",
                        "x": 240,
                        "y": 324,
                        "size": 16,
                        "align": "center",
                        "color": fg,
                        "format": "auto",
                    },
                    {
                        "type": "analog_hand",
                        "source": "hour",
                        "x": 240,
                        "y": 240,
                        "style": "taper",
                        "length": 116,
                        "tail": 24,
                        "width": 14,
                        "tip_width": 8,
                        "color": fg,
                        "radius": 4,
                    },
                    {
                        "type": "analog_hand",
                        "source": "minute",
                        "x": 240,
                        "y": 240,
                        "style": "taper",
                        "length": 166,
                        "tail": 28,
                        "width": 10,
                        "tip_width": 5,
                        "color": fg,
                        "radius": 4,
                        "smooth": True,
                    },
                    {
                        "type": "analog_hand",
                        "source": "second",
                        "x": 240,
                        "y": 240,
                        "style": "lollipop",
                        "length": 184,
                        "tail": 40,
                        "width": 3,
                        "color": accent,
                        "smooth": True,
                    },
                    {
                        "type": "static_image",
                        "cx": 240,
                        "cy": 240,
                        "shape": "circle",
                        "radius": 10,
                        "color": bg,
                        "border_color": accent,
                        "border_width": 4,
                    },
                ],
            },
            {
                "slot": 1,
                "name": "Poster Digits",
                "mode": "wfce",
                "bg_color": bg,
                "smooth_second": False,
                "supports_12h": True,
                "widgets": [
                    {
                        "type": "bg_image",
                        "gradient": {
                            "type": "linear",
                            "from": bg_top,
                            "to": bg_bot,
                            "angle": 180,
                        },
                    },
                    {
                        "type": "text_label",
                        "source": "date_week",
                        "x": 240,
                        "y": 54,
                        "size": 22,
                        "align": "center",
                        "color": dim,
                        "format": "verbose",
                    },
                    {
                        "type": "img_digits",
                        "source": "hour",
                        "x": 240,
                        "y": 104,
                        "size": 124,
                        "align": "center",
                        "gap": 10,
                        "leading_zero": True,
                        "mono": True,
                        "color": fg,
                    },
                    {
                        "type": "img_digits",
                        "source": "minute",
                        "x": 240,
                        "y": 244,
                        "size": 124,
                        "align": "center",
                        "gap": 10,
                        "leading_zero": True,
                        "mono": True,
                        "color": accent,
                    },
                    {
                        "type": "text_label",
                        "source": "ampm",
                        "x": 384,
                        "y": 118,
                        "size": 18,
                        "align": "left",
                        "color": dim,
                        "hide_in_24h": True,
                    },
                    {
                        "type": "text_label",
                        "source": "battery",
                        "x": 240,
                        "y": 402,
                        "size": 18,
                        "align": "center",
                        "color": dim,
                        "format": "verbose",
                    },
                ],
            },
            {
                "slot": 2,
                "name": "Dual Telemetry",
                "mode": "wfce",
                "bg_color": bg,
                "smooth_second": True,
                "supports_12h": True,
                "widgets": [
                    {
                        "type": "arc_progress",
                        "source": "second",
                        "x": 240,
                        "y": 240,
                        "diameter": 430,
                        "thickness": 14,
                        "start_angle": 270,
                        "sweep_angle": 360,
                        "color": accent,
                        "bg_color": track,
                        "rounded": True,
                        "smooth": True,
                    },
                    {
                        "type": "arc_progress",
                        "source": "battery",
                        "x": 240,
                        "y": 240,
                        "diameter": 378,
                        "thickness": 10,
                        "start_angle": 270,
                        "sweep_angle": 360,
                        "color": accent2,
                        "bg_color": track,
                        "rounded": True,
                    },
                    {
                        "type": "text_label",
                        "source": "weekday",
                        "x": 240,
                        "y": 122,
                        "size": 20,
                        "align": "center",
                        "color": dim,
                        "format": "verbose",
                    },
                    {
                        "type": "img_digits",
                        "source": "time_hhmm",
                        "x": 240,
                        "y": 176,
                        "size": 88,
                        "align": "center",
                        "gap": 6,
                        "leading_zero": True,
                        "mono": True,
                        "color": fg,
                    },
                    {
                        "type": "text_label",
                        "source": "second",
                        "x": 240,
                        "y": 284,
                        "size": 28,
                        "align": "center",
                        "color": accent,
                    },
                    {
                        "type": "text_label",
                        "source": "date_mmdd",
                        "x": 180,
                        "y": 336,
                        "size": 18,
                        "align": "center",
                        "color": fg,
                        "format": "auto",
                    },
                    {
                        "type": "text_label",
                        "source": "battery",
                        "x": 300,
                        "y": 336,
                        "size": 18,
                        "align": "center",
                        "color": accent2,
                        "format": "auto",
                    },
                ],
            },
            {
                "slot": 3,
                "name": "Minimal Calendar",
                "mode": "wfce",
                "bg_color": bg,
                "smooth_second": False,
                "supports_12h": True,
                "widgets": [
                    {
                        "type": "static_image",
                        "cx": 240,
                        "cy": 84,
                        "shape": "rounded_rect",
                        "w": 396,
                        "h": 72,
                        "radius": 18,
                        "color": card,
                        "border_color": border,
                        "border_width": 1,
                    },
                    {
                        "type": "text_label",
                        "source": "date_full",
                        "x": 66,
                        "y": 72,
                        "size": 22,
                        "align": "left",
                        "color": fg,
                        "format": "auto",
                    },
                    {
                        "type": "text_label",
                        "source": "weekday",
                        "x": 414,
                        "y": 72,
                        "size": 22,
                        "align": "right",
                        "color": accent,
                        "format": "auto",
                    },
                    {
                        "type": "img_digits",
                        "source": "time_hhmm",
                        "x": 240,
                        "y": 176,
                        "size": 106,
                        "align": "center",
                        "gap": 6,
                        "leading_zero": True,
                        "mono": True,
                        "color": fg,
                    },
                    {
                        "type": "static_image",
                        "cx": 240,
                        "cy": 362,
                        "shape": "rounded_rect",
                        "w": 396,
                        "h": 64,
                        "radius": 16,
                        "color": card2,
                        "border_color": border,
                        "border_width": 1,
                    },
                    {
                        "type": "text_label",
                        "source": "ampm",
                        "x": 68,
                        "y": 350,
                        "size": 20,
                        "align": "left",
                        "color": dim,
                        "hide_in_24h": False,
                    },
                    {
                        "type": "text_label",
                        "source": "battery",
                        "x": 412,
                        "y": 350,
                        "size": 20,
                        "align": "right",
                        "color": accent,
                        "format": "verbose",
                    },
                ],
            },
        ],
    }


def build_manifest(
    *,
    slug: str,
    name: str,
    author: str,
    description: str,
    mode: str,
    include_clock_faces: bool = True,
) -> dict:
    manifest: dict = {
        "schema": "beast-hub-theme/v6.2",
        "slug": slug,
        "name": name,
        "author": author,
        "version": "1.0.0",
        "description": description,
        "entry": "BEAST-HUB-V6.2/index.html",
    }
    if include_clock_faces:
        manifest["clock_faces"] = "clock_faces.json"
    manifest["fonts"] = {
        "cjk": "",
        "ascii": "",
    }
    manifest["hints"] = {
        "mode": mode,
        "nav_style": "auto",
        "switch_shape": "auto",
        "slider_shape": "auto",
        "tile_pattern": "auto",
        "profile_accent": "auto",
        "settings_cards": "auto",
    }
    return manifest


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
        "--no-clock-faces",
        action="store_true",
        help="Skip generating starter clock_faces.json (omit 4-slot WFCE watchface config).",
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
    include_clock_faces = not args.no_clock_faces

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
        include_clock_faces=include_clock_faces,
    )
    manifest_path = theme_root / "theme.json"
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    clock_faces_path: Path | None = None
    if include_clock_faces:
        clock_faces_path = theme_root / "clock_faces.json"
        clock_faces_data = build_default_clock_faces(mode=args.mode)
        clock_faces_path.write_text(
            json.dumps(clock_faces_data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    print(f"Created Format-A V6.2 theme: {theme_root}")
    print(f"  Manifest  : {manifest_path}")
    if clock_faces_path is not None:
        print(f"  Watchfaces: {clock_faces_path} (4 starter WFCE v1 slots)")
    print(f"  Entry     : {index_path}")
    print(f"  Skin dir  : {web_dir / 'skin'}")
    print(f"  Mode hint : {args.mode}")
    print()
    print("Next steps:")
    print("  1. Customize skin/tokens.css, skin/overrides.css, skin/icons.js, and clock_faces.json")
    print(
        f'  2. Lint & render previews (6 UI pages + knob/muyu + 4 watchfaces): '
        f'python "{script_dir / "lint_and_preview.py"}" "{theme_root}"'
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
