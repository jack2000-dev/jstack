# Design System & Implementation Reference

Extracted from `blackshrub/jetgate` (`bench/pictures.py` and `bench/publish.py`).

---

## 1. Color Tokens

### Surfaces, Borders & Text
| Token | Hex | Purpose |
| --- | --- | --- |
| `PAPER` | `#0b0c0e` | Dark card background (works on both GitHub Light & Dark themes) |
| `PANEL` | `#16181c` | Secondary panel / terminal titlebar / sidebar |
| `HATCH_BG` | `#111317` | Background behind 45° diagonal hatch pattern |
| `BORDER` | `#2c3037` | 1px card outline (`x=".5" y=".5"`) |
| `LINE` | `#33373e` | Dividers, baseline bar strokes, hatch stripes, missing-cell dashes |
| `INK` | `#f5f6f8` | Primary headings, labels, active values |
| `QUIET` | `#a8afba` | Subtitles, secondary labels, axes, legend text |
| `ACCENT` | `#ffc800` | Primary subject highlight (bars, hero KPIs, active tabs) |
| `BAR` | `#8f98a6` | Competitor bars |
| `DARK_INK` | `#17191c` | High-contrast ink placed on `#ffc800` / `#d1a200` fills |
| `GREEN` | `#4cc38a` | Positive status (`200 OK`, valid config) |
| `RED` | `#ff5a47` | Negative status (`403 Rejected`, errors); `#7d1f17` for code highlight |

### 7-Tier Discrete Heatmap Scale
| Condition | Fill | Ink | Legend Label |
| --- | --- | --- | --- |
| Competitor leads (`behind`) | `#2c66cf` | `#ffffff` | Competitor leads |
| Tie (`level`) | `#30353c` | `#ffffff` | Level / Tie |
| Subject leads `< 1.2×` | `#352b0c` | `#ffffff` | up to 1.2× |
| Subject leads `1.2× – 2×` | `#574407` | `#ffffff` | to 2× |
| Subject leads `2× – 5×` | `#8d6d00` | `#ffffff` | to 5× |
| Subject leads `5× – 20×` | `#d1a200` | `#17191c` | to 20× |
| Subject leads `≥ 20×` | `#ffc800` | `#17191c` | more |

---

## 2. Typography & Geometry

- **Sans-serif:** `-apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif`
- **Monospace (`.m`):** `ui-monospace, SFMono-Regular, Menlo, Consolas, "Liberation Mono", monospace` (`white-space: pre`; estimate character width as `font_size * 0.602`)
- **Bold class (`.b`):** `font-weight: 650`
- **Canvas widths:** `WIDE = 1000` (`rx="14"`), `PHONE = 480` (`rx="10"`). Height is computed dynamically from content.
- **Card wrapper pattern:**
  1. `<clipPath id="card"><rect width="W" height="H" rx="R"/></clipPath>`
  2. `<g clip-path="url(#card)"><rect width="W" height="H" fill="#0b0c0e"/>{body}</g>`
  3. `<rect x=".5" y=".5" width="W-1" height="H-1" rx="R-0.5" fill="none" stroke="#2c3037"/>`

---

## 3. GitHub SVG Constraints & Animation Rules

GitHub serves README SVGs inside `<img>` tags with strict CSP:
- **No JavaScript** (`<script>` and event handlers are blocked).
- **No external fonts or images** (system fonts only).
- **CSS `@keyframes` and SMIL `<animateMotion>` DO work** inside `<img>`.
- **Static-first framing:** Start animations at their result state using negative `animation-delay` (e.g., `-5.8s` on a `9s` loop) so tools that capture only frame 0 display the final answer.
- **Reduced motion:** Always include `@media(prefers-reduced-motion:reduce){*{animation-play-state:paused!important}}` (and hide SMIL `.moving` elements with `display:none` since CSS cannot pause `<animateMotion>`).

---

## 4. JSON Input Schema for `generate_charts.py`

Pass a JSON file via `--input` containing any subset of `speed`, `heatmap`, and `terminal`:

```json
{
  "subject": "my-engine",
  "accent": "#ffc800",
  "speed": {
    "filename": "speed",
    "title": "Requests per second",
    "subtitle": "Reverse proxy on 32 processor cores",
    "baseline_label": "Baseline (feature off)",
    "feature_label": "With inspection enabled",
    "entries": [
      {"name": "my-engine", "subtitle": "built-in", "baseline": 1720114, "with_feature": 520178},
      {"name": "ServerA",   "subtitle": "module",   "baseline": 1244962, "with_feature": 12989}
    ]
  },
  "heatmap": {
    "filename": "matrix",
    "title": "Requests per second",
    "subtitle": "Speedup vs. fastest competitor across 2 to 32 cores",
    "column_header": "Cores",
    "columns": [2, 4, 8, 16, 32],
    "groups": [
      {
        "title": "Reverse proxy",
        "loads": [
          {"title": "1 KB", "cells": {"2": [1.18, "ahead"], "4": [0.99, "level"], "8": [0.94, "behind"], "16": [1.39, "ahead"], "32": null}}
        ]
      }
    ]
  },
  "terminal": {
    "filename": "check",
    "command": "my-engine check /etc/nginx",
    "lines": [
      ["/etc/nginx is valid: 2 sites in 4 files.", "#4cc38a"],
      ["", ""],
      ["  api.example.com  https  app 10.0.0.7:8080", "#f5f6f8"],
      ["  warning: cache is in memory", "#ffc800"]
    ]
  }
}
```

---

## 5. Optional Light/Dark Mode Switching in GitHub Markdown

Default jetgate pattern (theme-agnostic dark card, responsive by width):

```html
<p>
<picture>
  <source media="(max-width: 600px)" srcset="docs/pictures/speed-phone.svg">
  <img src="docs/pictures/speed.svg" width="100%" alt="...">
</picture>
</p>
```

If separate light-mode SVGs are also generated, combine both media queries (top-to-bottom precedence):

```html
<p>
<picture>
  <source media="(prefers-color-scheme: dark) and (max-width: 600px)" srcset="docs/pictures/speed-dark-phone.svg">
  <source media="(prefers-color-scheme: dark)" srcset="docs/pictures/speed-dark.svg">
  <source media="(max-width: 600px)" srcset="docs/pictures/speed-light-phone.svg">
  <img src="docs/pictures/speed-light.svg" width="100%" alt="...">
</picture>
</p>
```
