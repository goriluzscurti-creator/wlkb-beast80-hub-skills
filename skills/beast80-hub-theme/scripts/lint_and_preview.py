#!/usr/bin/env python3
"""Validate a WLKB BEAST 80 HUB (V6.2) theme and render a 6-page visual preview.

Static checks (zero external dependencies; runs in CI with --no-browser):
  - Validates theme.json schema, slug format, entry path, font paths, and hints enums
  - Validates index.html required hooks (data-look, #live, skin/*, app.js)
  - Rejects external http:// or https:// network URLs in index.html and skin/*
  - Verifies local url(...) and assets/... references exist on disk
  - Checks assets/ file sizes against single-asset (500 KiB) and total (2 MiB) budgets

Browser checks (default when --no-browser is omitted; uses local Chrome/Edge via stdlib CDP):
  - Loads ?view=screen at 480x480 across all 6 core states:
    home, keyboard, media, apps, lighting (tab 1), settings
  - Fails on any uncaught JS exception, console error, or missing required DOM selector
  - Stitches a labeled 2x3 contact sheet (preview/preview_6pages.png) at 1:1 native pixels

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


def _check_external_urls(path: Path, clean_text: str, rel_label: str, errors: list[str]) -> None:
    for m in re.finditer(r"https?://[^\s'\"`<>)\]]+", clean_text, re.I):
        url = m.group(0).rstrip(".,;:")
        if any(url.lower().startswith(ns.lower()) for ns in ALLOWED_XML_NS_PREFIXES):
            continue
        errors.append(f"{rel_label}: External URL is forbidden (offline packing required): {url}")

    # Also catch protocol-relative remote URLs like href="//fonts.googleapis.com/..." or url("//cdn...")
    for m in re.finditer(r"""(?:src|href)\s*=\s*['"](//[^'"]+)['"]|url\(\s*['"]?(//[^)'"]+)['"]?\s*\)""", clean_text, re.I):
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

    # 2. Validate index.html structure & required V6.2 / skin includes
    html_raw = index_html.read_text(encoding="utf-8", errors="replace")
    html_clean = _strip_html_comments(html_raw)

    m_look = re.search(r'\bdata-look\s*=\s*["\']([^"\']+)["\']', html_clean, re.I)
    if not m_look:
        errors.append("index.html: Missing data-look=\"<slug>\" attribute on <html>.")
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

    # 3. Scan index.html + skin/*.css + skin/*.js for external URLs and broken local references
    rel_html = str(index_html.relative_to(theme_root)).replace("\\", "/")
    _check_external_urls(index_html, html_clean, rel_html, errors)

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
            _check_external_urls(css_path, css_clean, rel_css, errors)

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
            _check_external_urls(js_path, js_clean, rel_js, errors)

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

    # 4. Asset size budget checks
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
        self.eval_js("document.fonts.ready.then(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(1)))))")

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
    slug: str,
    out_path: Path,
) -> None:
    """Render a crisp labeled 2x3 contact sheet at exact 1:1 native 480x480 tile pixels via CDP."""
    pad = 16
    tile_w = 480
    tile_h = 480
    label_h = 30
    header_h = 44
    cols = 3
    rows = 2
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
        "font-weight:700;letter-spacing:0.8px;color:#c9d1d9;border-bottom:1px solid #30363d;}"
        ".card img{display:block;width:480px;height:480px;image-rendering:pixelated;}"
        "</style></head><body>"
        f'<div class="hdr"><strong>BEAST HUB V6.2 · {html.escape(title)}</strong>'
        f"<span>slug={html.escape(slug)} · 6-page 480×480 preview</span></div>"
        f'<div class="grid">{"".join(cards_html)}</div>'
        "</body></html>"
    )

    tmp_dir = session._profile_dir or Path(tempfile.gettempdir())
    sheet_file = tmp_dir / f"sheet_{os.getpid()}.html"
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


def run_browser_checks(
    index_html: Path,
    *,
    title: str,
    slug: str,
    out_preview: Path,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    page_results: dict[str, Any] = {}

    browser_exe = find_headless_browser()
    if browser_exe is None:
        errors.append(
            "No local Chrome, Chromium, or Microsoft Edge browser found. "
            "Install Chrome/Edge, set BEAST_CHROME_EXE, or pass --no-browser for static-only CI checks."
        )
        return {"errors": errors, "warnings": warnings, "pages": page_results, "preview_path": None}

    captured_tiles: list[tuple[str, str]] = []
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

            preview_saved: str | None = None
            if len(captured_tiles) == len(PREVIEW_PAGES):
                _stitch_contact_sheet(
                    session,
                    captured_tiles,
                    title=title,
                    slug=slug,
                    out_path=out_preview,
                )
                preview_saved = str(out_preview)
    except Exception as exc:
        errors.append(f"Browser verification failed: {exc}")
        preview_saved = None

    return {
        "errors": errors,
        "warnings": warnings,
        "pages": page_results,
        "browser": str(browser_exe),
        "preview_path": preview_saved,
    }


# ============================================================================
# CLI Entrypoint
# ============================================================================

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Lint a WLKB BEAST 80 HUB (V6.2) theme and render a 6-page 480x480 preview sheet.",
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
        help="Output path for the stitched 6-page PNG (default: <theme_dir>/preview/preview_6pages.png).",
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
    if not args.no_browser and index_html_str:
        theme_root = Path(info["theme_root"])
        default_preview = theme_root / "preview" / "preview_6pages.png"
        out_preview = Path(args.out_preview).resolve() if args.out_preview else default_preview
        browser_res = run_browser_checks(
            Path(index_html_str),
            title=str(info.get("name") or info.get("slug") or "Theme"),
            slug=str(info.get("slug") or "custom"),
            out_preview=out_preview,
        )
        errors.extend(browser_res["errors"])
        warnings.extend(browser_res["warnings"])

    passed = len(errors) == 0
    report: dict[str, Any] = {
        "status": "pass" if passed else "fail",
        "mode": "static-only" if args.no_browser else "full",
        "slug": info.get("slug"),
        "name": info.get("name"),
        "theme_root": info.get("theme_root"),
        "index_html": info.get("index_html"),
        "assets": info.get("assets", {"count": 0, "total_bytes": 0}),
        "errors": errors,
        "warnings": warnings,
        "pages": (browser_res or {}).get("pages", {}),
        "preview_path": (browser_res or {}).get("preview_path"),
    }

    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        status_tag = "PASS" if passed else "FAIL"
        print(f"[{status_tag}] WLKB BEAST 80 HUB V6.2 Theme Lint ({report['mode']})")
        if report.get("slug"):
            print(f"  Theme   : {report.get('name') or report['slug']} (slug={report['slug']})")
        if report.get("index_html"):
            print(f"  Entry   : {report['index_html']}")
        ac = report["assets"]["count"]
        ab = report["assets"]["total_bytes"]
        print(f"  Assets  : {ac} file(s), {ab / 1024:.1f} KiB")
        if report.get("preview_path"):
            print(f"  Preview : {report['preview_path']}")
        if browser_res and browser_res.get("pages"):
            ok_pages = [k for k, v in browser_res["pages"].items() if v.get("ok")]
            print(f"  Pages   : {len(ok_pages)}/{len(PREVIEW_PAGES)} verified ({', '.join(ok_pages)})")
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
