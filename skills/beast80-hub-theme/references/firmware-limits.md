# Firmware Binary Limits, Memory Budgets & RGB565 Tradeoffs

Every `.theme` package compiled by `HubThemeStudio.exe` targets the WLKB BEAST 80 HUB STM32/LVGL v9.2.2 firmware (`THPK` v1 format, magic `0x4B504854`). Understanding these hard gates ensures your HTML/CSS theme and 4-slot watchfaces compile cleanly for **both** `480x480` and `540x540` displays without automatic asset downgrades.

---

## 1. Hard Dual Hardware Gates

| Gate | Hard Limit | Alignment / Enforcement |
| :--- | :--- | :--- |
| **External Flash Slot (Slot A / B)** | **3.375 MiB** (`3,538,944 B` / `0x00360000`) | 4-byte aligned total file; dual IEEE 802.3 CRC32 (`header_crc32` + `payload_crc32`) |
| **SDRAM Two-Segment Arena** | **1,408 KiB** (`1,441,792 B` / `0x00160000`) | 64-byte aligned per decoded LZ4 asset; `shell_resident + max(page_transient) <= 1,408 KiB` |

Both gates are verified strictly on every build (`validate_theme_pack` with both C `lz4.block` and pure-Python LZ4 cross-checking).

---

## 2. Binary Package Architecture (`THPK` v1)

All structs are little-endian with 4-byte natural alignment and zero padding holes:

| Region | Size | Purpose |
| :--- | :--- | :--- |
| `HubThemeHeader` | **96 B** | Magic `"THPK"`, `schema_version=1`, `target_res` (`480` or `540`), flags (`LIGHT_MODE`, `HAS_LZ4`, `HAS_NUM_FONT`, `FLOAT_NAV`, `HAS_MUYU_OVR`, `HAS_UI_FONT`), `theme_id` (FNV-1a), `name` (max 24 B), dual CRC32, section offsets |
| `HubThemeTokens` | **160 B** | 28 RGB24 color tokens, opacity/border/radius/shadow/font-size bytes, `tile_alt_pattern` (`0=uniform`, `1=checker`, `2=palette`), `style_flags`, 4-color `tile_palette` |
| `HubThemeLayout` | **200 B** | Shell dimensions, apps grid geometry, 18 `HubThemeRect` slots (`home_hero`, `home_stats_left/right`, `media_*`, `kb_*`, `knob_dial`), hero text Y anchors |
| `HubThemeLayoutExt` | **396 B** | V1 (`212 B`) + V2 (`172 B`) + V3 (`12 B`: `keys_slot_style[9]`, `keys_text_y_ofs`, `keys_deco_lift_px`); independent widget colors (`0x01000000 \| rgb24`), `ext_flags` + `ext_flags_2`, per-widget geometry & `0xFF` explicit-zero overrides (prefix-compatible with 212 B / 384 B packs) |
| **Asset Table** | **32 B / entry** | Up to **116 logical asset slots** (`0x00..0x73`, `THEME_ASSET_COUNT = 0x74`), strictly sorted by ascending ID for firmware binary search |
| **Font Table** | **20 B / entry** | **12 XIP `lv_binfont` slots** baked per theme (9 UI text tiers + 3 numeric roles; format ceiling 48 slots); uncompressed 4-bpp bitmaps (`LV_USE_FONT_COMPRESSED=0`), executed directly from Flash (0 SDRAM Arena cost) |

