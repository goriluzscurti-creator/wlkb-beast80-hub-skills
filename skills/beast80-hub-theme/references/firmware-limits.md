# Firmware Binary Limits, Memory Budgets & RGB565 Tradeoffs

Every `.theme` package compiled by `HubThemeBuilder.exe` targets the WLKB BEAST 80 HUB STM32/LVGL v9.2.2 firmware (`THPK` v1 format, magic `0x4B504854`). Understanding these hard gates ensures your HTML/CSS theme compiles cleanly for **both** `480x480` and `540x540` displays without automatic asset downgrades.

---

## 1. Hard Dual Hardware Gates

| Gate | Hard Limit | Alignment / Enforcement |
| :--- | :--- | :--- |
| **External Flash Slot (Slot A / B)** | **2.25 MiB** (`2,359,296 B` / `0x00240000`) | 4-byte aligned total file; dual IEEE 802.3 CRC32 (`header_crc32` + `payload_crc32`) |
| **SDRAM Two-Segment Arena** | **1,408 KiB** (`1,441,792 B` / `0x00160000`) | 64-byte aligned per decoded LZ4 asset; `shell_resident + max(page_transient) <= 1,408 KiB` |

Both gates are verified strictly on every build (`validate_theme_pack` with both C `lz4.block` and pure-Python LZ4 cross-checking).

---

## 2. Binary Package Architecture (`THPK` v1)

All structs are little-endian with 4-byte natural alignment and zero padding holes:

| Region | Size | Purpose |
| :--- | :--- | :--- |
| `HubThemeHeader` | **96 B** | Magic `"THPK"`, `schema_version=1`, `target_res` (`480` or `540`), flags (`LIGHT_MODE`, `HAS_LZ4`, `HAS_NUM_FONT`, `FLOAT_NAV`, `HAS_MUYU_OVR`, `HAS_UI_FONT`), `theme_id` (FNV-1a), `name` (max 24 B), dual CRC32, section offsets |
| `HubThemeTokens` | **160 B** | 28 RGB24 color tokens, opacity/border/radius/shadow/font-size bytes, `tile_alt_pattern` (`0=uniform`, `1=checker`, `2=palette`), `style_flags`, 4-color `tile_palette` |
| `HubThemeLayout` | **200 B** | Shell dimensions, apps grid geometry, 15 `HubThemeRect` slots (`home_hero`, `home_stats_left/right`, `media_*`, `kb_*`, `knob_dial`), hero text Y anchors |
| `HubThemeLayoutExt` | **384 B** | V1 (`212 B`) + V2 (`172 B`) independent widget colors (`0x01000000 \| rgb24`), `ext_flags` + `ext_flags_2` (square switches/sliders, dark KB panel, settings cards, circle swatches, outline/shadow text), per-widget geometry & `0xFF` explicit-zero overrides |
| **Asset Table** | **32 B / entry** | Up to **108 logical asset slots** (`0x00..0x6B`, `THEME_ASSET_COUNT = 0x6C`), strictly sorted by ascending ID for firmware binary search |
| **Font Table** | **20 B / entry** | **12 XIP `lv_binfont` slots** baked per theme (9 UI text tiers + 3 numeric roles; format ceiling 48 slots); uncompressed 4-bpp bitmaps (`LV_USE_FONT_COMPRESSED=0`), executed directly from Flash (0 SDRAM Arena cost) |

### 108 Logical Asset Slot Map (`0x00..0x6B`)
- `0x00–0x0B`: Shell & per-page static backgrounds (`BG_GLOBAL`, `BG_STATUS_BAR`, `BG_NAV_BAR`, `BG_HOME_DOCKED/HUB`, `BG_KEYBOARD`, `BG_MEDIA`, `BG_BRIGHTNESS`, `BG_PERFORMANCE`, `BG_LIGHTING`, `BG_KNOB`, `BG_APPS_HEADER`)
- `0x10–0x17`: Hero art & reusable frames (`HERO_HOME/HUB`, `FRAME_STATS_CARD`, `FRAME_ACTION_BTN`, `FRAME_QUICK_BTN`, `FRAME_APP_TILE`, `FRAME_LIST_ROW`, `FRAME_KB_PANEL`)
- `0x20–0x27`: Bottom nav 4 icons (`NAV_HOME/KEYBOARD/MEDIA/APPS` + 4 optional `*_ACTIVE` states)
- `0x28–0x33`: App grid 12 icons (`APP_PHOTO` through `APP_CLOCK`)
- `0x34–0x3F`: Media transport (`PREV/PLAY/PAUSE/NEXT`), volume (`-/+`), sliders/quick icons, 3 cover slots
- `0x40–0x4B`: RT/polling state sprites, page badges, perf CPU/MEM decos, empty-state art, keycap base
- `0x4C–0x51`: Volume knob (`BASE/CAP/INDICATOR`), `TOUCHPAD_BG`, wooden fish (`MUYU_BODY/MALLET`)
- `0x52–0x55`: Chevrons (`PRIMARY/CARD`), `BACK_ARROW`, `DROPDOWN_ARROW`
- `0x56–0x6B`: Lighting settings bg & diagram deco, media/quick-right/volume/profile/segment/param/slider/subpage/calc frames, decoupled per-page badges, `MUYU_HIT`, `BG_MUYU`

---

## 3. Pixel Formats, Compression & XIP vs SDRAM Arena

