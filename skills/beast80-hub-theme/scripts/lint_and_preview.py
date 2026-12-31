#!/usr/bin/env python3
"""Validate a WLKB BEAST 80 HUB (V6.2) theme + clock_faces.json and render previews.

Static checks (zero external dependencies; runs in CI with --no-browser):
  - Validates theme.json schema, slug format, entry path, clock_faces link, fonts, optional muyu sprites, and hints
  - Validates clock_faces.json (schema 'beast-hub-clock-faces/v1'):
      * 1..4 faces, unique slots 0..3, valid mode (wfce/clpk/html_round/file)
      * WFCE v1: 1..24 widgets, <= 48 baked assets, 7 widget types, 16 source enums
      * Local src/srcs/font/thumb/title_src file existence inside theme_root, zero http(s)://
      * 480x480 coordinate, arc, hand, and sizing sanity warnings
  - Validates index.html required hooks (data-look, #live, skin/*, app.js)
  - Rejects external http:// or https:// URLs in HTML, CSS, JS, and JSON
  - Verifies local url(...) and assets/... references exist on disk
  - Checks assets/ file sizes against single-asset (500 KiB) and total (2 MiB) budgets

Browser checks (default when --no-browser is omitted; uses local Chrome/Edge via stdlib CDP):
  - Loads ?view=screen at 480x480 across all 6 core UI states:
    home, keyboard, media, apps, lighting (tab 1), settings
  - Fails on any uncaught JS exception, console error, or missing required DOM selector
  - Stitches labeled 2x3 UI contact sheet (preview/preview_6pages.png) at 1:1 native pixels
  - Captures Volume Knob + Custom Keys (3x3) + Electronic Wooden Fish (Rest & Hit) and
    stitches labeled 2x2 contact sheet (preview/preview_knob_muyu.png) at 1:1 native pixels
  - When clock_faces.json is present, renders all 4 watchface slots at 10:10:36 (supporting
    all 7 WFCE v1 widgets, html_round live capture, clpk/file badges) and stitches labeled
    2x2 watchface contact sheet (preview/preview_4clocks.png) at 1:1 native pixels

Zero third-party Python dependencies (Python 3.9+ stdlib only).
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
from typing import Any
import urllib.parse
import urllib.request

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,17}$")
HEX_COLOR_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
SINGLE_ASSET_WARN_BYTES = 500 * 1024        # 500 KiB
TOTAL_ASSETS_WARN_BYTES = 2 * 1024 * 1024   # 2 MiB

ALLOWED_XML_NS_PREFIXES = (
    "http://www.w3.org/2000/svg",
    "http://www.w3.org/1999/xlink",
    "http://www.w3.org/1999/xhtml",
    "http://www.w3.org/XML/1998/namespace",
)

HINT_ENUMS: dict[str, set[Any]] = {
    "mode": {"auto", "light", "dark"},
    "nav_style": {"auto", "float", "docked"},
    "switch_shape": {"auto", "pill", "square"},
    "slider_shape": {"auto", "pill", "square"},
    "tile_pattern": {"auto", "uniform", "checker", "palette"},
    "profile_accent": {"auto", True, False, "true", "false"},
    "settings_cards": {"auto", True, False, "true", "false"},
}

MUYU_MANIFEST_KEYS = ("rest", "swing", "hit", "bg")
MUYU_ALLOWED_EXTS = {".png", ".svg", ".jpg", ".jpeg", ".webp"}

CLOCK_FACES_SCHEMA = "beast-hub-clock-faces/v1"
CLOCK_FACE_MODES = {"wfce", "clpk", "html_round", "file"}
CLOCK_SLOT_META: dict[int, tuple[str, str]] = {
    0: ("0x6C", "Peeking Cat"),
    1: ("0x6D", "Round Candy"),
    2: ("0x6F", "3D Flip"),
    3: ("0x6E", "Arc Dome"),
}

WFCE_MAX_WIDGETS = 24
WFCE_MAX_ASSETS = 48

WFCE_WIDGET_TYPES = {
    "bg_image",
    "analog_hand",
    "img_digits",
    "img_select",
    "text_label",
    "arc_progress",
    "static_image",
}

WFCE_DATA_SOURCES = {
    "none",
    "hour",
    "minute",
    "second",
    "time_hhmm",
    "time_hhmmss",
    "date_mmdd",
    "date_full",
    "month",
    "day",
    "weekday",
    "ampm",
    "battery",
    "colon_blink",
    "date_week",
    "year",
}

WFCE_HAND_SOURCES = {"hour", "minute", "second", "battery"}
WFCE_DIGITS_SOURCES = {"hour", "minute", "second", "time_hhmm", "time_hhmmss", "month", "day", "year", "battery"}
WFCE_SELECT_SOURCES = {"none", "ampm", "colon_blink", "weekday", "month", "day", "hour", "minute", "second", "battery"}
WFCE_ARC_SOURCES = {"none", "second", "minute", "hour", "battery", "month", "day", "weekday"}

WFCE_ALIGNS = {"left", "center", "right"}
WFCE_TEXT_FORMATS = {"auto", "compact", "verbose", "cn_short"}
WFCE_HAND_STYLES = {"bar", "taper", "needle", "lollipop"}
WFCE_STATIC_SHAPES = {"circle", "ring", "rect", "rounded_rect", "ticks", "text"}
WFCE_GRADIENT_TYPES = {"linear", "radial"}

PREVIEW_PAGES: tuple[tuple[str, str, dict[str, Any], tuple[str, ...]], ...] = (
    (
        "home",
        "01 · HOME",
        {"page": "home", "section": "home", "mode": "docked"},
        ("#live", ".status", ".nav", ".nav button[data-nav]", ".dock-main", ".dock-stats", ".full-action", ".quick"),
    ),
    (
        "keyboard",
        "02 · KEYBOARD",
        {"page": "keyboard", "section": "keyboard", "mode": "docked"},
        ("#live", ".status", ".nav", ".profiles", ".scope-row .segmented", ".rt-row .toggle", ".parameter-track", ".travel .ruler"),
    ),
    (
        "media",
        "03 · MEDIA",
        {"page": "media", "section": "media", "mode": "docked"},
        ("#live", ".status", ".nav", ".album-art", ".transport", ".volume-keys", ".quick"),
    ),
    (
        "apps",
        "04 · APPS",
        {"page": "apps", "section": "apps", "mode": "docked", "appPage": 0},
        ("#live", ".status", ".nav", ".apps-grid", ".app-tile[data-go]"),
    ),
    (
        "lighting",
        "05 · LIGHTING",
        {"page": "lighting", "section": "apps", "mode": "docked", "lightTab": 1},
        ("#live", ".status", ".nav", ".light-tabs", ".lamp-diagram", ".zone-options"),
    ),
    (
        "settings",
        "06 · SETTINGS",
        {"page": "settings", "section": "apps", "mode": "docked"},
        ("#live", ".status", ".nav", ".setting-row"),
    ),
)


# ============================================================================
# Static Validation Helpers
# ============================================================================

def _is_within(child: Path, parent: Path) -> bool:
    try:
        child.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _is_number(val: Any) -> bool:
    return isinstance(val, (int, float)) and not isinstance(val, bool)


def _is_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _is_hex_color(val: Any) -> bool:
    return isinstance(val, str) and bool(HEX_COLOR_RE.match(val.strip()))


def _strip_html_comments(text: str) -> str:
    return re.sub(r"<!--.*?-->", "", text, flags=re.S)


def _strip_css_comments(text: str) -> str:
    token_re = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|/\*.*?\*/', re.S)
    return token_re.sub(lambda m: "" if m.group(0).startswith("/*") else m.group(0), text)


def _strip_js_comments(text: str) -> str:
    token_re = re.compile(
        r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`|/\*.*?\*/|//[^\n]*',
        re.S,
    )
    return token_re.sub(
        lambda m: "" if m.group(0).startswith(("/*", "//")) else m.group(0),
        text,
    )


def _resolve_theme_paths(input_path: Path) -> tuple[Path, Path | None, Path | None, Path | None]:
    """Return (theme_root, manifest_path, web_dir, index_html)."""
    p = input_path.resolve()
    if p.is_file():
        if p.name == "theme.json":
            return p.parent, p, None, None
        if p.suffix.lower() in (".html", ".htm"):
            web_dir = p.parent
            cand_manifest = web_dir.parent / "theme.json"
            if cand_manifest.is_file():
                return web_dir.parent, cand_manifest, web_dir, p
            return web_dir, None, web_dir, p
        return p.parent, None, None, None

    if (p / "theme.json").is_file():
        return p, p / "theme.json", None, None

    if (p / "index.html").is_file():
        cand_manifest = p.parent / "theme.json"
        if cand_manifest.is_file():
            return p.parent, cand_manifest, p, p / "index.html"
        return p, None, p, p / "index.html"

    nested = p / "BEAST-HUB-V6.2" / "index.html"
    if nested.is_file():
        return p, None, nested.parent, nested

    return p, None, None, None


def _is_valid_hint_value(key: str, value: Any) -> bool:
    allowed = HINT_ENUMS[key]
    if key in ("profile_accent", "settings_cards"):
        if isinstance(value, bool):
            return True
        return isinstance(value, str) and value in ("auto", "true", "false")
    return isinstance(value, str) and value in allowed


def _check_external_urls(clean_text: str, rel_label: str, errors: list[str]) -> None:
    for m in re.finditer(r"https?://[^\s'\"`<>)\]]+", clean_text, re.I):
        url = m.group(0).rstrip(".,;:")
        if any(url.lower().startswith(ns.lower()) for ns in ALLOWED_XML_NS_PREFIXES):
            continue
        errors.append(f"{rel_label}: External URL is forbidden (offline packing required): {url}")

    # Also catch protocol-relative remote URLs like href="//fonts.googleapis.com/..." or url("//cdn...")
    for m in re.finditer(
        r"""(?:src|href)\s*=\s*['"](//[^'"]+)['"]|url\(\s*['"]?(//[^)'"]+)['"]?\s*\)""",
        clean_text,
        re.I,
    ):
        url = (m.group(1) or m.group(2) or "").strip()
        if url:
            errors.append(f"{rel_label}: Protocol-relative remote URL is forbidden: {url}")


def _clean_ref(raw: str) -> str:
    ref = raw.strip().strip("'\"")
    ref = ref.split("#", 1)[0].split("?", 1)[0].strip()
    return ref


def _should_skip_ref(ref: str) -> bool:
    if not ref:
        return True
    low = ref.lower()
    return (
        low.startswith(("http://", "https://", "//", "data:", "mailto:", "javascript:", "blob:", "var(", "#"))
        or "${" in ref
    )


def _looks_like_remote_url(val: str) -> bool:
    low = val.strip().lower()
    return low.startswith(("http://", "https://", "//"))


def _looks_like_font_path(val: str) -> bool:
    s = val.strip()
    low = s.lower()
    return (
        "/" in s
        or "\\" in s
        or s.startswith(".")
        or low.endswith((".ttf", ".otf", ".ttc", ".woff", ".woff2"))
    )


def _resolve_local_theme_file(
    raw_ref: str,
    *,
    base_dir: Path,
    web_dir: Path,
    theme_root: Path,
) -> tuple[Path | None, str | None]:
    """Resolve a local asset path safely inside theme_root.

    Returns (resolved_path, error_reason).
    """
    ref = raw_ref.strip()
    if not ref:
        return None, "path is empty"
    if _looks_like_remote_url(ref):
        return None, f"external URL is forbidden (offline packing required): {ref}"
    if ref.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:[\\/]", ref):
        return None, f"must be a relative path inside the theme directory (got {ref!r})"

    seen: set[Path] = set()
    escaped = False
    for anchor in (base_dir, web_dir, theme_root):
        cand = (anchor / ref).resolve()
        if cand in seen:
            continue
        seen.add(cand)
        if not _is_within(cand, theme_root):
            escaped = True
            continue
        if cand.is_file():
            return cand, None

    if escaped:
        return None, f"path escapes theme directory: {ref}"
    return None, f"referenced local file not found inside theme: {ref}"


def _validate_clock_faces(
    clock_faces_path: Path,
    *,
    theme_root: Path,
    web_dir: Path,
    errors: list[str],
    warnings: list[str],
) -> dict[str, Any] | None:
    """Validate clock_faces.json against the beast-hub-clock-faces/v1 contract."""
    rel_cf = str(clock_faces_path.relative_to(theme_root)).replace("\\", "/")
    raw_text = clock_faces_path.read_text(encoding="utf-8-sig", errors="replace")
    _check_external_urls(raw_text, rel_cf, errors)

    try:
        data = json.loads(raw_text)
    except Exception as exc:
        errors.append(f"{rel_cf}: Invalid JSON ({exc})")
        return None

    if not isinstance(data, dict):
        errors.append(f"{rel_cf}: Root value must be a JSON object.")
        return None

    schema = data.get("schema")
    if schema != CLOCK_FACES_SCHEMA:
        errors.append(f"{rel_cf}: 'schema' must be '{CLOCK_FACES_SCHEMA}' (got {schema!r}).")

    faces = data.get("faces")
    if not isinstance(faces, list) or not (1 <= len(faces) <= 4):
        errors.append(f"{rel_cf}: 'faces' must be a JSON array with 1..4 entries.")
        return None

    seen_slots: set[int] = set()
    base_dir = clock_faces_path.parent
    summary_faces: list[dict[str, Any]] = []

    for idx, face in enumerate(faces):
        fpfx = f"{rel_cf}: faces[{idx}]"
        if not isinstance(face, dict):
            errors.append(f"{fpfx}: Must be a JSON object.")
            continue

        slot = face.get("slot")
        if not _is_int(slot) or not (0 <= slot <= 3):
            errors.append(f"{fpfx}: 'slot' must be an integer in 0..3 (got {slot!r}).")
            slot_val = -1
        else:
            slot_val = int(slot)
            if slot_val in seen_slots:
                errors.append(f"{fpfx}: Duplicate slot {slot_val} (each slot 0..3 may appear at most once).")
            seen_slots.add(slot_val)

        mode = face.get("mode")
        if not isinstance(mode, str) or mode not in CLOCK_FACE_MODES:
            errors.append(
                f"{fpfx}: 'mode' must be one of {sorted(CLOCK_FACE_MODES)} (got {mode!r})."
            )
            mode_val = ""
        else:
            mode_val = mode

        name = face.get("name")
        if name is None or (isinstance(name, str) and not name.strip()):
            warnings.append(f"{fpfx}: 'name' is missing or empty (used to bake picker A8 title).")
        elif not isinstance(name, str):
            errors.append(f"{fpfx}: 'name' must be a string.")

        name_ascii = face.get("name_ascii")
        if name_ascii is not None:
            if not isinstance(name_ascii, str):
                errors.append(f"{fpfx}: 'name_ascii' must be a string.")
            elif not name_ascii.isascii() or len(name_ascii) > 23:
                warnings.append(f"{fpfx}: 'name_ascii' should be <= 23 printable ASCII chars.")

        bg_color = face.get("bg_color")
        if bg_color is not None and not _is_hex_color(bg_color):
            errors.append(f"{fpfx}: 'bg_color' must be a hex color like '#14181F' (got {bg_color!r}).")

        for bkey in ("smooth_second", "supports_12h"):
            if bkey in face and not isinstance(face[bkey], bool):
                errors.append(f"{fpfx}: '{bkey}' must be a boolean.")

        for opt_img_key in ("thumb", "title_src"):
            oval = face.get(opt_img_key)
            if oval is None or oval == "":
                continue
            if not isinstance(oval, str):
                errors.append(f"{fpfx}: '{opt_img_key}' must be a relative path string.")
            else:
                resolved, reason = _resolve_local_theme_file(
                    oval, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                )
                if resolved is None:
                    errors.append(f"{fpfx}: {opt_img_key} {reason}")

        widget_count = 0
        est_assets = 0

        if mode_val == "file":
            fsrc = face.get("src") if face.get("src") is not None else face.get("file")
            if not isinstance(fsrc, str) or not fsrc.strip():
                errors.append(f"{fpfx}: mode='file' requires a local 'src' (or 'file') path.")
            else:
                resolved, reason = _resolve_local_theme_file(
                    fsrc, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                )
                if resolved is None:
                    errors.append(f"{fpfx}: src {reason}")
                else:
                    try:
                        hdr = resolved.read_bytes()[:4]
                        if hdr not in (b"WFCE", b"CLPK"):
                            warnings.append(
                                f"{fpfx}: file '{fsrc}' header magic {hdr!r} is neither 'WFCE' nor 'CLPK'."
                            )
                    except OSError as exc:
                        errors.append(f"{fpfx}: Unable to read file '{fsrc}': {exc}")

        elif mode_val == "wfce":
            widgets = face.get("widgets")
            if not isinstance(widgets, list) or not (1 <= len(widgets) <= WFCE_MAX_WIDGETS):
                errors.append(
                    f"{fpfx}: mode='wfce' requires 'widgets' array with 1..{WFCE_MAX_WIDGETS} items."
                )
            else:
                widget_count = len(widgets)
                for widx, w in enumerate(widgets):
                    wpfx = f"{fpfx}.widgets[{widx}]"
                    if not isinstance(w, dict):
                        errors.append(f"{wpfx}: Must be a JSON object.")
                        continue

                    wtype = w.get("type")
                    if not isinstance(wtype, str) or wtype not in WFCE_WIDGET_TYPES:
                        errors.append(
                            f"{wpfx}: Invalid widget 'type' {wtype!r} "
                            f"(allowed: {sorted(WFCE_WIDGET_TYPES)})."
                        )
                        continue

                    # Common fields
                    src_ds = w.get("source")
                    if src_ds is not None:
                        if not isinstance(src_ds, str) or src_ds not in WFCE_DATA_SOURCES:
                            errors.append(
                                f"{wpfx}: Invalid 'source' {src_ds!r} "
                                f"(allowed: {sorted(WFCE_DATA_SOURCES)})."
                            )

                    if "align" in w and w["align"] not in WFCE_ALIGNS:
                        errors.append(f"{wpfx}: 'align' must be one of {sorted(WFCE_ALIGNS)} (got {w['align']!r}).")

                    if "opacity" in w:
                        opa = w["opacity"]
                        if not _is_int(opa) or not (0 <= opa <= 255):
                            errors.append(f"{wpfx}: 'opacity' must be an integer 0..255 (got {opa!r}).")

                    for ckey in ("color", "bg_color", "border_color", "major_color"):
                        if ckey in w and w[ckey] is not None and w[ckey] != "":
                            if not _is_hex_color(w[ckey]):
                                errors.append(f"{wpfx}: '{ckey}' must be a hex color (got {w[ckey]!r}).")

                    # Check local font reference if provided
                    if "font" in w and w["font"] not in (None, ""):
                        fval = w["font"]
                        if not isinstance(fval, str):
                            errors.append(f"{wpfx}: 'font' must be a string.")
                        elif _looks_like_remote_url(fval):
                            errors.append(f"{wpfx}: 'font' external URL is forbidden: {fval}")
                        elif _looks_like_font_path(fval):
                            resolved, reason = _resolve_local_theme_file(
                                fval, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                            )
                            if resolved is None:
                                errors.append(f"{wpfx}: font {reason}")

                    # Basic coordinate sanity warnings
                    for coord_key in ("x", "y", "cx", "cy"):
                        if coord_key in w and w[coord_key] is not None:
                            cv = w[coord_key]
                            if not _is_number(cv):
                                errors.append(f"{wpfx}: '{coord_key}' must be numeric (got {cv!r}).")
                            elif cv < -40 or cv > 520:
                                warnings.append(
                                    f"{wpfx}: '{coord_key}={cv}' is far outside the 480x480 design canvas."
                                )

                    # Per-widget validation & asset count estimation
                    if wtype == "bg_image":
                        est_assets += 1
                        has_src = isinstance(w.get("src"), str) and bool(w["src"].strip())
                        has_grad = isinstance(w.get("gradient"), dict)
                        if not has_src and not has_grad:
                            errors.append(f"{wpfx}: bg_image requires local 'src' or 'gradient' object.")
                        if has_src:
                            resolved, reason = _resolve_local_theme_file(
                                w["src"], base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                            )
                            if resolved is None:
                                errors.append(f"{wpfx}: src {reason}")
                        if "gradient" in w and w["gradient"] is not None:
                            grad = w["gradient"]
                            if not isinstance(grad, dict):
                                errors.append(f"{wpfx}: 'gradient' must be a JSON object.")
                            else:
                                gtype = grad.get("type", "linear")
                                if gtype not in WFCE_GRADIENT_TYPES:
                                    errors.append(f"{wpfx}: gradient.type must be 'linear' or 'radial' (got {gtype!r}).")
                                gcolors = grad.get("colors")
                                if gcolors is not None:
                                    if not isinstance(gcolors, list) or len(gcolors) < 2 or not all(_is_hex_color(c) for c in gcolors):
                                        errors.append(f"{wpfx}: gradient.colors must be an array of >= 2 hex colors.")
                                else:
                                    for gk in ("from", "to"):
                                        if not _is_hex_color(grad.get(gk)):
                                            errors.append(f"{wpfx}: gradient.{gk} must be a hex color.")
                        if "darken" in w:
                            dk = w["darken"]
                            if not _is_int(dk) or not (0 <= dk <= 255):
                                errors.append(f"{wpfx}: 'darken' must be an integer 0..255 (got {dk!r}).")

                    elif wtype == "analog_hand":
                        est_assets += 1
                        if src_ds not in WFCE_HAND_SOURCES:
                            errors.append(
                                f"{wpfx}: analog_hand 'source' must be one of {sorted(WFCE_HAND_SOURCES)} (got {src_ds!r})."
                            )
                        if "style" in w and w["style"] not in WFCE_HAND_STYLES:
                            errors.append(
                                f"{wpfx}: analog_hand 'style' must be one of {sorted(WFCE_HAND_STYLES)} (got {w['style']!r})."
                            )
                        if w.get("src"):
                            if not isinstance(w["src"], str):
                                errors.append(f"{wpfx}: 'src' must be a string path.")
                            else:
                                resolved, reason = _resolve_local_theme_file(
                                    w["src"], base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                                )
                                if resolved is None:
                                    errors.append(f"{wpfx}: src {reason}")
                        else:
                            length = w.get("length", 120)
                            if not _is_number(length) or length <= 0:
                                errors.append(f"{wpfx}: vector analog_hand requires positive 'length'.")
                            else:
                                hx = float(w.get("x", 240)) if _is_number(w.get("x", 240)) else 240.0
                                hy = float(w.get("y", 240)) if _is_number(w.get("y", 240)) else 240.0
                                if hx - length < 0 or hx + length > 480 or hy - length < 0 or hy + length > 480:
                                    warnings.append(
                                        f"{wpfx}: analog_hand length={length} around ({hx:.0f},{hy:.0f}) may clip outside 480x480."
                                    )

                    elif wtype == "img_digits":
                        if src_ds not in WFCE_DIGITS_SOURCES:
                            errors.append(
                                f"{wpfx}: img_digits 'source' must be one of {sorted(WFCE_DIGITS_SOURCES)} (got {src_ds!r})."
                            )
                        srcs = w.get("srcs")
                        if srcs is not None:
                            if not isinstance(srcs, list) or len(srcs) not in (10, 11):
                                errors.append(f"{wpfx}: img_digits 'srcs' must list 10 (0-9) or 11 (0-9 + ':') local files.")
                            else:
                                est_assets += len(srcs)
                                for s_idx, spath in enumerate(srcs):
                                    if not isinstance(spath, str):
                                        errors.append(f"{wpfx}: srcs[{s_idx}] must be a string path.")
                                    else:
                                        resolved, reason = _resolve_local_theme_file(
                                            spath, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                                        )
                                        if resolved is None:
                                            errors.append(f"{wpfx}: srcs[{s_idx}] {reason}")
                        else:
                            sz = w.get("size")
                            if not _is_number(sz) or sz <= 0:
                                errors.append(f"{wpfx}: img_digits without 'srcs' requires positive numeric 'size'.")
                            elif sz < 10 or sz > 300:
                                warnings.append(f"{wpfx}: img_digits size={sz} is outside recommended 10..300 px range.")
                            need_colon = bool(w.get("include_colon")) or src_ds in ("time_hhmm", "time_hhmmss")
                            est_assets += 11 if need_colon else 10

                    elif wtype == "img_select":
                        if src_ds not in WFCE_SELECT_SOURCES:
                            errors.append(
                                f"{wpfx}: img_select 'source' must be one of {sorted(WFCE_SELECT_SOURCES)} (got {src_ds!r})."
                            )
                        srcs = w.get("srcs")
                        labels = w.get("labels")
                        if srcs is not None:
                            if not isinstance(srcs, list) or len(srcs) == 0:
                                errors.append(f"{wpfx}: img_select 'srcs' must be a non-empty array of local files.")
                            else:
                                est_assets += len(srcs)
                                for s_idx, spath in enumerate(srcs):
                                    if not isinstance(spath, str):
                                        errors.append(f"{wpfx}: srcs[{s_idx}] must be a string path.")
                                    else:
                                        resolved, reason = _resolve_local_theme_file(
                                            spath, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                                        )
                                        if resolved is None:
                                            errors.append(f"{wpfx}: srcs[{s_idx}] {reason}")
                        elif labels is not None:
                            if not isinstance(labels, list) or len(labels) == 0 or not all(isinstance(x, str) for x in labels):
                                errors.append(f"{wpfx}: img_select 'labels' must be a non-empty array of strings.")
                            else:
                                est_assets += len(labels)
                        else:
                            errors.append(f"{wpfx}: img_select requires either 'srcs' or 'labels'.")

                    elif wtype == "text_label":
                        if src_ds is None:
                            errors.append(f"{wpfx}: text_label requires a 'source'.")
                        elif src_ds == "none":
                            warnings.append(
                                f"{wpfx}: text_label with source='none' renders blank on firmware; "
                                "use static_image shape='text' for static labels."
                            )
                        if "format" in w and w["format"] not in WFCE_TEXT_FORMATS:
                            errors.append(
                                f"{wpfx}: text_label 'format' must be one of {sorted(WFCE_TEXT_FORMATS)} (got {w['format']!r})."
                            )
                        sz = w.get("size", w.get("h", 16))
                        if not _is_number(sz) or sz <= 0:
                            errors.append(f"{wpfx}: text_label 'size' must be a positive number.")
                        elif sz < 10 or sz > 160:
                            warnings.append(f"{wpfx}: text_label size={sz} is outside typical 10..160 px range.")

                    elif wtype == "arc_progress":
                        if src_ds not in WFCE_ARC_SOURCES:
                            errors.append(
                                f"{wpfx}: arc_progress 'source' must be one of {sorted(WFCE_ARC_SOURCES)} (got {src_ds!r})."
                            )
                        diam = w.get("diameter", w.get("w", (float(w["radius"]) * 2 if _is_number(w.get("radius")) else 200)))
                        thick = w.get("thickness", w.get("h", 10))
                        if not _is_number(diam) or diam < 16 or diam > 540:
                            errors.append(f"{wpfx}: arc_progress 'diameter' must be in 16..540 (got {diam!r}).")
                        if not _is_number(thick) or thick < 1 or (_is_number(diam) and thick > diam / 2):
                            errors.append(f"{wpfx}: arc_progress 'thickness' must be in 1..diameter/2 (got {thick!r}).")
                        if _is_number(diam):
                            ax = float(w.get("x", 240)) if _is_number(w.get("x", 240)) else 240.0
                            ay = float(w.get("y", 240)) if _is_number(w.get("y", 240)) else 240.0
                            r = float(diam) / 2.0
                            if ax - r < 0 or ax + r > 480 or ay - r < 0 or ay + r > 480:
                                warnings.append(
                                    f"{wpfx}: arc_progress diameter={diam} centered at ({ax:.0f},{ay:.0f}) extends outside 480x480."
                                )

                    elif wtype == "static_image":
                        est_assets += 1
                        has_src = isinstance(w.get("src"), str) and bool(w["src"].strip())
                        has_shape = isinstance(w.get("shape"), str) and bool(w["shape"].strip())
                        if not has_src and not has_shape:
                            errors.append(f"{wpfx}: static_image requires local 'src' or procedural 'shape'.")
                        if has_src:
                            resolved, reason = _resolve_local_theme_file(
                                w["src"], base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
                            )
                            if resolved is None:
                                errors.append(f"{wpfx}: src {reason}")
                        if has_shape:
                            shp = w["shape"]
                            if shp not in WFCE_STATIC_SHAPES:
                                errors.append(
                                    f"{wpfx}: static_image 'shape' must be one of {sorted(WFCE_STATIC_SHAPES)} (got {shp!r})."
                                )
                            elif shp == "ticks":
                                td = w.get("diameter", 436)
                                if _is_number(td) and td > 480:
                                    warnings.append(f"{wpfx}: ticks diameter={td} exceeds 480x480 canvas.")
                            elif shp == "text" and not isinstance(w.get("text"), str):
                                errors.append(f"{wpfx}: static_image shape='text' requires string 'text'.")

                if est_assets > WFCE_MAX_ASSETS:
                    errors.append(
                        f"{fpfx}: Estimated baked assets ({est_assets}) exceeds WFCE v1 hard limit ({WFCE_MAX_ASSETS})."
                    )

        summary_faces.append(
            {
                "slot": slot_val,
                "name": name if isinstance(name, str) else "",
                "mode": mode_val,
                "widgets": widget_count,
                "est_assets": est_assets,
            }
        )

    return {
        "path": str(clock_faces_path),
        "rel_path": rel_cf,
        "schema": schema,
        "faces_count": len(faces),
        "faces": summary_faces,
        "raw": data,
    }


def run_static_checks(input_path: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    info: dict[str, Any] = {}

    if not input_path.exists():
        errors.append(f"Theme path does not exist: {input_path}")
        return {"errors": errors, "warnings": warnings, "info": info}

    theme_root, manifest_path, web_dir, index_html = _resolve_theme_paths(input_path)
    manifest: dict[str, Any] | None = None
    manifest_slug: str | None = None
    declared_clock_faces: str | None = None

    # 1. Validate theme.json (Format-A manifest)
    if manifest_path is not None:
        info["manifest_path"] = str(manifest_path)
        try:
            raw_manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
        except Exception as exc:
            errors.append(f"theme.json: Invalid JSON ({exc})")
            raw_manifest = None

        if raw_manifest is not None:
            if not isinstance(raw_manifest, dict):
                errors.append("theme.json: Root value must be a JSON object.")
            else:
                manifest = raw_manifest
                schema = manifest.get("schema")
                if schema != "beast-hub-theme/v6.2":
                    errors.append(
                        f"theme.json: 'schema' must be 'beast-hub-theme/v6.2' (got {schema!r})."
                    )

                slug = manifest.get("slug")
                if not isinstance(slug, str) or not SLUG_RE.match(slug):
                    errors.append(
                        f"theme.json: 'slug' must match ^[a-z0-9][a-z0-9_-]{{1,17}}$ (got {slug!r})."
                    )
                else:
                    manifest_slug = slug
                    info["slug"] = slug

                name = manifest.get("name")
                if not isinstance(name, str) or not name.strip():
                    errors.append("theme.json: 'name' must be a non-empty string.")
                else:
                    info["name"] = name.strip()

                author = manifest.get("author")
                if not isinstance(author, str) or not author.strip():
                    warnings.append("theme.json: 'author' is missing or empty.")

                version = manifest.get("version")
                if not isinstance(version, str) or not version.strip():
                    errors.append("theme.json: 'version' must be a non-empty string.")

                if "description" in manifest and not isinstance(manifest["description"], str):
                    errors.append("theme.json: 'description' must be a string.")

                entry = manifest.get("entry")
                if not isinstance(entry, str) or not entry.strip():
                    errors.append("theme.json: 'entry' must be a non-empty relative path.")
                elif entry.startswith(("/", "\\")) or "://" in entry:
                    errors.append(f"theme.json: 'entry' must be a relative local path (got {entry!r}).")
                else:
                    resolved_entry = (theme_root / entry).resolve()
                    if not _is_within(resolved_entry, theme_root):
                        errors.append(f"theme.json: 'entry' escapes theme directory: {entry}")
                    elif not resolved_entry.is_file():
                        errors.append(f"theme.json: 'entry' file not found: {entry}")
                    else:
                        index_html = resolved_entry
                        web_dir = resolved_entry.parent

                # Optional clock_faces path in theme.json
                cf_field = manifest.get("clock_faces")
                if cf_field is not None and cf_field != "":
                    if not isinstance(cf_field, str):
                        errors.append("theme.json: 'clock_faces' must be a relative path string.")
                    else:
                        declared_clock_faces = cf_field.strip()

                # Fonts validation
                fonts = manifest.get("fonts")
                if fonts is not None:
                    if not isinstance(fonts, dict):
                        errors.append("theme.json: 'fonts' must be an object with optional 'cjk' and 'ascii' keys.")
                    else:
                        for fkey in ("cjk", "ascii"):
                            fval = fonts.get(fkey, "")
                            if fval is None or fval == "":
                                continue
                            if not isinstance(fval, str):
                                errors.append(f"theme.json: fonts.{fkey} must be a string path.")
                                continue
                            if re.match(r"^https?://", fval, re.I):
                                errors.append(f"theme.json: fonts.{fkey} must be a local file, not a URL: {fval}")
                                continue
                            candidates = []
                            if web_dir is not None:
                                candidates.append(web_dir / fval)
                            candidates.append(theme_root / fval)
                            found_font = next((c for c in candidates if c.is_file() and _is_within(c, theme_root)), None)
                            if found_font is None:
                                errors.append(f"theme.json: fonts.{fkey} file not found inside theme: {fval}")
                            elif found_font.suffix.lower() not in (".ttf", ".otf", ".ttc"):
                                warnings.append(
                                    f"theme.json: fonts.{fkey} has unusual extension '{found_font.suffix}' (expected .ttf/.otf/.ttc)."
                                )

                # Optional muyu sprites validation
                muyu_cfg = manifest.get("muyu")
                if muyu_cfg is not None:
                    if not isinstance(muyu_cfg, dict):
                        errors.append(
                            "theme.json: 'muyu' must be a JSON object with optional keys 'rest', 'swing', 'hit', 'bg'."
                        )
                    else:
                        resolved_muyu: dict[str, str] = {}
                        muyu_web_dir = web_dir if web_dir is not None else theme_root
                        for mkey, mval in muyu_cfg.items():
                            if mkey not in MUYU_MANIFEST_KEYS:
                                errors.append(
                                    f"theme.json: Unknown muyu key '{mkey}' "
                                    f"(allowed: {', '.join(MUYU_MANIFEST_KEYS)})."
                                )
                                continue
                            if mval is None or mval == "":
                                continue
                            if not isinstance(mval, str):
                                errors.append(f"theme.json: muyu.{mkey} must be a relative path string.")
                                continue
                            resolved_m, reason = _resolve_local_theme_file(
                                mval, base_dir=theme_root, web_dir=muyu_web_dir, theme_root=theme_root
                            )
                            if resolved_m is None:
                                errors.append(f"theme.json: muyu.{mkey} {reason}")
                                continue
                            if resolved_m.suffix.lower() not in MUYU_ALLOWED_EXTS:
                                errors.append(
                                    f"theme.json: muyu.{mkey} has unsupported extension '{resolved_m.suffix}' "
                                    f"(allowed: {', '.join(sorted(MUYU_ALLOWED_EXTS))})."
                                )
                                continue
                            resolved_muyu[mkey] = str(resolved_m)
                        if ("swing" in resolved_muyu or "hit" in resolved_muyu) and "rest" not in resolved_muyu:
                            warnings.append(
                                "theme.json: muyu defines 'swing'/'hit' without 'rest'; "
                                "HubThemeStudio.exe requires at least 'rest' to activate custom muyu frames."
                            )
                        if resolved_muyu:
                            info["muyu"] = resolved_muyu

                # Hints validation
                hints = manifest.get("hints")
                if hints is not None:
                    if not isinstance(hints, dict):
                        errors.append("theme.json: 'hints' must be a JSON object.")
                    else:
                        for hkey, hval in hints.items():
                            if hkey not in HINT_ENUMS:
                                warnings.append(f"theme.json: Unknown hint key '{hkey}'.")
                            elif not _is_valid_hint_value(hkey, hval):
                                errors.append(
                                    f"theme.json: Invalid value for hints.{hkey}: {hval!r} "
                                    f"(allowed: {sorted(str(v) for v in HINT_ENUMS[hkey])})."
                                )
    else:
        warnings.append("No Format-A theme.json found; validating web directory directly.")

    if index_html is None or web_dir is None or not index_html.is_file():
        errors.append(f"Could not locate entry index.html under: {input_path}")
        return {"errors": errors, "warnings": warnings, "info": info}

    info["theme_root"] = str(theme_root)
    info["web_dir"] = str(web_dir)
    info["index_html"] = str(index_html)

    # 2. Discover & validate clock_faces.json (declared in theme.json or auto-discovered)
    clock_faces_path: Path | None = None
    if declared_clock_faces:
        resolved_cf, reason = _resolve_local_theme_file(
            declared_clock_faces, base_dir=theme_root, web_dir=web_dir, theme_root=theme_root
        )
        if resolved_cf is None:
            errors.append(f"theme.json: clock_faces {reason}")
        else:
            clock_faces_path = resolved_cf
    else:
        for cand in (theme_root / "clock_faces.json", web_dir / "skin" / "clock_faces.json"):
            if cand.is_file():
                clock_faces_path = cand.resolve()
                break

    if clock_faces_path is not None:
        cf_info = _validate_clock_faces(
            clock_faces_path,
            theme_root=theme_root,
            web_dir=web_dir,
            errors=errors,
            warnings=warnings,
        )
        if cf_info is not None:
            info["clock_faces"] = cf_info

    # 3. Validate index.html structure & required V6.2 / skin includes
    html_raw = index_html.read_text(encoding="utf-8", errors="replace")
    html_clean = _strip_html_comments(html_raw)

    m_look = re.search(r'\bdata-look\s*=\s*["\']([^"\']+)["\']', html_clean, re.I)
    if not m_look:
        errors.append('index.html: Missing data-look="<slug>" attribute on <html>.')
    else:
        html_slug = m_look.group(1).strip()
        info.setdefault("slug", html_slug)
        if not SLUG_RE.match(html_slug):
            errors.append(f"index.html: data-look='{html_slug}' does not match ^[a-z0-9][a-z0-9_-]{{1,17}}$.")
        if manifest_slug and html_slug != manifest_slug:
            errors.append(
                f"index.html: data-look='{html_slug}' does not match theme.json slug='{manifest_slug}'."
            )

    if not re.search(r"""\bid\s*=\s*["']live["']""", html_clean):
        errors.append('index.html: Missing required screen mount container id="live".')

    for req_file in ("skin/tokens.css", "skin/overrides.css", "skin/icons.js", "app.js"):
        ref_pat = re.compile(rf"""(?:href|src)\s*=\s*["'](?:\./)?{re.escape(req_file)}["']""", re.I)
        if not ref_pat.search(html_clean):
            errors.append(f"index.html: Missing required reference to '{req_file}'.")
        if not (web_dir / req_file).is_file():
            errors.append(f"Missing required file on disk: {req_file}")

    # 4. Scan index.html + skin/*.css + skin/*.js for external URLs and broken local references
    rel_html = str(index_html.relative_to(theme_root)).replace("\\", "/")
    _check_external_urls(html_clean, rel_html, errors)

    for attr_m in re.finditer(r"""\b(?:src|href)\s*=\s*["']([^"']+)["']""", html_clean, re.I):
        ref = _clean_ref(attr_m.group(1))
        if _should_skip_ref(ref):
            continue
        target = (web_dir / ref).resolve()
        if not _is_within(target, theme_root):
            errors.append(f"{rel_html}: Local reference escapes theme directory: {ref}")
        elif not target.exists():
            errors.append(f"{rel_html}: Referenced local file does not exist: {ref}")

    skin_dir = web_dir / "skin"
    if skin_dir.is_dir():
        for css_path in sorted(skin_dir.rglob("*.css")):
            rel_css = str(css_path.relative_to(theme_root)).replace("\\", "/")
            css_clean = _strip_css_comments(css_path.read_text(encoding="utf-8", errors="replace"))
            _check_external_urls(css_clean, rel_css, errors)

            # Check @import local files
            for imp_m in re.finditer(r"""@import\s+(?:url\(\s*)?["']([^"']+)["']""", css_clean, re.I):
                ref = _clean_ref(imp_m.group(1))
                if _should_skip_ref(ref):
                    continue
                target = (css_path.parent / ref).resolve()
                if not _is_within(target, theme_root) or not target.is_file():
                    errors.append(f"{rel_css}: @import target not found: {ref}")

            # Check CSS url(...) references (resolved relative to CSS file directory)
            for url_m in re.finditer(r"""url\(\s*([^)]+?)\s*\)""", css_clean, re.I):
                ref = _clean_ref(url_m.group(1))
                if _should_skip_ref(ref):
                    continue
                target = (css_path.parent / ref).resolve()
                if not _is_within(target, theme_root):
                    errors.append(f"{rel_css}: CSS url() escapes theme directory: {ref}")
                elif not target.is_file():
                    if ref.startswith("assets/") and (web_dir / ref).is_file():
                        errors.append(
                            f"{rel_css}: CSS url('{ref}') not found relative to skin/. "
                            f"Use url('../{ref}') instead."
                        )
                    else:
                        errors.append(f"{rel_css}: Referenced CSS asset does not exist: {ref}")

        for js_path in sorted(skin_dir.rglob("*.js")):
            rel_js = str(js_path.relative_to(theme_root)).replace("\\", "/")
            js_clean = _strip_js_comments(js_path.read_text(encoding="utf-8", errors="replace"))
            _check_external_urls(js_clean, rel_js, errors)

            for str_m in re.finditer(r"""(['"`])((?:\.\.?/)?assets/[^'"`\s]+)\1""", js_clean):
                ref = _clean_ref(str_m.group(2))
                if _should_skip_ref(ref):
                    continue
                # JS strings are usually injected into index.html (relative to web_dir)
                target = (web_dir / ref).resolve()
                if not _is_within(target, theme_root):
                    errors.append(f"{rel_js}: Asset reference escapes theme directory: {ref}")
                elif not target.is_file():
                    errors.append(f"{rel_js}: Referenced asset does not exist: {ref}")

    # 5. Asset size budget checks
    assets_dir = web_dir / "assets"
    asset_count = 0
    total_asset_bytes = 0
    if assets_dir.is_dir():
        for fp in sorted(assets_dir.rglob("*")):
            if not fp.is_file() or fp.name == ".gitkeep" or fp.name.startswith("."):
                continue
            size = fp.stat().st_size
            asset_count += 1
            total_asset_bytes += size
            if size > SINGLE_ASSET_WARN_BYTES:
                rel_asset = str(fp.relative_to(web_dir)).replace("\\", "/")
                warnings.append(
                    f"Asset '{rel_asset}' is {size / 1024:.1f} KiB (> 500 KiB budget); "
                    "consider resizing or compressing to stay within Flash/SDRAM limits."
                )
        if total_asset_bytes > TOTAL_ASSETS_WARN_BYTES:
            warnings.append(
                f"Total assets/ size is {total_asset_bytes / (1024 * 1024):.2f} MiB (> 2.00 MiB budget)."
            )

    info["assets"] = {"count": asset_count, "total_bytes": total_asset_bytes}
    return {"errors": errors, "warnings": warnings, "info": info}


# ============================================================================
# Zero-Dependency Headless Chrome/Edge CDP Runtime Verifier & Preview Stitcher
# ============================================================================

def find_headless_browser() -> Path | None:
    """Locate a local Chromium-based browser (Chrome, Chromium, or Microsoft Edge)."""
    env_exe = os.environ.get("BEAST_CHROME_EXE", "").strip()
    if env_exe and Path(env_exe).is_file():
        return Path(env_exe)

    candidates: list[Path] = []
    if sys.platform == "win32":
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates.extend([
            Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
            Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
            Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
        ])
        if local_app:
            candidates.append(Path(local_app) / r"Google\Chrome\Application\chrome.exe")
            candidates.append(Path(local_app) / r"Microsoft\Edge\Application\msedge.exe")
    elif sys.platform == "darwin":
        candidates.extend([
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
            Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
        ])
    else:
        candidates.extend([
            Path("/usr/bin/google-chrome"),
            Path("/usr/bin/google-chrome-stable"),
            Path("/usr/bin/chromium"),
            Path("/usr/bin/chromium-browser"),
            Path("/usr/bin/microsoft-edge"),
        ])

    for cand in candidates:
        if cand.is_file():
            return cand

    for cmd_name in (
        "google-chrome",
        "google-chrome-stable",
        "chromium",
        "chromium-browser",
        "microsoft-edge",
        "chrome",
        "chrome.exe",
        "msedge",
        "msedge.exe",
    ):
        found = shutil.which(cmd_name)
        if found and Path(found).is_file():
            return Path(found)

    return None


class _MinimalCDPWebSocket:
    """Minimal RFC 6455 WebSocket client over stdlib sockets for local Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 25.0) -> None:
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path += "?" + parsed.query

        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            "Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self._sock.sendall(req.encode("ascii"))

        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket handshake closed unexpectedly.")
            buf += chunk
        header, rest = buf.split(b"\r\n\r\n", 1)
        if b"101 " not in header.split(b"\r\n", 1)[0]:
            raise ConnectionError(f"CDP WebSocket handshake failed: {header!r}")

        expected = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected.encode("ascii") not in header:
            raise ConnectionError("CDP WebSocket Sec-WebSocket-Accept mismatch.")
        self._buf = bytearray(rest)

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self._sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise ConnectionError("CDP WebSocket connection closed.")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        length = len(payload)
        mask = os.urandom(4)
        hdr = bytearray([0x81])
        if length < 126:
            hdr.append(0x80 | length)
        elif length < 65536:
            hdr.append(0x80 | 126)
            hdr.extend(struct.pack("!H", length))
        else:
            hdr.append(0x80 | 127)
            hdr.extend(struct.pack("!Q", length))
        hdr.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self._sock.sendall(bytes(hdr) + masked)

    def _send_pong(self, payload: bytes) -> None:
        mask = os.urandom(4)
        hdr = bytearray([0x8A, 0x80 | len(payload)]) + mask
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self._sock.sendall(bytes(hdr) + masked)

    def recv_text(self) -> str:
        fragments: list[bytes] = []
        while True:
            b0, b1 = self._recv_exact(2)
            fin = (b0 & 0x80) != 0
            opcode = b0 & 0x0F
            masked = (b1 & 0x80) != 0
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else None
            payload = self._recv_exact(length)
            if mask_key is not None:
                payload = bytes(b ^ mask_key[i & 3] for i, b in enumerate(payload))

            if opcode == 0x9:
                self._send_pong(payload)
                continue
            if opcode == 0xA:
                continue
            if opcode == 0x8:
                raise ConnectionError("CDP WebSocket closed by browser.")
            fragments.append(payload)
            if fin:
                return b"".join(fragments).decode("utf-8")

    def close(self) -> None:
        try:
            self._sock.close()
        except OSError:
            pass


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class _HeadlessCDPSession:
    """Minimal headless Chromium/Edge session for runtime checks and screenshot stitching."""

    def __init__(self, browser_exe: Path) -> None:
        self.browser_exe = browser_exe
        self._proc: subprocess.Popen[bytes] | None = None
        self._profile_dir: Path | None = None
        self._ws: _MinimalCDPWebSocket | None = None
        self._msg_id = 0
        self._events: list[dict[str, Any]] = []

    def __enter__(self) -> "_HeadlessCDPSession":
        self.start()
        return self

    def __exit__(self, *_exc: Any) -> None:
        self.close()

    def start(self) -> None:
        port = _pick_free_port()
        self._profile_dir = Path(tempfile.mkdtemp(prefix=f"beast80_lint_{os.getpid()}_"))
        cmd = [
            str(self.browser_exe),
            "--headless=new",
            f"--remote-debugging-port={port}",
            f"--user-data-dir={self._profile_dir}",
            "--window-size=480,480",
            "--force-device-scale-factor=1",
            "--hide-scrollbars",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-gpu",
            "--disable-lcd-text",
            "--allow-file-access-from-files",
            "--font-render-hinting=none",
            "about:blank",
        ]
        if sys.platform.startswith("linux") and os.geteuid() == 0:
            cmd.append("--no-sandbox")
        creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
        self._proc = subprocess.Popen(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=creation_flags,
        )

        ws_url: str | None = None
        deadline = time.monotonic() + 20.0
        while time.monotonic() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=1.5) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                for t in targets:
                    if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                        ws_url = str(t["webSocketDebuggerUrl"])
                        break
                if ws_url:
                    break
            except Exception:
                time.sleep(0.15)
        if not ws_url:
            self.close()
            raise RuntimeError(f"Headless browser ({self.browser_exe.name}) CDP startup timed out.")

        self._ws = _MinimalCDPWebSocket(ws_url, timeout=25.0)
        self.send("Page.enable")
        self.send("Runtime.enable")
        self.send("Log.enable")

    def close(self) -> None:
        if self._ws is not None:
            self._ws.close()
            self._ws = None
        if self._proc is not None:
            try:
                self._proc.terminate()
                self._proc.wait(timeout=4.0)
            except Exception:
                try:
                    self._proc.kill()
                except Exception:
                    pass
            self._proc = None
        if self._profile_dir is not None:
            shutil.rmtree(self._profile_dir, ignore_errors=True)
            self._profile_dir = None
        self._events.clear()

    def send(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        assert self._ws is not None
        self._msg_id += 1
        req_id = self._msg_id
        self._ws.send_text(json.dumps({"id": req_id, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self._ws.recv_text())
            if msg.get("id") == req_id:
                if "error" in msg:
                    raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                return msg.get("result") or {}
            if "method" in msg:
                self._events.append(msg)

    def wait_event(self, event_name: str, timeout: float = 15.0) -> dict[str, Any]:
        assert self._ws is not None
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            for idx, ev in enumerate(self._events):
                if ev.get("method") == event_name:
                    return self._events.pop(idx)
            msg = json.loads(self._ws.recv_text())
            if msg.get("method") == event_name:
                return msg
            if "method" in msg:
                self._events.append(msg)
        raise TimeoutError(f"Timed out waiting for CDP event: {event_name}")

    def drain_runtime_errors(self) -> list[str]:
        found: list[str] = []
        remaining: list[dict[str, Any]] = []
        for ev in self._events:
            method = ev.get("method")
            params = ev.get("params") or {}
            if method == "Runtime.exceptionThrown":
                details = params.get("exceptionDetails") or {}
                exc = details.get("exception") or {}
                desc = exc.get("description") or details.get("text") or "Uncaught JS exception"
                found.append(f"JS exception: {desc.splitlines()[0]}")
            elif method == "Runtime.consoleAPICalled" and params.get("type") == "error":
                args = params.get("args") or []
                msg = " ".join(str(a.get("value") or a.get("description") or "") for a in args).strip()
                found.append(f"Console error: {msg or 'error'}")
            elif method == "Log.entryAdded":
                entry = params.get("entry") or {}
                if entry.get("level") == "error":
                    found.append(f"Browser error: {entry.get('text') or 'error'}")
            else:
                remaining.append(ev)
        self._events = remaining
        return found

    def set_viewport(self, width: int, height: int) -> None:
        self.send(
            "Emulation.setDeviceMetricsOverride",
            {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False},
        )

    def navigate(self, url: str) -> None:
        self.send("Page.navigate", {"url": url})
        self.wait_event("Page.loadEventFired")

    def eval_js(self, expr: str) -> Any:
        res = self.send(
            "Runtime.evaluate",
            {"expression": expr, "returnByValue": True, "awaitPromise": True},
        )
        if "exceptionDetails" in res:
            details = res["exceptionDetails"]
            exc = details.get("exception") or {}
            msg = exc.get("description") or details.get("text") or "JS evaluation error"
            raise RuntimeError(msg.splitlines()[0])
        return (res.get("result") or {}).get("value")

    def wait_settled(self) -> None:
        self.eval_js(
            "document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1)))))"
        )

    def screenshot_b64(self, width: int, height: int) -> str:
        shot = self.send(
            "Page.captureScreenshot",
            {
                "format": "png",
                "clip": {"x": 0, "y": 0, "width": width, "height": height, "scale": 1},
            },
        )
        return str(shot["data"])


def _stitch_contact_sheet(
    session: _HeadlessCDPSession,
    tiles: list[tuple[str, str]],
    *,
    title: str,
    subtitle: str,
    cols: int,
    rows: int,
    out_path: Path,
) -> None:
    """Render a crisp labeled contact sheet at exact 1:1 native 480x480 tile pixels via CDP."""
    pad = 16
    tile_w = 480
    tile_h = 480
    label_h = 30
    header_h = 44
    total_w = cols * tile_w + (cols + 1) * pad
    total_h = header_h + rows * (tile_h + label_h) + (rows + 1) * pad

    cards_html = []
    for label, b64 in tiles:
        cards_html.append(
            '<div class="card">'
            f'<div class="lbl">{html.escape(label)}</div>'
            f'<img src="data:image/png;base64,{b64}" width="480" height="480" alt="{html.escape(label)}">'
            "</div>"
        )

    sheet_html = (
        "<!doctype html><html><head><meta charset='utf-8'><style>"
        "*{box-sizing:border-box;margin:0;padding:0;}"
        f"html,body{{width:{total_w}px;height:{total_h}px;overflow:hidden;background:#0d1117;"
        'color:#e6edf3;font-family:"Segoe UI","PingFang SC","Microsoft YaHei",system-ui,sans-serif;}'
        f".hdr{{height:{header_h}px;padding:0 {pad}px;display:flex;align-items:center;"
        "justify-content:space-between;background:#161b22;border-bottom:1px solid #30363d;font-size:14px;}"
        ".hdr strong{font-weight:700;letter-spacing:0.3px;}"
        ".hdr span{color:#8b949e;font-size:12px;font-family:Consolas,monospace;}"
        f".grid{{display:grid;grid-template-columns:repeat({cols},{tile_w}px);gap:{pad}px;padding:{pad}px;}}"
        ".card{background:#161b22;border:1px solid #30363d;border-radius:6px;overflow:hidden;}"
        f".lbl{{height:{label_h}px;padding:0 12px;display:flex;align-items:center;font-size:12px;"
        "font-weight:700;letter-spacing:0.5px;color:#c9d1d9;border-bottom:1px solid #30363d;"
        "white-space:nowrap;overflow:hidden;text-overflow:ellipsis;}"
        ".card img{display:block;width:480px;height:480px;image-rendering:pixelated;}"
        "</style></head><body>"
        f'<div class="hdr"><strong>{html.escape(title)}</strong>'
        f"<span>{html.escape(subtitle)}</span></div>"
        f'<div class="grid">{"".join(cards_html)}</div>'
        "</body></html>"
    )

    tmp_dir = session._profile_dir or Path(tempfile.gettempdir())
    sheet_file = tmp_dir / f"sheet_{os.getpid()}_{cols}x{rows}.html"
    sheet_file.write_text(sheet_html, encoding="utf-8")
    try:
        session.set_viewport(total_w, total_h)
        session.navigate(sheet_file.resolve().as_uri())
        session.wait_settled()
        png_bytes = base64.b64decode(session.screenshot_b64(total_w, total_h))
    finally:
        sheet_file.unlink(missing_ok=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_out = out_path.parent / f".{out_path.name}.{os.getpid()}.tmp"
    tmp_out.write_bytes(png_bytes)
    os.replace(tmp_out, out_path)


# ============================================================================
# 4-Watchface Local Canvas Preview Renderer (10:10:36 @ 480x480 via CDP)
# ============================================================================

def _prepare_watchface_preview_payload(
    clock_faces_info: dict[str, Any],
    *,
    theme_root: Path,
    web_dir: Path,
    html_round_b64: str | None,
) -> tuple[list[dict[str, Any]], list[tuple[str, str]]]:
    """Resolve local file URIs and build 4 normalized slot specs + @font-face declarations."""
    cf_path = Path(clock_faces_info["path"])
    base_dir = cf_path.parent
    raw = clock_faces_info.get("raw") or {}
    faces_by_slot: dict[int, dict[str, Any]] = {}
    for face in raw.get("faces") or []:
        if isinstance(face, dict) and _is_int(face.get("slot")) and 0 <= int(face["slot"]) <= 3:
            faces_by_slot[int(face["slot"])] = face

    font_faces: list[tuple[str, str]] = []
    font_map: dict[Path, str] = {}

    def register_font(raw_font: Any) -> str:
        if not isinstance(raw_font, str) or not raw_font.strip():
            return ""
        if _looks_like_font_path(raw_font):
            resolved, _err = _resolve_local_theme_file(
                raw_font, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
            )
            if resolved is not None:
                if resolved not in font_map:
                    fam = f"BeastWfceFont{len(font_map)}"
                    font_map[resolved] = fam
                    font_faces.append((fam, resolved.resolve().as_uri()))
                return font_map[resolved]
        return raw_font.strip()

    def resolve_uri(raw_src: Any) -> str:
        if not isinstance(raw_src, str) or not raw_src.strip():
            return ""
        resolved, _err = _resolve_local_theme_file(
            raw_src, base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
        )
        return resolved.resolve().as_uri() if resolved is not None else ""

    normalized_slots: list[dict[str, Any]] = []
    for slot in range(4):
        hex_id, default_name = CLOCK_SLOT_META[slot]
        face = faces_by_slot.get(slot)
        if face is None:
            normalized_slots.append(
                {
                    "slot": slot,
                    "hex_id": hex_id,
                    "name": default_name,
                    "mode": "clpk",
                    "fallback": True,
                    "label": f"SLOT {slot} ({hex_id}) · {default_name} [FACTORY CLPK]",
                }
            )
            continue

        mode = str(face.get("mode") or "clpk")
        name = str(face.get("name") or default_name).strip() or default_name
        label = f"SLOT {slot} ({hex_id}) · {name} [{mode.upper()}]"
        entry: dict[str, Any] = {
            "slot": slot,
            "hex_id": hex_id,
            "name": name,
            "mode": mode,
            "label": label,
            "bg_color": str(face.get("bg_color") or "#000000"),
            "smooth_second": bool(face.get("smooth_second", False)),
            "supports_12h": bool(face.get("supports_12h", True)),
            "thumb_uri": resolve_uri(face.get("thumb")),
            "html_round_b64": html_round_b64 if mode == "html_round" else "",
            "widgets": [],
        }

        if mode == "file":
            fsrc = face.get("src") or face.get("file") or ""
            resolved, _err = _resolve_local_theme_file(
                str(fsrc), base_dir=base_dir, web_dir=web_dir, theme_root=theme_root
            )
            if resolved is not None:
                raw_bytes = resolved.read_bytes()
                magic = raw_bytes[:4].decode("ascii", errors="replace")
                entry["file_info"] = f"{resolved.name} ({len(raw_bytes) / 1024:.1f} KiB, magic={magic})"
            else:
                entry["file_info"] = str(fsrc)

        elif mode == "wfce":
            norm_widgets: list[dict[str, Any]] = []
            for w in face.get("widgets") or []:
                if not isinstance(w, dict):
                    continue
                nw = dict(w)
                if nw.get("src"):
                    nw["_src_uri"] = resolve_uri(nw["src"])
                if isinstance(nw.get("srcs"), list):
                    nw["_srcs_uris"] = [resolve_uri(s) for s in nw["srcs"]]
                if nw.get("font"):
                    nw["_font_family"] = register_font(nw["font"])
                norm_widgets.append(nw)
            entry["widgets"] = norm_widgets

        normalized_slots.append(entry)

    return normalized_slots, font_faces


def _build_wfce_renderer_html(
    slots: list[dict[str, Any]],
    font_faces: list[tuple[str, str]],
) -> str:
    """Generate a self-contained offline HTML5 Canvas page that renders all 4 480x480 faces at 10:10:36."""
    font_css = "\n".join(
        f'@font-face {{ font-family: "{fam}"; src: url("{uri}"); font-weight: 100 900; }}'
        for fam, uri in font_faces
    )
    slots_json = json.dumps(slots, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!doctype html>
<html>
<head>
<meta charset="utf-8">
<style>
{font_css}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{ width: 480px; height: 480px; overflow: hidden; background: #000; }}
canvas {{ display: block; width: 480px; height: 480px; }}
</style>
</head>
<body>
<canvas id="c" width="480" height="480"></canvas>
<script>
const SLOTS = {slots_json};
const SNAP = {{
  year: 2026, month: 2, day: 14, weekday: 3, // Wed
  hour24: 10, hour12: 10, minute: 10, second: 36, ms: 0,
  battery: 85, use12h: false
}};
const WEEK_CN = ["周日","周一","周二","周三","周四","周五","周六"];
const WEEK_EN_S = ["SUN","MON","TUE","WED","THU","FRI","SAT"];
const WEEK_EN_L = ["SUNDAY","MONDAY","TUESDAY","WEDNESDAY","THURSDAY","FRIDAY","SATURDAY"];
const MONTH_EN = ["JAN","FEB","MAR","APR","MAY","JUN","JUL","AUG","SEP","OCT","NOV","DEC"];
const DEF_FONT = 'Bahnschrift, "Segoe UI", "PingFang SC", "Microsoft YaHei", Arial, sans-serif';
const IMG_CACHE = new Map();

function pad2(n) {{ return String(n).padStart(2, '0'); }}

function loadImage(uri) {{
  if (!uri) return Promise.resolve(null);
  if (IMG_CACHE.has(uri)) return Promise.resolve(IMG_CACHE.get(uri));
  return new Promise((resolve) => {{
    const img = new Image();
    img.onload = () => {{ IMG_CACHE.set(uri, img); resolve(img); }};
    img.onerror = () => {{ IMG_CACHE.set(uri, null); resolve(null); }};
    img.src = uri;
  }});
}}

async function preloadAll() {{
  const uris = new Set();
  for (const s of SLOTS) {{
    if (s.thumb_uri) uris.add(s.thumb_uri);
    for (const w of (s.widgets || [])) {{
      if (w._src_uri) uris.add(w._src_uri);
      for (const u of (w._srcs_uris || [])) if (u) uris.add(u);
    }}
  }}
  await Promise.all([...uris].map(loadImage));
  await document.fonts.ready;
}}

function formatLabelText(w) {{
  const ds = w.source || 'none';
  const fmt = w.format || 'auto';
  const h = SNAP.use12h ? SNAP.hour12 : SNAP.hour24;
  switch (ds) {{
    case 'hour': return fmt === 'compact' ? String(h) : pad2(h);
    case 'minute': return pad2(SNAP.minute);
    case 'second': return pad2(SNAP.second);
    case 'time_hhmm':
      if (fmt === 'compact') return `${{h}}:${{pad2(SNAP.minute)}}`;
      if (fmt === 'verbose' && SNAP.use12h) return `${{pad2(h)}}:${{pad2(SNAP.minute)}} AM`;
      return `${{pad2(h)}}:${{pad2(SNAP.minute)}}`;
    case 'time_hhmmss': return `${{pad2(h)}}:${{pad2(SNAP.minute)}}:${{pad2(SNAP.second)}}`;
    case 'date_mmdd':
      if (fmt === 'compact') return `${{pad2(SNAP.month)}}.${{pad2(SNAP.day)}}`;
      if (fmt === 'verbose') return `${{MONTH_EN[SNAP.month - 1]}} ${{pad2(SNAP.day)}}`;
      if (fmt === 'cn_short') return `${{SNAP.month}}月${{SNAP.day}}日`;
      return `${{pad2(SNAP.month)}}/${{pad2(SNAP.day)}}`;
    case 'date_full':
      if (fmt === 'compact') return `${{SNAP.year}}.${{pad2(SNAP.month)}}.${{pad2(SNAP.day)}}`;
      if (fmt === 'cn_short') return `${{SNAP.year}}/${{pad2(SNAP.month)}}/${{pad2(SNAP.day)}} ${{WEEK_CN[SNAP.weekday]}}`;
      return `${{SNAP.year}}-${{pad2(SNAP.month)}}-${{pad2(SNAP.day)}}`;
    case 'month':
      if (fmt === 'verbose') return MONTH_EN[SNAP.month - 1];
      if (fmt === 'compact') return String(SNAP.month);
      return pad2(SNAP.month);
    case 'day': return fmt === 'compact' ? String(SNAP.day) : pad2(SNAP.day);
    case 'weekday':
      if (fmt === 'cn_short') return WEEK_CN[SNAP.weekday];
      if (fmt === 'verbose') return WEEK_EN_L[SNAP.weekday];
      return WEEK_EN_S[SNAP.weekday];
    case 'ampm':
      if (!SNAP.use12h && w.hide_in_24h) return '';
      return SNAP.hour24 < 12 ? 'AM' : 'PM';
    case 'battery':
      if (fmt === 'compact') return String(SNAP.battery);
      if (fmt === 'verbose') return `BAT ${{SNAP.battery}}%`;
      return `${{SNAP.battery}}%`;
    case 'colon_blink': return ':';
    case 'date_week':
      if (fmt === 'cn_short') return `${{WEEK_CN[SNAP.weekday]}} ${{SNAP.month}}/${{SNAP.day}}`;
      if (fmt === 'compact') return `${{SNAP.month}}.${{SNAP.day}} ${{WEEK_EN_S[SNAP.weekday]}}`;
      if (fmt === 'verbose') return `${{MONTH_EN[SNAP.month - 1]}} ${{pad2(SNAP.day)}} ${{WEEK_EN_S[SNAP.weekday]}}`;
      return `${{pad2(SNAP.month)}}/${{pad2(SNAP.day)}} ${{WEEK_EN_S[SNAP.weekday]}}`;
    case 'year': return fmt === 'compact' ? pad2(SNAP.year % 100) : String(SNAP.year);
    default: return '';
  }}
}}

function roundRectPath(ctx, x, y, w, h, r) {{
  const rr = Math.max(0, Math.min(r || 0, Math.min(w, h) / 2));
  ctx.beginPath();
  ctx.moveTo(x + rr, y);
  ctx.arcTo(x + w, y, x + w, y + h, rr);
  ctx.arcTo(x + w, y + h, x, y + h, rr);
  ctx.arcTo(x, y + h, x, y, rr);
  ctx.arcTo(x, y, x + w, y, rr);
  ctx.closePath();
}}

function alignedX(anchorX, width, align) {{
  if (align === 'center') return anchorX - width / 2;
  if (align === 'right') return anchorX - width;
  return anchorX;
}}

function drawBgWidget(ctx, w) {{
  const x = w.x ?? 0, y = w.y ?? 0, ww = w.w ?? 480, hh = w.h ?? 480;
  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;
  if (w._src_uri && IMG_CACHE.get(w._src_uri)) {{
    ctx.drawImage(IMG_CACHE.get(w._src_uri), x, y, ww, hh);
  }} else if (w.gradient) {{
    const g = w.gradient;
    const colors = Array.isArray(g.colors) && g.colors.length >= 2 ? g.colors : [g.from || '#222', g.to || '#000'];
    let grd;
    if (g.type === 'radial') {{
      grd = ctx.createRadialGradient(x + ww / 2, y + hh / 2, 0, x + ww / 2, y + hh / 2, Math.max(ww, hh) * 0.72);
    }} else {{
      const rad = (((g.angle ?? 180) - 90) * Math.PI) / 180;
      const cx = x + ww / 2, cy = y + hh / 2;
      const dx = Math.cos(rad) * ww * 0.5, dy = Math.sin(rad) * hh * 0.5;
      grd = ctx.createLinearGradient(cx - dx, cy - dy, cx + dx, cy + dy);
    }}
    colors.forEach((c, i) => grd.addColorStop(i / (colors.length - 1), c));
    ctx.fillStyle = grd;
    ctx.fillRect(x, y, ww, hh);
  }}
  const darken = w.darken ?? 0;
  if (darken > 0) {{
    ctx.fillStyle = `rgba(0,0,0,${{darken / 255}})`;
    ctx.fillRect(x, y, ww, hh);
  }}
  ctx.restore();
}}

function drawArcWidget(ctx, w) {{
  const cx = w.x ?? 240, cy = w.y ?? 240;
  const diam = w.diameter ?? w.w ?? (w.radius ? w.radius * 2 : 200);
  const thick = Math.min(w.thickness ?? w.h ?? 10, diam / 2);
  const r = Math.max(1, (diam - thick) / 2);
  const startDeg = ((w.start_angle ?? 270) % 360 + 360) % 360;
  const sweepDeg = Math.max(1, Math.min(360, w.sweep_angle ?? 360));
  const rounded = w.rounded !== false;
  const ccw = !!w.ccw;
  const opa = (w.opacity ?? 255) / 255;

  let pct = 0;
  switch (w.source) {{
    case 'none': pct = 1; break;
    case 'second': pct = SNAP.second / 60; break;
    case 'minute': pct = (SNAP.minute * 60 + SNAP.second) / 3600; break;
    case 'hour': pct = ((SNAP.hour24 % 12) * 60 + SNAP.minute) / 720; break;
    case 'battery': pct = SNAP.battery / 100; break;
    case 'month': pct = SNAP.month / 12; break;
    case 'day': pct = SNAP.day / 31; break;
    case 'weekday': pct = SNAP.weekday / 6; break;
  }}
  pct = Math.max(0, Math.min(1, pct));

  const sRad = (startDeg * Math.PI) / 180;
  const eRad = ((startDeg + sweepDeg) * Math.PI) / 180;

  ctx.save();
  ctx.globalAlpha = opa;
  ctx.lineWidth = thick;
  ctx.lineCap = rounded ? 'round' : 'butt';

  // Background track
  if (w.bg_color) {{
    ctx.strokeStyle = w.bg_color;
    ctx.beginPath();
    ctx.arc(cx, cy, r, sRad, eRad, false);
    ctx.stroke();
  }}

  // Active indicator
  if (pct > 0) {{
    ctx.strokeStyle = w.color || '#38BDF8';
    ctx.beginPath();
    if (ccw) {{
      const a0 = ((startDeg + sweepDeg - sweepDeg * pct) * Math.PI) / 180;
      ctx.arc(cx, cy, r, eRad, a0, true);
    }} else {{
      const a1 = ((startDeg + sweepDeg * pct) * Math.PI) / 180;
      ctx.arc(cx, cy, r, sRad, a1, false);
    }}
    ctx.stroke();
  }}
  ctx.restore();
}}

function drawStaticWidget(ctx, w) {{
  const align = w.align || 'left';
  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;

  if (w._src_uri && IMG_CACHE.get(w._src_uri)) {{
    const img = IMG_CACHE.get(w._src_uri);
    const dw = w.w > 0 ? w.w : img.naturalWidth;
    const dh = w.h > 0 ? w.h : img.naturalHeight;
    let dx, dy;
    if (w.cx != null || w.cy != null) {{
      dx = (w.cx ?? 240) - dw / 2;
      dy = (w.cy ?? 240) - dh / 2;
    }} else {{
      dx = alignedX(w.x ?? 0, dw, align);
      dy = w.y ?? 0;
    }}
    ctx.drawImage(img, dx, dy, dw, dh);
    ctx.restore();
    return;
  }}

  const shp = w.shape;
  if (shp === 'circle') {{
    const r = w.radius ?? (w.w ? w.w / 2 : 10);
    const cx = w.cx ?? (w.x ?? 240);
    const cy = w.cy ?? (w.y ?? 240);
    ctx.beginPath();
    ctx.arc(cx, cy, r, 0, Math.PI * 2);
    if (w.color) {{ ctx.fillStyle = w.color; ctx.fill(); }}
    if (w.border_color && (w.border_width ?? 2) > 0) {{
      ctx.strokeStyle = w.border_color;
      ctx.lineWidth = w.border_width ?? 2;
      ctx.stroke();
    }}
  }} else if (shp === 'ring') {{
    const diam = w.diameter ?? (w.radius ? w.radius * 2 : 200);
    const thick = w.thickness ?? 4;
    const cx = w.cx ?? (w.x ?? 240);
    const cy = w.cy ?? (w.y ?? 240);
    ctx.beginPath();
    ctx.arc(cx, cy, Math.max(1, (diam - thick) / 2), 0, Math.PI * 2);
    ctx.strokeStyle = w.color || '#FFFFFF';
    ctx.lineWidth = thick;
    ctx.stroke();
  }} else if (shp === 'rect' || shp === 'rounded_rect') {{
    const rw = w.w ?? 160, rh = w.h ?? 40;
    const rx = w.cx != null ? w.cx - rw / 2 : alignedX(w.x ?? 0, rw, align);
    const ry = w.cy != null ? w.cy - rh / 2 : (w.y ?? 0);
    roundRectPath(ctx, rx, ry, rw, rh, shp === 'rounded_rect' ? (w.radius ?? 12) : (w.radius ?? 0));
    if (w.color) {{ ctx.fillStyle = w.color; ctx.fill(); }}
    if (w.border_color && (w.border_width ?? 1) > 0) {{
      ctx.strokeStyle = w.border_color;
      ctx.lineWidth = w.border_width ?? 1;
      ctx.stroke();
    }}
  }} else if (shp === 'ticks') {{
    const cx = w.cx ?? (w.x ?? 240), cy = w.cy ?? (w.y ?? 240);
    const outerR = (w.diameter ?? 436) / 2;
    const count = Math.max(1, w.count ?? 60);
    const majorEvery = w.major_every ?? 5;
    const minLen = w.length ?? 10, majLen = w.major_length ?? 20;
    const minW = w.width ?? 2, majW = w.major_width ?? 4;
    const minCol = w.color || '#64748B', majCol = w.major_color || '#F8FAFC';
    for (let i = 0; i < count; i++) {{
      const isMaj = majorEvery > 0 && (i % majorEvery === 0);
      const ang = (i * 2 * Math.PI) / count - Math.PI / 2;
      const len = isMaj ? majLen : minLen;
      const r0 = outerR - len;
      ctx.strokeStyle = isMaj ? majCol : minCol;
      ctx.lineWidth = isMaj ? majW : minW;
      ctx.lineCap = 'round';
      ctx.beginPath();
      ctx.moveTo(cx + Math.cos(ang) * r0, cy + Math.sin(ang) * r0);
      ctx.lineTo(cx + Math.cos(ang) * outerR, cy + Math.sin(ang) * outerR);
      ctx.stroke();
    }}
  }} else if (shp === 'text') {{
    const sz = w.size ?? 20;
    const fam = w._font_family ? `"${{w._font_family}}", ${{DEF_FONT}}` : DEF_FONT;
    ctx.font = `700 ${{sz}}px ${{fam}}`;
    ctx.fillStyle = w.color || '#FFFFFF';
    ctx.textBaseline = w.cy != null ? 'middle' : 'top';
    ctx.textAlign = w.cx != null ? 'center' : (align === 'center' ? 'center' : align === 'right' ? 'right' : 'left');
    ctx.fillText(String(w.text || ''), w.cx ?? (w.x ?? 240), w.cy ?? (w.y ?? 240));
  }}
  ctx.restore();
}}

function drawDigitsWidget(ctx, w) {{
  const ds = w.source || 'time_hhmm';
  const align = w.align || 'center';
  const gap = w.gap ?? 4;
  const lead = w.leading_zero !== false;
  const mono = !!w.mono;
  let text = '';
  if (ds === 'time_hhmm') text = `${{pad2(SNAP.hour24)}}:${{pad2(SNAP.minute)}}`;
  else if (ds === 'time_hhmmss') text = `${{pad2(SNAP.hour24)}}:${{pad2(SNAP.minute)}}:${{pad2(SNAP.second)}}`;
  else {{
    let val = 0, digs = w.digits || 2;
    if (ds === 'hour') val = SNAP.hour24;
    else if (ds === 'minute') val = SNAP.minute;
    else if (ds === 'second') val = SNAP.second;
    else if (ds === 'month') val = SNAP.month;
    else if (ds === 'day') val = SNAP.day;
    else if (ds === 'year') {{ val = SNAP.year; digs = w.digits || 4; }}
    else if (ds === 'battery') {{ val = SNAP.battery; digs = w.digits || 3; }}
    text = lead ? String(val).padStart(digs, '0') : String(val);
  }}

  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;

  // Sprite-based digits
  if (Array.isArray(w._srcs_uris) && w._srcs_uris.length >= 10) {{
    const imgs = w._srcs_uris.map(u => IMG_CACHE.get(u));
    const maxW = Math.max(...imgs.slice(0, 10).map(i => (i ? i.naturalWidth : 0)));
    const glyphs = [];
    let totalW = 0;
    for (const ch of text) {{
      const idx = ch === ':' ? 10 : parseInt(ch, 10);
      const im = imgs[idx];
      if (!im) continue;
      const cw = (mono && idx < 10 && maxW > 0) ? maxW : im.naturalWidth;
      glyphs.push({{ im, cw }});
      totalW += cw;
    }}
    totalW += Math.max(0, glyphs.length - 1) * gap;
    let curX = alignedX(w.x ?? 240, totalW, align);
    for (const g of glyphs) {{
      const drawX = curX + (g.cw - g.im.naturalWidth) / 2;
      ctx.drawImage(g.im, drawX, w.y ?? 180);
      curX += g.cw + gap;
    }}
    ctx.restore();
    return;
  }}

  // Font-baked digits preview
  const sz = w.size ?? 96;
  const fam = w._font_family ? `"${{w._font_family}}", ${{DEF_FONT}}` : DEF_FONT;
  ctx.font = `700 ${{sz}}px ${{fam}}`;
  ctx.fillStyle = w.color || '#FFFFFF';
  ctx.textBaseline = 'top';
  ctx.textAlign = 'center';

  let maxDigitW = 0;
  for (let d = 0; d < 10; d++) {{
    maxDigitW = Math.max(maxDigitW, ctx.measureText(String(d)).width);
  }}
  const cells = [];
  let totalW = 0;
  for (const ch of text) {{
    const rawW = ctx.measureText(ch).width;
    const cw = (mono && ch !== ':') ? maxDigitW : rawW;
    cells.push({{ ch, cw }});
    totalW += cw;
  }}
  totalW += Math.max(0, cells.length - 1) * gap;
  let curX = alignedX(w.x ?? 240, totalW, align);
  for (const c of cells) {{
    ctx.fillText(c.ch, curX + c.cw / 2, w.y ?? 180);
    curX += c.cw + gap;
  }}
  ctx.restore();
}}

function drawSelectWidget(ctx, w) {{
  const ds = w.source || 'none';
  const list = Array.isArray(w._srcs_uris) ? w._srcs_uris : (Array.isArray(w.labels) ? w.labels : []);
  if (!list.length) return;
  let sel = 0;
  if (ds === 'ampm') {{
    if (!SNAP.use12h && w.hide_in_24h) return;
    sel = SNAP.hour24 < 12 ? 0 : 1;
  }} else if (ds === 'colon_blink') {{
    sel = list.length === 1 ? 0 : 1; // 36s is even -> ON
  }} else if (ds === 'weekday') sel = SNAP.weekday % 7;
  else if (ds === 'month') sel = SNAP.month - 1;
  else if (ds === 'day') sel = (SNAP.day - 1) % list.length;
  else if (ds === 'hour') sel = SNAP.hour24 % list.length;
  else if (ds === 'minute') sel = SNAP.minute % list.length;
  else if (ds === 'second') sel = SNAP.second % list.length;
  else if (ds === 'battery') sel = Math.floor((SNAP.battery * list.length) / 101);
  sel = Math.max(0, Math.min(list.length - 1, sel));

  const align = w.align || 'left';
  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;

  if (Array.isArray(w._srcs_uris)) {{
    const img = IMG_CACHE.get(w._srcs_uris[sel]);
    if (img) {{
      const dw = w.w > 0 ? w.w : img.naturalWidth;
      const dh = w.h > 0 ? w.h : img.naturalHeight;
      ctx.drawImage(img, alignedX(w.x ?? 0, dw, align), w.y ?? 0, dw, dh);
    }}
  }} else {{
    const txt = String(w.labels[sel] ?? '');
    const sz = w.size ?? 18;
    const fam = w._font_family ? `"${{w._font_family}}", ${{DEF_FONT}}` : DEF_FONT;
    ctx.font = `700 ${{sz}}px ${{fam}}`;
    const padX = w.pad_x ?? 10, padY = w.pad_y ?? 5;
    const tw = ctx.measureText(txt).width;
    const bw = w.w > 0 ? w.w : tw + padX * 2;
    const bh = w.h > 0 ? w.h : sz + padY * 2;
    const bx = alignedX(w.x ?? 0, bw, align);
    const by = w.y ?? 0;
    if (w.bg_color) {{
      roundRectPath(ctx, bx, by, bw, bh, w.radius ?? 8);
      ctx.fillStyle = w.bg_color;
      ctx.fill();
    }}
    ctx.fillStyle = w.color || '#FFFFFF';
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center';
    ctx.fillText(txt, bx + bw / 2, by + bh / 2);
  }}
  ctx.restore();
}}

function drawLabelWidget(ctx, w) {{
  const text = formatLabelText(w);
  if (!text) return;
  const sz = w.size ?? w.h ?? 16;
  const align = w.align || 'left';
  const fam = w._font_family ? `"${{w._font_family}}", ${{DEF_FONT}}` : DEF_FONT;
  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;
  ctx.font = `600 ${{sz}}px ${{fam}}`;
  ctx.fillStyle = w.color || '#FFFFFF';
  ctx.textBaseline = 'top';
  ctx.textAlign = align === 'center' ? 'center' : align === 'right' ? 'right' : 'left';
  ctx.fillText(text, w.x ?? 0, w.y ?? 0);
  ctx.restore();
}}

function drawHandWidget(ctx, w, bgCol) {{
  let deg = 0;
  if (w.source === 'hour') deg = (SNAP.hour24 % 12) * 30 + SNAP.minute * 0.5 + SNAP.second / 120;
  else if (w.source === 'minute') deg = SNAP.minute * 6 + (w.smooth ? SNAP.second * 0.1 : 0);
  else if (w.source === 'second') deg = SNAP.second * 6;
  else if (w.source === 'battery') deg = SNAP.battery * 3.6;

  const px = w.x ?? 240, py = w.y ?? 240;
  ctx.save();
  ctx.globalAlpha = (w.opacity ?? 255) / 255;
  ctx.translate(px, py);
  ctx.rotate((deg * Math.PI) / 180);

  if (w._src_uri && IMG_CACHE.get(w._src_uri)) {{
    const img = IMG_CACHE.get(w._src_uri);
    const pivX = w.pivot_x ?? (img.naturalWidth / 2);
    const pivY = w.pivot_y ?? (img.naturalHeight * 0.8);
    ctx.drawImage(img, -pivX, -pivY);
    ctx.restore();
    return;
  }}

  const style = w.style || 'bar';
  const len = w.length ?? 120;
  const tail = w.tail ?? 20;
  const width = w.width ?? 10;
  const tipW = w.tip_width ?? Math.max(2, width * 0.45);
  const rad = w.radius ?? (width / 2);
  const col = w.color || '#FFFFFF';

  ctx.fillStyle = col;
  ctx.strokeStyle = w.border_color || 'transparent';
  ctx.lineWidth = w.border_width ?? (w.border_color ? 1.5 : 0);

  if (style === 'taper') {{
    ctx.beginPath();
    ctx.moveTo(-width / 2, tail);
    ctx.lineTo(-tipW / 2, -len);
    ctx.arc(0, -len, tipW / 2, Math.PI, 0, false);
    ctx.lineTo(width / 2, tail);
    ctx.arc(0, tail, width / 2, 0, Math.PI, false);
    ctx.closePath();
    ctx.fill();
    if (ctx.lineWidth > 0 && w.border_color) ctx.stroke();
  }} else if (style === 'needle') {{
    ctx.beginPath();
    ctx.moveTo(0, -len);
    ctx.lineTo(width / 2, 0);
    ctx.lineTo(width * 0.35, tail);
    ctx.lineTo(-width * 0.35, tail);
    ctx.lineTo(-width / 2, 0);
    ctx.closePath();
    ctx.fill();
    if (ctx.lineWidth > 0 && w.border_color) ctx.stroke();
  }} else if (style === 'lollipop') {{
    const sw = Math.max(2, width);
    roundRectPath(ctx, -sw / 2, -len, sw, len + tail, sw / 2);
    ctx.fill();
    const lr = Math.max(5.5, sw * 2.2);
    const ly = -len * 0.72;
    ctx.beginPath();
    ctx.arc(0, ly, lr, 0, Math.PI * 2);
    ctx.fill();
    ctx.beginPath();
    ctx.arc(0, ly, lr * 0.42, 0, Math.PI * 2);
    ctx.fillStyle = w.bg_color || bgCol || '#0D1117';
    ctx.fill();
  }} else {{
    roundRectPath(ctx, -width / 2, -len, width, len + tail, rad);
    ctx.fill();
    if (ctx.lineWidth > 0 && w.border_color) ctx.stroke();
  }}
  ctx.restore();
}}

function drawPlaceholderCard(ctx, slot) {{
  ctx.fillStyle = '#11161D';
  ctx.fillRect(0, 0, 480, 480);

  if (slot.thumb_uri && IMG_CACHE.get(slot.thumb_uri)) {{
    ctx.drawImage(IMG_CACHE.get(slot.thumb_uri), 0, 0, 480, 480);
    return;
  }}

  // Subtle geometric dial reticle
  ctx.strokeStyle = '#24303F';
  ctx.lineWidth = 2;
  ctx.beginPath();
  ctx.arc(240, 224, 152, 0, Math.PI * 2);
  ctx.stroke();

  roundRectPath(ctx, 134, 114, 212, 34, 17);
  ctx.fillStyle = '#1C2633';
  ctx.fill();
  ctx.strokeStyle = '#364659';
  ctx.lineWidth = 1;
  ctx.stroke();

  ctx.textAlign = 'center';
  ctx.textBaseline = 'middle';
  ctx.font = `700 13px Consolas, monospace`;
  ctx.fillStyle = '#7DD3FC';
  ctx.fillText(`SLOT ${{slot.slot}} · ${{slot.hex_id}} · ${{slot.mode.toUpperCase()}}`, 240, 131);

  ctx.font = `700 32px ${{DEF_FONT}}`;
  ctx.fillStyle = '#F1F5F9';
  ctx.fillText(slot.name || `Slot ${{slot.slot}}`, 240, 220);

  ctx.font = `500 16px ${{DEF_FONT}}`;
  ctx.fillStyle = '#94A3B8';
  const sub = slot.mode === 'file'
    ? (slot.file_info || 'Precompiled binary watchface')
    : (slot.fallback ? 'Preserved factory CLPK slot (default)' : 'Preserved factory CLPK slot');
  ctx.fillText(sub, 240, 266);

  ctx.font = `500 13px Consolas, monospace`;
  ctx.fillStyle = '#64748B';
  ctx.fillText('Compiled & simulated natively in HubThemeStudio.exe', 240, 412);
}}

window.renderSlot = async function(slotIdx) {{
  const slot = SLOTS[slotIdx];
  const canvas = document.getElementById('c');
  const ctx = canvas.getContext('2d');
  ctx.clearRect(0, 0, 480, 480);

  if (slot.mode === 'html_round' && slot.html_round_b64) {{
    const img = await loadImage('data:image/png;base64,' + slot.html_round_b64);
    if (img) {{
      ctx.drawImage(img, 0, 0, 480, 480);
      return 1;
    }}
  }}

  if (slot.mode !== 'wfce') {{
    drawPlaceholderCard(ctx, slot);
    return 1;
  }}

  ctx.fillStyle = slot.bg_color || '#000000';
  ctx.fillRect(0, 0, 480, 480);

  for (const w of (slot.widgets || [])) {{
    switch (w.type) {{
      case 'bg_image': drawBgWidget(ctx, w); break;
      case 'arc_progress': drawArcWidget(ctx, w); break;
      case 'static_image': drawStaticWidget(ctx, w); break;
      case 'img_digits': drawDigitsWidget(ctx, w); break;
      case 'img_select': drawSelectWidget(ctx, w); break;
      case 'text_label': drawLabelWidget(ctx, w); break;
      case 'analog_hand': drawHandWidget(ctx, w, slot.bg_color); break;
    }}
  }}
  return 1;
}};

window.__readyPromise = preloadAll();
</script>
</body>
</html>
"""


def _render_watchfaces_contact_sheet(
    session: _HeadlessCDPSession,
    *,
    clock_faces_info: dict[str, Any],
    theme_root: Path,
    web_dir: Path,
    html_round_b64: str | None,
    title: str,
    slug: str,
    out_clocks_preview: Path,
) -> str:
    """Render all 4 watchface slots at 10:10:36 and stitch preview_4clocks.png (2x2)."""
    slots, font_faces = _prepare_watchface_preview_payload(
        clock_faces_info,
        theme_root=theme_root,
        web_dir=web_dir,
        html_round_b64=html_round_b64,
    )
    renderer_html = _build_wfce_renderer_html(slots, font_faces)
    tmp_dir = session._profile_dir or Path(tempfile.gettempdir())
    renderer_file = tmp_dir / f"wfce_preview_{os.getpid()}.html"
    renderer_file.write_text(renderer_html, encoding="utf-8")

    clock_tiles: list[tuple[str, str]] = []
    try:
        session.set_viewport(480, 480)
        session.navigate(renderer_file.resolve().as_uri())
        session.eval_js("window.__readyPromise")
        session.wait_settled()

        for slot_idx, slot in enumerate(slots):
            session.eval_js(f"window.renderSlot({slot_idx})")
            session.wait_settled()
            b64_png = session.screenshot_b64(480, 480)
            clock_tiles.append((slot["label"], b64_png))
    finally:
        renderer_file.unlink(missing_ok=True)

    _stitch_contact_sheet(
        session,
        clock_tiles,
        title=f"BEAST HUB V6.2 · {title} · 4 Watchfaces",
        subtitle=f"slug={slug} · 4-slot 480×480 preview @ 10:10:36 (Wed 2026-02-14, 85% BAT)",
        cols=2,
        rows=2,
        out_path=out_clocks_preview,
    )
    return str(out_clocks_preview)


def _discover_muyu_preview_manifest(
    muyu_info: dict[str, str] | None,
    *,
    theme_root: Path,
    web_dir: Path,
) -> dict[str, Any] | None:
    """Resolve explicit or convention local muyu image URIs for headless preview."""
    payload: dict[str, Any] = {}
    if muyu_info:
        for key in MUYU_MANIFEST_KEYS:
            raw_path = muyu_info.get(key)
            if raw_path:
                p = Path(raw_path).resolve()
                if p.is_file():
                    payload[key] = p.as_uri()
        if any(k in payload for k in ("rest", "swing", "hit")):
            payload["_explicit"] = True
            return payload

    for frame in ("rest", "swing", "hit"):
        if frame in payload:
            continue
        for anchor in (web_dir, theme_root):
            for ext in (".png", ".svg"):
                cand = (anchor / "assets" / "muyu" / f"{frame}{ext}").resolve()
                if cand.is_file() and _is_within(cand, theme_root):
                    payload[frame] = cand.as_uri()
                    break
            if frame in payload:
                break

    if not any(k in payload for k in ("rest", "swing", "hit")):
        for frame in ("rest", "swing", "hit"):
            cand = (web_dir / "assets" / "muyu" / "white" / f"{frame}.png").resolve()
            if cand.is_file() and _is_within(cand, theme_root):
                payload[frame] = cand.as_uri()

    return payload or None


def run_browser_checks(
    index_html: Path,
    *,
    theme_root: Path,
    web_dir: Path,
    title: str,
    slug: str,
    out_preview: Path,
    out_knob_muyu_preview: Path | None = None,
    muyu_info: dict[str, str] | None = None,
    clock_faces_info: dict[str, Any] | None = None,
    out_clocks_preview: Path | None = None,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    page_results: dict[str, Any] = {}
    knob_muyu_results: dict[str, Any] = {}

    browser_exe = find_headless_browser()
    if browser_exe is None:
        errors.append(
            "No local Chrome, Chromium, or Microsoft Edge browser found. "
            "Install Chrome/Edge, set BEAST_CHROME_EXE, or pass --no-browser for static-only CI checks."
        )
        return {
            "errors": errors,
            "warnings": warnings,
            "pages": page_results,
            "knob_muyu_pages": knob_muyu_results,
            "preview_path": None,
            "knob_muyu_preview_path": None,
            "clocks_preview_path": None,
        }

    captured_tiles: list[tuple[str, str]] = []
    knob_muyu_tiles: list[tuple[str, str]] = []
    preview_saved: str | None = None
    knob_muyu_preview_saved: str | None = None
    clocks_preview_saved: str | None = None
    html_round_b64: str | None = None
    muyu_preview_manifest = _discover_muyu_preview_manifest(
        muyu_info, theme_root=theme_root, web_dir=web_dir
    )

    needs_html_round = bool(
        clock_faces_info
        and any(f.get("mode") == "html_round" for f in (clock_faces_info.get("faces") or []))
    )

    try:
        with _HeadlessCDPSession(browser_exe) as session:
            session.set_viewport(480, 480)
            session.navigate(index_html.resolve().as_uri() + "?view=screen")
            time.sleep(0.25)
            session.wait_settled()

            init_errors = session.drain_runtime_errors()
            for err in init_errors:
                errors.append(f"[initial load] {err}")

            for page_key, page_label, page_state, required_selectors in PREVIEW_PAGES:
                assign = "".join(
                    f"state[{json.dumps(k)}]={json.dumps(v)};" for k, v in page_state.items()
                )
                switch_js = (
                    "(() => {"
                    "state.history = [];"
                    f"{assign}"
                    "render();"
                    "if (typeof endKeyboardEntry === 'function') endKeyboardEntry();"
                    "return 1;"
                    "})()"
                )
                try:
                    session.eval_js(switch_js)
                    session.wait_settled()
                except Exception as exc:
                    errors.append(f"[{page_key}] Failed to render state: {exc}")
                    page_results[page_key] = {"ok": False, "error": str(exc)}
                    continue

                rt_errors = session.drain_runtime_errors()
                for err in rt_errors:
                    errors.append(f"[{page_key}] {err}")

                probe_js = (
                    f"((sels) => {{"
                    "const missing = [], collapsed = [];"
                    "for (const s of sels) {"
                    "  const el = document.querySelector(s);"
                    "  if (!el) { missing.push(s); continue; }"
                    "  const r = el.getBoundingClientRect();"
                    "  if (r.width <= 0 || r.height <= 0) collapsed.push(s);"
                    "}"
                    "return {"
                    "  missing, collapsed,"
                    "  navCount: document.querySelectorAll('.nav button[data-nav]').length,"
                    "  tileCount: document.querySelectorAll('.app-tile[data-go]').length,"
                    "  settingCount: document.querySelectorAll('.setting-row').length"
                    "};"
                    f"}})({json.dumps(list(required_selectors))})"
                )
                probe = session.eval_js(probe_js) or {}
                missing = probe.get("missing") or []
                collapsed = probe.get("collapsed") or []
                for sel in missing:
                    errors.append(f"[{page_key}] Missing required DOM selector: {sel}")
                for sel in collapsed:
                    errors.append(f"[{page_key}] Required DOM selector has zero size: {sel}")

                if page_key == "apps" and int(probe.get("tileCount", 0)) < 9:
                    errors.append(
                        f"[apps] Expected at least 9 .app-tile[data-go] items on page 1, found {probe.get('tileCount', 0)}."
                    )
                if page_key == "settings" and int(probe.get("settingCount", 0)) < 2:
                    errors.append(
                        f"[settings] Expected at least 2 .setting-row items, found {probe.get('settingCount', 0)}."
                    )

                b64_png = session.screenshot_b64(480, 480)
                captured_tiles.append((page_label, b64_png))
                page_results[page_key] = {
                    "ok": (not rt_errors and not missing and not collapsed),
                    "missing_selectors": missing,
                    "collapsed_selectors": collapsed,
                    "runtime_errors": rt_errors,
                }

            # Capture 2x2 Volume Knob + Custom Keys (3x3) + Muyu (Rest / Hit) preview in the same CDP session
            if out_knob_muyu_preview is not None:
                # Tile 1: 01 · KNOB
                try:
                    session.eval_js(
                        "(() => {"
                        "state.history = [];"
                        "state.page = 'knob'; state.section = 'apps'; state.mode = 'docked';"
                        "render();"
                        "if (typeof endKeyboardEntry === 'function') endKeyboardEntry();"
                        "return 1;"
                        "})()"
                    )
                    session.wait_settled()
                    knob_rt_errors = session.drain_runtime_errors()
                    for err in knob_rt_errors:
                        errors.append(f"[knob] {err}")
                    knob_probe = session.eval_js(
                        "((sels) => {"
                        "const missing = [], collapsed = [];"
                        "for (const s of sels) {"
                        "  const el = document.querySelector(s);"
                        "  if (!el) { missing.push(s); continue; }"
                        "  const r = el.getBoundingClientRect();"
                        "  if (r.width <= 0 || r.height <= 0) collapsed.push(s);"
                        "}"
                        "return { missing, collapsed };"
                        "})(['#live', '.u463', '.u463-dial', '.u463-cap', '.u463-ind'])"
                    ) or {}
                    k_missing = knob_probe.get("missing") or []
                    k_collapsed = knob_probe.get("collapsed") or []
                    for sel in k_missing:
                        errors.append(f"[knob] Missing required DOM selector: {sel}")
                    for sel in k_collapsed:
                        errors.append(f"[knob] Required DOM selector has zero size: {sel}")
                    knob_muyu_tiles.append(("01 · KNOB", session.screenshot_b64(480, 480)))
                    knob_muyu_results["knob"] = {
                        "ok": (not knob_rt_errors and not k_missing and not k_collapsed),
                        "missing_selectors": k_missing,
                        "collapsed_selectors": k_collapsed,
                        "runtime_errors": knob_rt_errors,
                    }
                except Exception as exc:
                    errors.append(f"[knob] Failed to render state: {exc}")
                    knob_muyu_results["knob"] = {"ok": False, "error": str(exc)}

                # Tile 2: 02 · CUSTOM KEYS (3x3)
                try:
                    session.eval_js(
                        "(() => {"
                        "state.history = [];"
                        "state.page = 'keys'; state.section = 'apps'; state.mode = 'docked';"
                        "render();"
                        "if (typeof endKeyboardEntry === 'function') endKeyboardEntry();"
                        "return 1;"
                        "})()"
                    )
                    session.wait_settled()
                    keys_rt_errors = session.drain_runtime_errors()
                    for err in keys_rt_errors:
                        errors.append(f"[keys] {err}")
                    keys_probe = session.eval_js(
                        "((sels) => {"
                        "const missing = [], collapsed = [];"
                        "for (const s of sels) {"
                        "  const el = document.querySelector(s);"
                        "  if (!el) { missing.push(s); continue; }"
                        "  const r = el.getBoundingClientRect();"
                        "  if (r.width <= 0 || r.height <= 0) collapsed.push(s);"
                        "}"
                        "return {"
                        "  missing, collapsed,"
                        "  keyCount: document.querySelectorAll('#live .custom-key-grid .virtual-key, #live .virtual-key').length"
                        "};"
                        "})(['#live', '.expansion-page', '.custom-key-grid', '.virtual-key'])"
                    ) or {}
                    ky_missing = keys_probe.get("missing") or []
                    ky_collapsed = keys_probe.get("collapsed") or []
                    ky_count = int(keys_probe.get("keyCount", 0))
                    for sel in ky_missing:
                        errors.append(f"[keys] Missing required DOM selector: {sel}")
                    for sel in ky_collapsed:
                        errors.append(f"[keys] Required DOM selector has zero size: {sel}")
                    if ky_count < 9:
                        errors.append(f"[keys] Expected 9 .virtual-key buttons inside .custom-key-grid, found {ky_count}.")
                    knob_muyu_tiles.append(("02 · CUSTOM KEYS (3×3)", session.screenshot_b64(480, 480)))
                    knob_muyu_results["keys"] = {
                        "ok": (not keys_rt_errors and not ky_missing and not ky_collapsed and ky_count >= 9),
                        "key_count": ky_count,
                        "missing_selectors": ky_missing,
                        "collapsed_selectors": ky_collapsed,
                        "runtime_errors": keys_rt_errors,
                    }
                except Exception as exc:
                    errors.append(f"[keys] Failed to render state: {exc}")
                    knob_muyu_results["keys"] = {"ok": False, "error": str(exc)}

                # Tile 3 & 4: 03 · MUYU (REST) and 04 · MUYU (HIT)
                try:
                    manifest_js = json.dumps(muyu_preview_manifest)
                    session.eval_js(
                        "(() => {"
                        "window.__BEAST_MUYU_NO_DISK_ASSETS__ = true;"
                        f"window.__BEAST_MUYU_MANIFEST__ = {manifest_js};"
                        "state.history = [];"
                        "state.page = 'muyu'; state.section = 'apps'; state.mode = 'docked';"
                        "render();"
                        "if (typeof endKeyboardEntry === 'function') endKeyboardEntry();"
                        "const frames = document.querySelectorAll('#live .muyu-frames > *');"
                        "frames.forEach((el, i) => {"
                        "  el.getAnimations().forEach(a => a.cancel());"
                        "  el.style.opacity = (i === 0) ? '1' : '0';"
                        "});"
                        "const imgs = [...document.querySelectorAll('#live .muyu-frames img')];"
                        "return Promise.all(imgs.map(img => img.complete ? 1 : new Promise(r => {"
                        "  img.addEventListener('load', () => r(1), { once: true });"
                        "  img.addEventListener('error', () => r(1), { once: true });"
                        "}))).then(() => frames.length);"
                        "})()"
                    )
                    session.wait_settled()
                    muyu_rt_errors = session.drain_runtime_errors()
                    for err in muyu_rt_errors:
                        errors.append(f"[muyu] {err}")
                    muyu_probe = session.eval_js(
                        "((sels) => {"
                        "const missing = [], collapsed = [];"
                        "for (const s of sels) {"
                        "  const el = document.querySelector(s);"
                        "  if (!el) { missing.push(s); continue; }"
                        "  const r = el.getBoundingClientRect();"
                        "  if (r.width <= 0 || r.height <= 0) collapsed.push(s);"
                        "}"
                        "return {"
                        "  missing, collapsed,"
                        "  frameCount: document.querySelectorAll('#live .muyu-frames > *').length"
                        "};"
                        "})(['#live', '.muyu-page', '.muyu-character', '.muyu-frames'])"
                    ) or {}
                    m_missing = muyu_probe.get("missing") or []
                    m_collapsed = muyu_probe.get("collapsed") or []
                    for sel in m_missing:
                        errors.append(f"[muyu] Missing required DOM selector: {sel}")
                    for sel in m_collapsed:
                        errors.append(f"[muyu] Required DOM selector has zero size: {sel}")
                    if int(muyu_probe.get("frameCount", 0)) < 3:
                        errors.append(
                            f"[muyu] Expected 3 frame layers inside .muyu-frames, found {muyu_probe.get('frameCount', 0)}."
                        )
                    knob_muyu_tiles.append(("03 · MUYU (REST)", session.screenshot_b64(480, 480)))

                    # Tile 4: force frame index 2 (hit) visible with opacity:1, all others opacity:0
                    session.eval_js(
                        "(() => {"
                        "const frames = document.querySelectorAll('#live .muyu-frames > *');"
                        "frames.forEach((el, i) => {"
                        "  el.getAnimations().forEach(a => a.cancel());"
                        "  el.style.opacity = (i === 2) ? '1' : '0';"
                        "});"
                        "return frames.length;"
                        "})()"
                    )
                    session.wait_settled()
                    muyu_hit_errors = session.drain_runtime_errors()
                    for err in muyu_hit_errors:
                        errors.append(f"[muyu-hit] {err}")
                    knob_muyu_tiles.append(("04 · MUYU (HIT)", session.screenshot_b64(480, 480)))

                    knob_muyu_results["muyu"] = {
                        "ok": (
                            not muyu_rt_errors
                            and not muyu_hit_errors
                            and not m_missing
                            and not m_collapsed
                            and int(muyu_probe.get("frameCount", 0)) >= 3
                        ),
                        "frame_count": int(muyu_probe.get("frameCount", 0)),
                        "missing_selectors": m_missing,
                        "collapsed_selectors": m_collapsed,
                        "runtime_errors": muyu_rt_errors + muyu_hit_errors,
                    }
                except Exception as exc:
                    errors.append(f"[muyu] Failed to render state: {exc}")
                    knob_muyu_results["muyu"] = {"ok": False, "error": str(exc)}

            # Optional live capture of .clock-art.round at 10:10:36 when a face uses mode='html_round'
            if needs_html_round:
                try:
                    session.eval_js(
                        "(() => {"
                        "state.history = []; state.page = 'clock'; state.section = 'apps'; state.mode = 'docked';"
                        "render();"
                        "if (typeof HubClock !== 'undefined') {"
                        "  HubClock.choose('round');"
                        "  const root = document.querySelector('#live .hub-clock');"
                        "  if (root) {"
                        "    HubClock.update(root, new Date(2026, 1, 14, 10, 10, 36));"
                        "    root.querySelectorAll('.hand').forEach(el => el.getAnimations().forEach(a => a.cancel()));"
                        "    const angles = [305.3, 63.6, 216.0];"
                        "    root.querySelectorAll('.hand').forEach((el, i) => el.style.transform = 'rotate(' + angles[i] + 'deg)');"
                        "  }"
                        "}"
                        "return 1;"
                        "})()"
                    )
                    session.wait_settled()
                    html_round_b64 = session.screenshot_b64(480, 480)
                except Exception as exc:
                    warnings.append(f"[html_round] Could not capture live .clock-art.round: {exc}")

            if len(captured_tiles) == len(PREVIEW_PAGES):
                _stitch_contact_sheet(
                    session,
                    captured_tiles,
                    title=f"BEAST HUB V6.2 · {title}",
                    subtitle=f"slug={slug} · 6-page 480×480 preview",
                    cols=3,
                    rows=2,
                    out_path=out_preview,
                )
                preview_saved = str(out_preview)

            if len(knob_muyu_tiles) == 4 and out_knob_muyu_preview is not None:
                _stitch_contact_sheet(
                    session,
                    knob_muyu_tiles,
                    title=f"BEAST HUB V6.2 · {title} · Knob, Keys & Muyu",
                    subtitle=f"slug={slug} · 2×2 480×480 preview (Knob / Custom Keys / Muyu Rest & Hit)",
                    cols=2,
                    rows=2,
                    out_path=out_knob_muyu_preview,
                )
                knob_muyu_preview_saved = str(out_knob_muyu_preview)

            if clock_faces_info is not None and out_clocks_preview is not None:
                clocks_preview_saved = _render_watchfaces_contact_sheet(
                    session,
                    clock_faces_info=clock_faces_info,
                    theme_root=theme_root,
                    web_dir=web_dir,
                    html_round_b64=html_round_b64,
                    title=title,
                    slug=slug,
                    out_clocks_preview=out_clocks_preview,
                )
    except Exception as exc:
        errors.append(f"Browser verification failed: {exc}")
        preview_saved = None
        knob_muyu_preview_saved = None
        clocks_preview_saved = None

    return {
        "errors": errors,
        "warnings": warnings,
        "pages": page_results,
        "knob_muyu_pages": knob_muyu_results,
        "browser": str(browser_exe),
        "preview_path": preview_saved,
        "knob_muyu_preview_path": knob_muyu_preview_saved,
        "clocks_preview_path": clocks_preview_saved,
    }


# ============================================================================
# CLI Entrypoint
# ============================================================================

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lint a WLKB BEAST 80 HUB (V6.2) theme + clock_faces.json and render 6-page & 4-clock previews.",
    )
    parser.add_argument(
        "theme_dir",
        help="Path to a Format-A theme directory (BEAST-HUB-V6.2-<slug>/), theme.json, or BEAST-HUB-V6.2/.",
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="Run static checks only (no browser launch; ideal for headless CI).",
    )
    parser.add_argument(
        "--out-preview",
        default="",
        help="Output path for the stitched 6-page UI PNG (default: <theme_dir>/preview/preview_6pages.png).",
    )
    parser.add_argument(
        "--out-knob-muyu-preview",
        default="",
        help="Output path for the stitched 3-tile Knob & Muyu PNG (default: <theme_dir>/preview/preview_knob_muyu.png).",
    )
    parser.add_argument(
        "--out-clocks-preview",
        default="",
        help="Output path for the stitched 4-watchface PNG (default: <theme_dir>/preview/preview_4clocks.png).",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Print a machine-readable JSON report to stdout.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    input_path = Path(args.theme_dir)

    static_res = run_static_checks(input_path)
    errors: list[str] = list(static_res["errors"])
    warnings: list[str] = list(static_res["warnings"])
    info: dict[str, Any] = dict(static_res["info"])

    browser_res: dict[str, Any] | None = None
    index_html_str = info.get("index_html")
    cf_info = info.get("clock_faces")
    muyu_info = info.get("muyu")
    if not args.no_browser and index_html_str:
        theme_root = Path(info["theme_root"])
        web_dir = Path(info["web_dir"])
        default_preview = theme_root / "preview" / "preview_6pages.png"
        out_preview = Path(args.out_preview).resolve() if args.out_preview else default_preview
        default_knob_muyu = theme_root / "preview" / "preview_knob_muyu.png"
        out_knob_muyu = (
            Path(args.out_knob_muyu_preview).resolve()
            if args.out_knob_muyu_preview
            else default_knob_muyu
        )
        default_clocks = theme_root / "preview" / "preview_4clocks.png"
        out_clocks = Path(args.out_clocks_preview).resolve() if args.out_clocks_preview else default_clocks
        browser_res = run_browser_checks(
            Path(index_html_str),
            theme_root=theme_root,
            web_dir=web_dir,
            title=str(info.get("name") or info.get("slug") or "Theme"),
            slug=str(info.get("slug") or "custom"),
            out_preview=out_preview,
            out_knob_muyu_preview=out_knob_muyu,
            muyu_info=muyu_info if isinstance(muyu_info, dict) else None,
            clock_faces_info=cf_info,
            out_clocks_preview=out_clocks if cf_info is not None else None,
        )
        errors.extend(browser_res["errors"])
        warnings.extend(browser_res["warnings"])

    cf_report: dict[str, Any] | None = None
    if isinstance(cf_info, dict):
        cf_report = {
            "path": cf_info["path"],
            "schema": cf_info["schema"],
            "faces_count": cf_info["faces_count"],
            "faces": cf_info["faces"],
        }

    passed = len(errors) == 0
    report: dict[str, Any] = {
        "status": "pass" if passed else "fail",
        "mode": "static-only" if args.no_browser else "full",
        "slug": info.get("slug"),
        "name": info.get("name"),
        "theme_root": info.get("theme_root"),
        "index_html": info.get("index_html"),
        "assets": info.get("assets", {"count": 0, "total_bytes": 0}),
        "muyu": muyu_info if isinstance(muyu_info, dict) else None,
        "clock_faces": cf_report,
        "errors": errors,
        "warnings": warnings,
        "pages": (browser_res or {}).get("pages", {}),
        "knob_muyu_pages": (browser_res or {}).get("knob_muyu_pages", {}),
        "preview_path": (browser_res or {}).get("preview_path"),
        "knob_muyu_preview_path": (browser_res or {}).get("knob_muyu_preview_path"),
        "clocks_preview_path": (browser_res or {}).get("clocks_preview_path"),
    }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        status_tag = "PASS" if passed else "FAIL"
        print(f"[{status_tag}] WLKB BEAST 80 HUB V6.2 Theme Lint ({report['mode']})")
        if report.get("slug"):
            print(f"  Theme      : {report.get('name') or report['slug']} (slug={report['slug']})")
        if report.get("index_html"):
            print(f"  Entry      : {report['index_html']}")
        ac = report["assets"]["count"]
        ab = report["assets"]["total_bytes"]
        print(f"  Assets     : {ac} file(s), {ab / 1024:.1f} KiB")
        if isinstance(muyu_info, dict) and muyu_info:
            print(f"  Muyu Files : {', '.join(sorted(muyu_info.keys()))}")
        if cf_report is not None:
            face_desc = ", ".join(
                f"s{f['slot']}:{f['mode']}" for f in cf_report["faces"]
            )
            print(f"  Watchfaces : {cf_report['faces_count']} slot(s) ({face_desc}) [{cf_report['path']}]")
        if report.get("preview_path"):
            print(f"  UI Preview : {report['preview_path']}")
        if report.get("knob_muyu_preview_path"):
            print(f"  Knob/Muyu  : {report['knob_muyu_preview_path']}")
        if report.get("clocks_preview_path"):
            print(f"  Clk Preview: {report['clocks_preview_path']}")
        if browser_res and browser_res.get("pages"):
            ok_pages = [k for k, v in browser_res["pages"].items() if v.get("ok")]
            print(f"  Pages      : {len(ok_pages)}/{len(PREVIEW_PAGES)} verified ({', '.join(ok_pages)})")
        if warnings:
            print(f"\nWarnings ({len(warnings)}):")
            for w in warnings:
                print(f"  - {w}")
        if errors:
            print(f"\nErrors ({len(errors)}):")
            for e in errors:
                print(f"  - {e}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
