# 4-Slot Freeform Watchfaces (`clock_faces.json` & `WFCE v1`)

WLKB BEAST 80 HUB firmware supports **4 independent watchface slots** (`0x6C..0x6F`) plus a unified picker sheet (`0x70 THUMBS`) compiled by `HubThemeStudio.exe` (`wfce_packer.py`). Each slot can independently run a declarative **`WFCE v1`** watchface, a factory **`CLPK`** face, an HTML-sliced **`.clock-art.round`** dial, or a precompiled binary file.

---

## 1. File Discovery, Schema & 4-Slot Mapping

Place `clock_faces.json` at `<theme_root>/clock_faces.json` (recommended, declared via `"clock_faces": "clock_faces.json"` in `theme.json`) or `<theme_root>/BEAST-HUB-V6.2/skin/clock_faces.json`.

- **Root contract**: `{"schema": "beast-hub-clock-faces/v1", "faces": [ ... ]}` (`1..4` entries, unique `slot` in `0..3`).
- **4-Slot Hardware Mapping** (picker 2x2 grid order):
  - `slot 0` -> `0x6C` (`CLOCK_CAT`, pack 0) · `slot 1` -> `0x6D` (`CLOCK_ROUND`, pack 1)
  - `slot 2` -> `0x6F` (`CLOCK_FLIP`, pack 3) · `slot 3` -> `0x6E` (`CLOCK_DOME`, pack 2)
  - `0x70` (`CLOCK_THUMBS`): holds `id 0..3` (`148x148` `RGB565` picker thumbnails, auto-rendered at `10:10:36` or overridden via `thumb`) and `id 4..7` (`A8` custom UTF-8/CJK picker title images baked automatically from `face.name`, `w <= 200, h <= 26`).
- **Per-slot `mode` values**:
  - `"wfce"`: Compiles declarative `widgets[]` into `WFCE v1` (`<= 24` widgets, `<= 48` baked assets, `<= 768 KiB` unpacked; `bg_color` default `"#000000"`, `smooth_second` bool, `supports_12h` default `true`, optional `name_ascii`, `thumb`, `title_src`).
  - `"clpk"`: Keeps the factory `CLPK` slot (e.g., interactive peeking black cat in slot 0 or theme-colored 3D flip in slot 2).
  - `"html_round"`: Slices `.screen .clock-art.round` (styled via CSS or `window.BEAST_SKIN.clockRoundMarkup`) into full-color `CLOCK_ROUND`.
  - `"file"`: Embeds a precompiled local `.wfce` or `.bin` via `"src"` (auto-detects `WFCE` vs `CLPK` magic).

---

## 2. All 7 `WFCE v1` Widgets (Z-Order Bottom-to-Top, Max 24 Widgets / 48 Assets)

All coordinates live in the **`480 x 480` design space** (auto-scaled `1.125x` to `540 x 540` in firmware via `CUI_PX()`).

| Widget `type` | Core Geometry & Required Fields | High-Level Authoring Sugar (`wfce_packer.py`) |
| :--- | :--- | :--- |
| `bg_image` | `x,y` (`0,0`), `w,h` (`480,480`), `darken` (`0..255`), `opacity` (`255`) | Local `src` (`.png/.jpg/.svg`) **OR** `gradient: {"type":"linear"\|"radial", "from":"#..", "to":"#..", "colors":[..], "angle":180}` (Bayer-dithered RGB565) |
| `analog_hand` | `source` (`hour\|minute\|second\|battery`), `x,y` = **pivot center** (`240,240`), `smooth`, `opacity` | `src` + `pivot_x,pivot_y` (0 deg pointing UP) **OR** pure vector params: `style` (`bar\|taper\|needle\|lollipop`), `length`, `tail`, `width`, `tip_width`, `color`, `border_color`, `border_width`, `radius` |
| `img_digits` | `source` (`hour\|minute\|second\|time_hhmm\|battery\|month\|day\|year`), `x,y` (anchor X, top Y), `align`, `gap`, `digits` (`0..4`), `leading_zero`, `mono`, `color`, `opacity` | `srcs` (10–11 images `0..9` + optional `:`) **OR** auto-sliced `A8` bitmap font via `font` (optional local `.ttf/.otf`) + `size` (px) + `include_colon` (compact & crisp!) |
| `img_select` | `source` (`ampm\|weekday\|colon_blink\|battery\|month\|day\|hour\|minute\|second\|none`), `x,y`, `w,h` (`0`=native), `align`, `hide_in_24h`, `color`, `opacity` | `srcs[]` (local images; `colon_blink` 1-img=even-sec blink, 2-img=`[off,on]`; `weekday` `0=Sun..6=Sat`) **OR** `labels[]` (+ `font`, `size`, `bg_color`, `radius`, `pad_x`, `pad_y`) |
| `text_label` | `source` (any of the 15 live sources), `x,y`, `w` (`0`=auto), `size` (font px: `12/14/16/20/22/32/48` or scaled `>52`), `align`, `color`, `opacity`, `format`, `hide_in_24h` | Uses theme XIP fonts (`0` extra asset slots!). `format`: `auto` (`02/14 WED`), `compact` (`2.14 WED`), `verbose` (`FEB 14 WED` / `BAT 85%`), `cn_short` (`周三 2/14` / `2月14日`) |
| `arc_progress` | `source` (`second\|minute\|hour\|battery\|month\|day\|weekday\|none`), `x,y` = **arc center** (`240,240`), `diameter` (`16..540`), `thickness`, `start_angle` (`270`=12h), `sweep_angle` (`1..360`), `color`, `bg_color`, `rounded`, `ccw`, `smooth`, `opacity` | Pure LVGL vector arc (`0` bitmap assets!). LVGL angle convention: `0`=3 o'clock, `90`=6 o'clock, `180`=9 o'clock, `270`=12 o'clock |
| `static_image` | `x,y` (or `cx,cy` center sugar), `w,h` (`0`=native), `align`, `color`, `opacity` | Local `src` (`.png/.svg`) **OR** procedural `shape`: `circle` (`radius,color,border_color,border_width`), `ring` (`diameter/radius,thickness,color`), `rect`/`rounded_rect` (`w,h,radius,color,border_color,border_width`), `ticks` (`diameter,count,major_every,length,major_length,width,major_width,color,major_color`), `text` (`text,font,size,color`) |