| Pixel Format | Bytes / px | Typical Usage | Notes |
| :--- | :--- | :--- | :--- |
| `RGB565` | `2 B/px` | Opaque full-screen & page backgrounds (`BG_*`, `TOUCHPAD_BG`) | Floyd-Steinberg error-diffusion dither on `480`; auto-disabled on `540` to protect LZ4 ratio |
| `RGB565A8` | `3 B/px` | Transparent sprites, icons, frames (`NAV_*`, `APP_*`, `FRAME_*`, `HERO_*`, `MEDIA_COVER_0`) | LVGL v9 planar layout (RGB565 LE plane + A8 alpha plane); alpha-isolated dithering prevents dark fringes |
| `A8` | `1 B/px` | Recolorable monochrome masks (`BACK_ARROW`, `DROPDOWN_ARROW`) | Tinted dynamically by firmware using `recolor_mode` (`ACCENT`/`TEXT`/`ON_ACCENT`/`NAV`) |
| `A4` | `0.5 B/px` | Ultra-compact monochrome masks | Optional 4-bit alpha mask |

### Compression & Memory Rules
- **LZ4 Block (raw, no 4-byte size prefix)**: Compatible with LVGL v9.2.2 `LZ4_decompress_safe`. Auto-enabled when `raw_size >= 16 KiB` and compression saves `>= 15%`.
- **XIP (Zero Arena Cost)**: Uncompressed small assets (most nav/app/media icons) and all 12 `lv_binfont` binaries are read directly from Flash XIP and consume **0 bytes** of SDRAM Arena.
- **Two-Segment SDRAM Arena**: Only LZ4-compressed assets occupy Arena when decompressed:
  1. **Shell Resident Segment** (`THEME_ASSET_FLAG_RESIDENT_SDRAM`): `BG_GLOBAL`, `BG_STATUS_BAR`, `BG_NAV_BAR` stay resident across all pages.
  2. **Page Transient Segment**: The single heaviest page group (`home_docked`, `home_hub`, `keyboard`, `media`, `apps_p1`, `apps_p2`, `brightness`, `performance`, `lighting`, `lighting_settings`, `settings`, `knob`, `touchpad`, `todo_empty`, `muyu`) is decoded on page entry.

---

## 4. Concrete Size Math (`480x480` vs `540x540`)

Always design with the **`540x540` multiplier (`1.266x` pixel count)** in mind:

| Asset Example | `480x480` Raw Size | `540x540` Raw Size | Arena Segment |
| :--- | :--- | :--- | :--- |
| Full-screen `BG_GLOBAL` (`RGB565`) | `450.0 KiB` | **`569.5 KiB`** | Shell Resident (always charged!) |
| Page body `BG_HOME_DOCKED` (`480x384` `RGB565`) | `360.0 KiB` | **`455.6 KiB`** | Transient (`home_docked`) |
| Floating `BG_NAV_BAR` (`456x62` `RGB565A8`) | `82.8 KiB` | **`104.8 KiB`** | Shell Resident |
| Home quick frame (`216x48` `RGB565A8`) | `30.4 KiB` | `38.4 KiB` | Transient (`home_docked`/`media`) |
| 12 XIP `lv_binfont` fonts (4-bpp, full I18n) | ~`480–650 KiB` Flash | ~`580–780 KiB` Flash | **0 KiB Arena** (XIP) |

### What Triggers Automatic Packer Downgrades?
If `total_size > 2.25 MiB` or `arena_peak > 1,408 KiB`, `html_generic_packer.py` automatically converges in this exact order:
1. Disables background Floyd-Steinberg dithering (improves LZ4 compression sharply).
2. Drops lower-priority large bitmaps one by one, falling back to vector/solid fill: `TOUCHPAD_BG` -> `BG_APPS_HEADER` -> `BG_MEDIA` -> `BG_KEYBOARD` -> `BG_GLOBAL`.

---

## 5. Practical Design Rules to Stay Fast, Crisp & Under Budget

- **Flat solid screen background = huge Arena win**: If `#live` has a solid color (RGB stddev `<= 2.5`), `BG_GLOBAL` is skipped completely, saving **450 KiB (480) / 570 KiB (540)** of resident SDRAM Arena! (Official themes `cream`, `ink`, and `starry` achieve `0 KiB` resident Arena this way.)
- **Avoid photographic film-grain noise across whole screens**: Random pixel noise destroys LZ4 compression ratios and inflates Flash size by 3x–5x. Use clean color blocks, vector SVG patterns, or soft smooth gradients instead.
- **Beware RGB565 banding on dark gradients**: 5-6-5 color depth has only 32 steps for red/blue and 64 for green. Subtle near-black gradients (e.g., `#0c0e14` to `#141822`) can band visibly—use cleaner solid dark tones, higher-contrast color steps, or crisp geometric dividers.
- **Keep local `assets/` lean**: Target `< 500 KiB` per individual source image and `< 2 MiB` total across `BEAST-HUB-V6.2/assets/` (`scripts/lint_and_preview.py` warns above these thresholds).
- **Real-world telemetry across all 10 official WLKB themes**:
  - `480x480`: Flash `687–1,991 KiB` (`29.8%–86.4%` slot), Arena `354–988 KiB` (`25%–70%`).
  - `540x540`: Flash `880–1,863 KiB` (`38.2%–80.9%` slot), Arena `448–1,250 KiB` (`32%–89%`).