### 116 Logical Asset Slot Map (`0x00..0x73`)
- `0x00–0x0B`: Shell & per-page static backgrounds (`BG_GLOBAL`, `BG_STATUS_BAR`, `BG_NAV_BAR`, `BG_HOME_DOCKED/HUB`, `BG_KEYBOARD`, `BG_MEDIA`, `BG_BRIGHTNESS`, `BG_PERFORMANCE`, `BG_LIGHTING`, `BG_KNOB`, `BG_APPS_HEADER`)
- `0x10–0x17`: Hero art & reusable frames (`HERO_HOME/HUB`, `FRAME_STATS_CARD`, `FRAME_ACTION_BTN`, `FRAME_QUICK_BTN`, `FRAME_APP_TILE`, `FRAME_LIST_ROW`, `FRAME_KB_PANEL`)
- `0x20–0x27`: Bottom nav 4 icons (`NAV_HOME/KEYBOARD/MEDIA/APPS` + 4 optional `*_ACTIVE` states)
- `0x28–0x33`: App grid 12 icons (`APP_PHOTO` through `APP_CLOCK`)
- `0x34–0x3F`: Media transport (`PREV/PLAY/PAUSE/NEXT`), volume (`-/+`), sliders/quick icons, 3 cover slots
- `0x40–0x4B`: RT/polling state sprites, page badges, perf CPU/MEM decos, empty-state art, keycap base
- `0x4C–0x51`: Volume knob (`BASE/CAP/INDICATOR`), `TOUCHPAD_BG`, wooden fish (`MUYU_BODY/MALLET`)
- `0x52–0x55`: Chevrons (`PRIMARY/CARD`), `BACK_ARROW`, `DROPDOWN_ARROW`
- `0x56–0x6B`: Lighting settings bg & diagram deco, media/quick-right/volume/profile/segment/param/slider/subpage/calc frames, decoupled per-page badges, `MUYU_HIT`, `BG_MUYU`
- `0x6C–0x70`: **5 Clock4 LZ4 watchface slots** (`0x6C CLOCK_CAT`, `0x6D CLOCK_ROUND`, `0x6E CLOCK_DOME`, `0x6F CLOCK_FLIP`, `0x70 CLOCK_THUMBS`). Slots `0x6C..0x6F` support independent per-slot **`WFCE v1`** (`THEME_ASSET_FLAG_WFCE = 0x04`) or **`CLPK`** mixing (`<= 768 KiB` unpacked per face), while **`0x70 CLOCK_THUMBS`** stores all four `148x148` `RGB565` picker thumbnails (`id 0..3`) plus up to four optional `A8` custom title images (`id 4..7`, `w <= 200, h <= 26`). Only one active watchface or `THUMBS` enters the Page Transient Arena at a time — **zero Arena conflict** between watchfaces and picker!
- `0x71–0x73`: **Custom Keys (3x3) 1:1 slots** (`0x71 BG_KEYS` optional full-screen `RGB565` LZ4 backdrop with auto frosted-glass blur when `backdrop-filter: blur()` is used; `0x72 KB_KEYCAP_ALT` & `0x73 KB_KEYCAP_ALT2` extra XIP `RGB565A8` keycap variants paired with primary `0x4B KB_KEYCAP_EMPTY`, zero SDRAM Arena overhead).

---

## 3. Pixel Formats, Compression & XIP vs SDRAM Arena

| Pixel Format | Bytes / px | Typical Usage | Notes |
| :--- | :--- | :--- | :--- |
| `RGB565` | `2 B/px` | Opaque full-screen & page backgrounds (`BG_*`, `TOUCHPAD_BG`, watchface `bg_image`) | Floyd-Steinberg error-diffusion dither on `480`; auto-disabled on `540` to protect LZ4 ratio |
| `RGB565A8` | `3 B/px` | Transparent sprites, icons, frames (`NAV_*`, `APP_*`, `FRAME_*`, `HERO_*`, `MEDIA_COVER_0`, `analog_hand`) | LVGL v9 planar layout (RGB565 LE plane + A8 alpha plane); alpha-isolated dithering prevents dark fringes |
| `A8` | `1 B/px` | Recolorable monochrome masks (`BACK_ARROW`, `DROPDOWN_ARROW`, `img_digits`, picker titles) | Tinted dynamically by firmware using `recolor_mode` (`ACCENT`/`TEXT`/`ON_ACCENT`/`NAV`) or widget `color` |
| `A4` | `0.5 B/px` | Ultra-compact monochrome masks | Optional 4-bit alpha mask |
| `THEME_COLOR_CLPK` | Packed stream | Clock4 slots `0x6C..0x70` (`CLPK` or `WFCE v1` flagged by `THEME_ASSET_FLAG_WFCE`) | Raw LZ4 block in Flash; single-pack transient decode into Page Arena (`<= 768 KiB` unpacked) |

### Compression & Memory Rules
- **LZ4 Block (raw, no 4-byte size prefix)**: Compatible with LVGL v9.2.2 `LZ4_decompress_safe`. Auto-enabled when `raw_size >= 16 KiB` and compression saves `>= 15%`.
- **XIP (Zero Arena Cost)**: Uncompressed small assets (most nav/app/media icons) and all 12 `lv_binfont` binaries are read directly from Flash XIP and consume **0 bytes** of SDRAM Arena.
- **Two-Segment SDRAM Arena**: Only LZ4-compressed assets occupy Arena when decompressed:
  1. **Shell Resident Segment** (`THEME_ASSET_FLAG_RESIDENT_SDRAM`): `BG_GLOBAL`, `BG_STATUS_BAR`, `BG_NAV_BAR` stay resident across all pages.
  2. **Page Transient Segment**: The single heaviest page group (`home_docked`, `home_hub`, `keyboard`, `media`, `apps_p1`, `apps_p2`, `brightness`, `performance`, `lighting`, `lighting_settings`, `settings`, `knob`, `keys`, `touchpad`, `todo_empty`, `muyu`, or a single Clock4 slot `clock_cat` / `clock_round` / `clock_dome` / `clock_flip` / `clock_thumbs`) is decoded on page entry.