---

## 3. All 16 `source` Enums (`none` + 15 Live Data Sources)

- **Time**: `hour`, `minute`, `second`, `time_hhmm` (`10:10`), `time_hhmmss` (`10:10:36`, native on `text_label`), `ampm` (`AM`/`PM`, `0`/`1`), `colon_blink` (`:` / `0`/`1` parity).
- **Calendar**: `date_mmdd` (`02/14`), `date_full` (`2026-02-14`), `date_week` (`02/14 WED` / `周三 2/14`), `year` (`2026`), `month` (`1..12`), `day` (`1..31`), `weekday` (`0=Sun..6=Sat`).
- **Telemetry & Static**: `battery` (`0..100`% keyboard battery), `none` (static full arc or `img_select` index `0`).

---

## 4. Four Ready-to-Use Watchface Prototype Templates (`clock_faces.json`)

Adapt palette hex colors, optional `assets/*.png` / `assets/*.svg` backgrounds, and bundled `assets/*.ttf` fonts to match each theme's Design Concept Card:

```json
{
  "schema": "beast-hub-clock-faces/v1",
  "faces": [
    {
      "slot": 0, "name": "Studio Analog", "mode": "wfce",
      "bg_color": "#14181F", "smooth_second": true, "supports_12h": true,
      "widgets": [
        {"type": "bg_image", "gradient": {"type": "radial", "from": "#232B38", "to": "#10141A"}},
        {"type": "static_image", "cx": 240, "cy": 240, "shape": "ticks", "diameter": 436, "count": 60, "major_every": 5, "length": 10, "major_length": 22, "width": 2, "major_width": 5, "color": "#4A5668", "major_color": "#E6EDF5"},
        {"type": "static_image", "cx": 240, "cy": 332, "shape": "rounded_rect", "w": 152, "h": 34, "radius": 17, "color": "#1B222C", "border_color": "#334155", "border_width": 1},
        {"type": "text_label", "source": "date_week", "x": 240, "y": 321, "size": 16, "align": "center", "color": "#CBD5E1", "format": "auto"},
        {"type": "analog_hand", "source": "hour", "x": 240, "y": 240, "style": "taper", "length": 118, "tail": 24, "width": 14, "tip_width": 8, "color": "#F8FAFC", "radius": 5},
        {"type": "analog_hand", "source": "minute", "x": 240, "y": 240, "style": "taper", "length": 168, "tail": 28, "width": 10, "tip_width": 5, "color": "#E2E8F0", "radius": 4, "smooth": true},
        {"type": "analog_hand", "source": "second", "x": 240, "y": 240, "style": "lollipop", "length": 186, "tail": 42, "width": 3, "color": "#F97316", "smooth": true},
        {"type": "static_image", "cx": 240, "cy": 240, "shape": "circle", "radius": 10, "color": "#14181F", "border_color": "#F97316", "border_width": 4}
      ]
    },
    {
      "slot": 1, "name": "Poster Digits", "mode": "wfce",
      "bg_color": "#F5F2EB", "smooth_second": false, "supports_12h": true,
      "widgets": [
        {"type": "bg_image", "gradient": {"type": "linear", "from": "#F7F4EC", "to": "#EAE4D7", "angle": 180}},
        {"type": "text_label", "source": "date_week", "x": 240, "y": 64, "size": 22, "align": "center", "color": "#64748B", "format": "verbose"},
        {"type": "img_digits", "source": "hour", "x": 240, "y": 112, "size": 128, "align": "center", "gap": 10, "leading_zero": true, "mono": true, "color": "#181C24"},
        {"type": "img_digits", "source": "minute", "x": 240, "y": 252, "size": 128, "align": "center", "gap": 10, "leading_zero": true, "mono": true, "color": "#E85D24"},
        {"type": "text_label", "source": "ampm", "x": 384, "y": 126, "size": 18, "align": "left", "color": "#64748B", "hide_in_24h": true},
        {"type": "text_label", "source": "battery", "x": 240, "y": 404, "size": 18, "align": "center", "color": "#475569", "format": "verbose"}
      ]
    },
    {
      "slot": 2, "name": "Dual Telemetry", "mode": "wfce",
      "bg_color": "#0C1117", "smooth_second": true, "supports_12h": true,
      "widgets": [
        {"type": "arc_progress", "source": "second", "x": 240, "y": 240, "diameter": 432, "thickness": 14, "start_angle": 270, "sweep_angle": 360, "color": "#38BDF8", "bg_color": "#1E293B", "rounded": true, "smooth": true},
        {"type": "arc_progress", "source": "battery", "x": 240, "y": 240, "diameter": 380, "thickness": 10, "start_angle": 270, "sweep_angle": 360, "color": "#34D399", "bg_color": "#17212B", "rounded": true},
        {"type": "text_label", "source": "weekday", "x": 240, "y": 122, "size": 20, "align": "center", "color": "#94A3B8", "format": "verbose"},
        {"type": "img_digits", "source": "time_hhmm", "x": 240, "y": 176, "size": 92, "align": "center", "gap": 6, "leading_zero": true, "mono": true, "color": "#F8FAFC"},
        {"type": "text_label", "source": "second", "x": 240, "y": 286, "size": 28, "align": "center", "color": "#38BDF8"},
        {"type": "text_label", "source": "date_mmdd", "x": 182, "y": 338, "size": 18, "align": "center", "color": "#CBD5E1", "format": "auto"},
        {"type": "text_label", "source": "battery", "x": 298, "y": 338, "size": 18, "align": "center", "color": "#34D399", "format": "auto"}
      ]
    },
    {
      "slot": 3, "name": "Minimal Calendar", "mode": "wfce",
      "bg_color": "#F4F1EA", "smooth_second": false, "supports_12h": true,
      "widgets": [
        {"type": "static_image", "cx": 240, "cy": 84, "shape": "rounded_rect", "w": 396, "h": 72, "radius": 18, "color": "#FFFFFF", "border_color": "#DCD6C8", "border_width": 1},
        {"type": "text_label", "source": "date_full", "x": 66, "y": 72, "size": 22, "align": "left", "color": "#1E242B", "format": "auto"},
        {"type": "text_label", "source": "weekday", "x": 414, "y": 72, "size": 22, "align": "right", "color": "#0F766E", "format": "auto"},
        {"type": "img_digits", "source": "time_hhmm", "x": 240, "y": 174, "size": 108, "align": "center", "gap": 6, "leading_zero": true, "mono": true, "color": "#1E242B"},
        {"type": "static_image", "cx": 240, "cy": 362, "shape": "rounded_rect", "w": 396, "h": 64, "radius": 16, "color": "#EAE5D9", "border_color": "#DCD6C8", "border_width": 1},
        {"type": "text_label", "source": "ampm", "x": 68, "y": 350, "size": 20, "align": "left", "color": "#64748B", "hide_in_24h": false},
        {"type": "text_label", "source": "battery", "x": 412, "y": 350, "size": 20, "align": "right", "color": "#0F766E", "format": "verbose"}
      ]
    }
  ]
}
```