---

## 4. Concrete Size Math (`480x480` vs `540x540`)

Always design with the **`540x540` multiplier (`1.266x` pixel count)** in mind:

| Asset Example | `480x480` Raw Size | `540x540` Raw Size | Arena Segment |
| :--- | :--- | :--- | :--- |
| Full-screen `BG_GLOBAL` (`RGB565`) | `450.0 KiB` | **`569.5 KiB`** | Shell Resident (always charged!) |
| Page body `BG_HOME_DOCKED` (`480x384` `RGB565`) | `360.0 KiB` | **`455.6 KiB`** | Transient (`home_docked`) |
| Floating `BG_NAV_BAR` (`456x62` `RGB565A8`) | `82.8 KiB` | **`104.8 KiB`** | Shell Resident |
| Home quick frame (`216x48` `RGB565A8`) | `30.4 KiB` | `38.4 KiB` | Transient (`home_docked`/`media`) |
| 1 WFCE watchface (`480x480` BG + hands + A8 digits) | ~`480–620 KiB` raw (~`80–260 KiB` LZ4) | Same (`480` design space, hardware-scaled to `540`!) | Transient (`clock_*`, 1 slot at a time) |
| `CLOCK_THUMBS` (`4 x 148x148 RGB565` + `4 x A8` titles) | ~`180–195 KiB` raw (~`70–130 KiB` LZ4) | Same | Transient (`clock_thumbs`) |
| 12 XIP `lv_binfont` fonts (4-bpp, full I18n) | ~`480–650 KiB` Flash | ~`580–780 KiB` Flash | **0 KiB Arena** (XIP) |

### What Triggers Automatic Packer Downgrades?
If `total_size > 3.375 MiB` or `arena_peak > 1,408 KiB`, `html_generic_packer.py` automatically converges in this exact order:
1. Disables background Floyd-Steinberg dithering (improves LZ4 compression sharply).
2. Drops lower-priority large bitmaps one by one, falling back to vector/solid fill: `BG_KNOB` -> `BG_MUYU` -> `BG_KEYS` -> `TOUCHPAD_BG` -> `BG_LIGHTING_SETTINGS` -> `BG_APPS_HEADER` -> `BG_MEDIA` -> `BG_KEYBOARD` -> `BG_GLOBAL`.

---

## 5. Practical Design Rules to Stay Fast, Crisp & Under Budget

- **Flat solid screen background = huge Arena win**: If `#live` has a solid color (RGB stddev `<= 2.5`), `BG_GLOBAL` is skipped completely, saving **450 KiB (480) / 570 KiB (540)** of resident SDRAM Arena! (Official themes `cream`, `ink`, and `starry` achieve `0 KiB` resident Arena this way.)
- **Budget 4 watchfaces cleanly**: Target **`<= 900 KiB` compressed total across all 4 watchface slots + `THUMBS`** (leaving `> 2.4 MiB` of the `3.375 MiB` slot for UI screens and 12 XIP fonts). Because `WFCE v1` always packs at `480x480` design resolution and scales dynamically on `540x540` panels via `CUI_PX()`, watchface Flash cost does not grow on `540x540` builds!
- **Avoid photographic film-grain noise across whole screens or watchface backgrounds**: Random pixel noise destroys LZ4 compression ratios and inflates Flash size by 3x–5x. Use clean color blocks, vector SVG patterns, or smooth gradients instead.
- **Beware RGB565 banding on dark gradients**: 5-6-5 color depth has only 32 steps for red/blue and 64 for green. Subtle near-black gradients (e.g., `#0c0e14` to `#141822`) can band visibly—use cleaner solid dark tones, higher-contrast color steps, or crisp geometric dividers.
- **Keep local `assets/` lean**: Target `< 500 KiB` per individual source image and `< 2 MiB` total across `BEAST-HUB-V6.2/assets/` (`scripts/lint_and_preview.py` warns above these thresholds).
- **Real-world telemetry across all 20 official WLKB `.theme` builds (with Custom Keys 1:1 & all 5 Clock4 slots embedded)**:
  - `480x480` / `540x540`: Flash `938 KiB–2.49 MiB` (`27.1%–72.1%` of the `3.375 MiB` slot), Arena `498–1,255 KiB` (`35%–89%`).