---

## 5. Composition Guardrails, Safe Zones & Flash Budget

- **480x480 Coordinate & Anti-Overlap Rules**:
  - Keep outer margin `>= 20 px` (`x, y` content inside `[20..460]`) so rounded bezels never clip ticks or arcs.
  - On analog faces, keep date/battery badges off the `10:10` and `12:00` hand corridors (place badges around `y = 316..356` or `x = 330..390` at 3 o'clock) and always stack `analog_hand` **above** ticks/badges and the center axle `circle` **last** (topmost Z-order).
  - Leave `y = 406..472` uncluttered when possible so the temporary bottom clock toolbar (`clock-tools`) does not clash when tapped.
  - Never stack two `img_digits` widgets within `< size * 1.08` vertical distance; enable `"mono": true` on centered digits so time never jitters horizontally as digits change.
  - Audit every slot at **`10:10:36`** in `preview/preview_4clocks.png` (exact pose baked into `0x70 THUMBS`).
- **Flash & Arena Budget**:
  - Target **`<= 900 KiB` total LZ4-compressed size across all 4 watchfaces + `THUMBS`** (each face stays `<= 768 KiB` unpacked).
  - Prefer solid `bg_color` + procedural `arc_progress` / `ticks` / `A8` `img_digits` (`20–80 KiB` LZ4 per face!) for at least 2 slots when another slot uses a rich full-bleed `480x480` illustrated `bg_image` (`180–300 KiB` LZ4). Avoid photographic film grain on watchface backgrounds.
  - Mixing modes is zero-cost: keep `{"slot": 0, "name": "Peeking Cat", "mode": "clpk"}` if a user specifically wants the factory interactive black cat alongside 3 custom `WFCE` faces.
