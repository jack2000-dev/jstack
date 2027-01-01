#!/usr/bin/env python3
"""Generate jetgate-style responsive dark-card SVG visuals for GitHub READMEs.

Zero third-party dependencies (Python 3 standard library only).
Supports:
  - Animated comparison bar chart (baseline vs. feature-enabled)
  - Multi-workload × multi-column ratio heatmap matrix
  - Animated macOS-style terminal output card

Usage:
  python3 generate_charts.py --demo --out docs/pictures
  python3 generate_charts.py --input charts.json --out docs/pictures
"""

import argparse
import json
from html import escape
from pathlib import Path
from textwrap import wrap

# ---------------------------------------------------------------------------
# Design Tokens
# ---------------------------------------------------------------------------
WIDE, PHONE = 1000, 480
PAPER, PANEL, HATCH_BG, BORDER, LINE = "#0b0c0e", "#16181c", "#111317", "#2c3037", "#33373e"
INK, QUIET, BAR, DARK_INK = "#f5f6f8", "#a8afba", "#8f98a6", "#17191c"
DEFAULT_ACCENT = "#ffc800"

HEATMAP_STEPS = (
    (20.0, "#ffc800", DARK_INK),
    (5.0,  "#d1a200", DARK_INK),
    (2.0,  "#8d6d00", "#ffffff"),
    (1.2,  "#574407", "#ffffff"),
    (0.0,  "#352b0c", "#ffffff"),
)
LEVEL = ("#30353c", "#ffffff")
BEHIND = ("#2c66cf", "#ffffff")


def base_css(accent: str) -> str:
    return (
        f'text{{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif;fill:{INK}}}'
        f'.q{{fill:{QUIET}}}.y{{fill:{accent}}}.b{{font-weight:650}}'
        '.m{font-family:ui-monospace,SFMono-Regular,Menlo,Consolas,"Liberation Mono",monospace;white-space:pre}'
    )


def card(w: int, h: int, title: str, body: str, style: str = "", accent: str = DEFAULT_ACCENT) -> str:
    """Wrap SVG content in a theme-agnostic dark card with rounded corners."""
    rx = 14 if w == WIDE else 10
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" role="img">'
        f'<title>{escape(title)}</title>'
        f'<style>{base_css(accent)}{style}'
        f'@media(prefers-reduced-motion:reduce){{*{{animation-play-state:paused!important}}}}</style>'
        f'<clipPath id="card"><rect width="{w}" height="{h}" rx="{rx}"/></clipPath>'
        f'<g clip-path="url(#card)"><rect width="{w}" height="{h}" fill="{PAPER}"/>{body}</g>'
        f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="{rx - 0.5}" fill="none" stroke="{BORDER}"/>'
        f'</svg>\n'
    )


def text(x: float, y: float, words, size: float, cls: str = "", end: bool = False, extra: str = "") -> str:
    anchor = ' text-anchor="end"' if end else ""
    cls_attr = f' class="{cls}"' if cls else ""
    return f'<text x="{x:g}" y="{y:g}" font-size="{size}"{cls_attr}{anchor}{extra}>{escape(str(words))}</text>'


def mid_text(x: float, y: float, words, size: float, cls: str = "", extra: str = "") -> str:
    return text(x, y, words, size, cls, extra=f' text-anchor="middle"{extra}')


def fmt_ratio(times: float) -> str:
    return f"{times:.0f}×" if times >= 9.95 else f"{times:.1f}×" if times >= 1.995 else f"{times:.2f}×"


# ---------------------------------------------------------------------------
# 1. Animated Comparison Bar Chart
# ---------------------------------------------------------------------------
def render_speed_chart(w: int, cfg: dict, subject: str, accent: str) -> str:
    wide = w == WIDE
    ordered = sorted(cfg["entries"], key=lambda e: -e["with_feature"])
    peak = max(e["baseline"] for e in ordered)
    left, room, right = (196, 620, 960) if wide else (24, 432, 456)

    style = (
        ".k{animation:k 9s cubic-bezier(.4,0,.1,1) -5.8s infinite;transform-origin:0 0;transform-box:fill-box}"
        ".o{opacity:0;animation:o 9s linear -5.8s infinite}"
        ".n{animation:n 9s linear -5.8s infinite}"
        "@keyframes o{0%,15%{opacity:1}19%,95%{opacity:0}100%{opacity:1}}"
        "@keyframes n{0%,18%{opacity:0}23%,94%{opacity:1}98%,100%{opacity:0}}"
        "@media(prefers-reduced-motion:reduce){.k,.n,.o{animation:none!important}}"
    )

    body, y = "", 96 if wide else 150
    for i, item in enumerate(ordered):
        name, base, kept = item["name"], item["baseline"], item["with_feature"]
        own = name == subject
        bar_h = 44 if own else 24
        colour = accent if own else BAR
        mid_y = y + bar_h / 2

        ratio = base / kept if kept else 1.0
        style += (
            f"@keyframes k{i}{{"
            f"0%,15%{{transform:scaleX({ratio:.4f})}}"
            f"32%,95%{{transform:scaleX(1)}}"
            f"100%{{transform:scaleX({ratio:.4f})}}}}"
        )

        if wide:
            body += text(24, mid_y + (0 if own else -1), name, 20 if own else 18, "b")
            body += text(24, mid_y + 18, item.get("subtitle", ""), 14, "q")
        else:
            body += text(24, y - 9, name, 20, "b")
            body += text(38 + len(name) * 11.2, y - 9, item.get("subtitle", ""), 16, "q")

        body += (
            f'<rect x="{left}" y="{y}" width="{base / peak * room:.1f}" height="{bar_h}" '
            f'rx="3" fill="url(#h)" stroke="{LINE}"/>'
        )
        body += (
            f'<rect x="{left}" y="{y}" width="{kept / peak * room:.2f}" height="{bar_h}" '
            f'fill="{colour}" class="k" style="animation-name:k{i}"/>'
        )

        val_size, tone = (28, "b y") if own else (20, "b")
        val_y = mid_y + (4 if own else 7) if wide else y - 9
        body += text(right, val_y, f"{base:,}", val_size, f"{tone} o", end=True)
        body += text(right, val_y, f"{kept:,}", val_size, f"{tone} n", end=True)
        y += bar_h + ((28 if own else 24) if wide else 50)

    defs = (
        f'<defs><pattern id="h" width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
        f'<rect width="9" height="9" fill="{HATCH_BG}"/><path d="M0 0V9" stroke="{LINE}" stroke-width="3"/>'
        f'</pattern></defs>'
    )
    head = (
        text(24, 44, cfg.get("title", "Throughput"), 21, "b")
        + text(24, 68, cfg.get("subtitle", ""), 16, "q")
    )
    hx, hy, hend = (right, 44, True) if wide else (24, 98, False)
    head += text(hx, hy, cfg.get("baseline_label", "Baseline"), 19, "b y o", end=hend)
    head += text(hx, hy, cfg.get("feature_label", "With feature enabled"), 19, "b y n", end=hend)

    title = cfg.get("title", "Throughput") + ": " + ", ".join(
        f"{e['name']} {e['baseline']:,} / {e['with_feature']:,}" for e in ordered
    )
    return card(w, y + (6 if wide else -18), title, defs + head + body, style, accent)


# ---------------------------------------------------------------------------
# 2. Multi-Workload × Multi-Column Ratio Heatmap Matrix
# ---------------------------------------------------------------------------
def render_heatmap(w: int, cfg: dict, accent: str) -> str:
    wide = w == WIDE
    cols = cfg["columns"]
    groups = cfg["groups"]
    row_h, gap, head_h, counts_y = (25, 26, 24, 14) if wide else (32, 24, 54, 38)

    heights = [head_h + row_h * len(g["loads"]) + gap for g in groups]
    half = (
        min(range(1, len(groups)), key=lambda n: max(sum(heights[:n]), sum(heights[n:])), default=len(groups))
        if wide else len(groups)
    )
    columns = ((24, groups[:half]), (512, groups[half:])) if wide else ((20, groups),)
    room, cell_w = (464, 48) if wide else (440, 46)

    out, top, foot = "", 158 if wide else 252, 0
    tally = {"ahead": 0, "level": 0, "behind": 0}

    for col_left, col_groups in columns:
        y, first_x = top, col_left + room - cell_w * len(cols)
        if col_left == columns[0][0]:
            out += text(first_x - 8, y + counts_y, cfg.get("column_header", "Cores"), 14 if wide else 16, "q", end=True)

        for group in col_groups:
            out += text(col_left, y + 14, group["title"], 16 if wide else 19, "b")
            for i, c in enumerate(cols):
                out += mid_text(first_x + cell_w * (i + 0.5), y + counts_y, c, 14 if wide else 16, "q")
            y += head_h

            for load in group["loads"]:
                out += text(col_left, y + row_h * 0.68, load["title"], 15 if wide else 17, "q")
                for i, c in enumerate(cols):
                    x = first_x + cell_w * i
                    cell = load["cells"].get(str(c), load["cells"].get(c))
                    if cell is None:
                        out += f'<path d="M{x + cell_w / 2 - 5:g} {y + row_h / 2:g}h10" stroke="{LINE}" stroke-width="2"/>'
                        continue

                    ratio, status = cell[0], cell[1]
                    tally[status] += 1
                    if status == "level":
                        fill, ink = LEVEL
                    elif status == "behind":
                        fill, ink = BEHIND
                    else:
                        fill, ink = next((f, t) for least, f, t in HEATMAP_STEPS if ratio >= least)

                    out += (
                        f'<rect x="{x + 1:g}" y="{y + 1:g}" width="{cell_w - 2}" height="{row_h - 2}" '
                        f'rx="3" fill="{fill}"/>'
                        + mid_text(x + cell_w / 2, y + row_h * 0.69, fmt_ratio(ratio), 14 if wide else 16, "b", f' style="fill:{ink}"')
                    )
                y += row_h
            y += gap
        foot = max(foot, y)

    left = columns[0][0]
    out += text(left, 44, cfg.get("title", "Comparison matrix"), 25 if wide else 24, "b")
    for i, line in enumerate(wrap(cfg.get("subtitle", ""), 200 if wide else 50)):
        out += text(left, 72 + i * 23, line, 17, "q")

    legend = (
        (BEHIND[0], "Competitor leads"),
        (LEVEL[0],  "Level"),
        ("#352b0c", "up to 1.2×"),
        ("#574407", "to 2×"),
        ("#8d6d00", "to 5×"),
        ("#d1a200", "to 20×"),
        (accent,    "more"),
    )
    lx, ly = left, 98 if wide else 134
    for colour, label in legend:
        item_w = 27 + len(label) * (7.8 if wide else 8.4) + 18
        if lx + item_w > w - 10:
            lx, ly = left, ly + 30
        out += f'<rect x="{lx}" y="{ly}" width="20" height="16" rx="3" fill="{colour}"/>'
        out += text(lx + 27, ly + 13.5, label, 15 if wide else 17, "q")
        lx += item_w

    summary = f"{tally['ahead']} ahead, {tally['level']} level, {tally['behind']} behind"
    if wide:
        out += text(w - 24, 44, summary, 17, "b", end=True)
    else:
        out += text(left, 226, summary, 19, "b")

    return card(w, foot - gap + 24, f"{cfg.get('title', 'Matrix')}: {summary}.", out, accent=accent)


# ---------------------------------------------------------------------------
# 3. Animated Terminal Card
# ---------------------------------------------------------------------------
def render_terminal(w: int, cfg: dict, accent: str) -> str:
    wide = w == WIDE
    size, left, line_h = (20, 34, 31) if wide else (15.4, 16, 25)
    room = 62 if wide else 48
    screen = []
    for words, colour in cfg["lines"]:
        parts = wrap(words.strip(), room, initial_indent="  ", subsequent_indent="    ") if len(words) > room else [words]
        screen.extend((part, colour or INK) for part in parts)

    command = cfg["command"]
    char_w = size * 0.602
    style = (
        f".t{{animation:t 14s steps({max(len(command), 1)}) -8.5s infinite}}"
        f"@keyframes t{{0%,3%{{transform:none}}13%,97%{{transform:translateX({len(command) * char_w:.1f}px)}}100%{{transform:none}}}}"
        ".l{animation:l 14s linear infinite}"
        "@keyframes l{0%,.1%{opacity:0}1%,82%{opacity:1}84%,100%{opacity:0}}"
        "@media(prefers-reduced-motion:reduce){.l{animation:none!important}.t{display:none}}"
    )

    top = 78 if wide else 58
    bar_h = 44 if wide else 34
    out = f'<rect width="{w}" height="{bar_h}" fill="{PANEL}"/>'
    out += "".join(
        f'<circle cx="{left + i * (20 if wide else 15)}" cy="{bar_h / 2:g}" r="{6 if wide else 4.5}" fill="#4a505a"/>'
        for i in range(3)
    )
    out += text(left, top + 8, "$", size, "m q") + text(left + 2 * char_w, top + 8, command, size, "m b y")
    out += (
        f'<g class="t">'
        f'<rect x="{left + 2 * char_w:g}" y="{top - size:g}" width="{w}" height="{size * 1.8:g}" fill="{PAPER}"/>'
        f'<rect x="{left + 2 * char_w:g}" y="{top + 8 - size * 0.86:g}" width="{char_w:g}" height="{size * 1.05:g}" fill="{accent}"/>'
        f'</g>'
    )
    for i, (words, colour) in enumerate(screen):
        if words:
            out += (
                f'<text x="{left}" y="{top + 8 + (i + 1.4) * line_h:g}" font-size="{size}" class="m l" '
                f'style="fill:{colour};animation-delay:{i * 0.13 - 6.4:.2f}s">{escape(words)}</text>'
            )

    height = round(top + (len(screen) + 1.4) * line_h + 8)
    return card(w, height, f"Terminal output of {command}", out, style, accent)


# ---------------------------------------------------------------------------
# Demo Spec & CLI
# ---------------------------------------------------------------------------
DEMO_SPEC = {
    "subject": "my-engine",
    "accent": DEFAULT_ACCENT,
    "speed": {
        "filename": "speed",
        "title": "Requests per second",
        "subtitle": "Reverse proxy on 32 processor cores",
        "baseline_label": "Baseline (feature off)",
        "feature_label": "With inspection enabled",
        "entries": [
            {"name": "my-engine", "subtitle": "built-in engine", "baseline": 1720114, "with_feature": 520178},
            {"name": "ServerA",   "subtitle": "external module", "baseline": 1244962, "with_feature":  12989},
            {"name": "ServerB",   "subtitle": "WASM plugin",     "baseline":  980410, "with_feature":  12613},
            {"name": "ServerC",   "subtitle": "C library",       "baseline":  633173, "with_feature":   7968},
            {"name": "ServerD",   "subtitle": "Go middleware",   "baseline":  210676, "with_feature":   9335},
        ],
    },
    "heatmap": {
        "filename": "matrix",
        "title": "Requests per second",
        "subtitle": "How many times faster my-engine is than the fastest competitor across 2 to 32 cores",
        "column_header": "Cores",
        "columns": [2, 4, 8, 16, 32],
        "groups": [
            {
                "title": "Inspection on",
                "loads": [
                    {"title": "Every request different", "cells": {"2": [14.2, "ahead"], "4": [18.5, "ahead"], "8": [24.1, "ahead"], "16": [35.0, "ahead"], "32": [40.0, "ahead"]}},
                    {"title": "Same request",            "cells": {"2": [11.0, "ahead"], "4": [15.8, "ahead"], "8": [21.4, "ahead"], "16": [29.7, "ahead"], "32": [49.2, "ahead"]}},
                ],
            },
            {
                "title": "Reverse proxy",
                "loads": [
                    {"title": "Every request different", "cells": {"2": [1.18, "ahead"], "4": [1.32, "ahead"], "8": [1.41, "ahead"], "16": [1.39, "ahead"], "32": [1.38, "ahead"]}},
                    {"title": "Few connections",         "cells": {"2": [0.99, "level"], "4": [1.12, "ahead"], "8": [1.19, "ahead"], "16": [1.24, "ahead"], "32": [1.21, "ahead"]}},
                    {"title": "64 KB responses",         "cells": {"2": [0.94, "behind"], "4": [1.05, "ahead"], "8": [1.22, "ahead"], "16": [1.48, "ahead"], "32": [1.51, "ahead"]}},
                ],
            },
            {
                "title": "Static files",
                "loads": [
                    {"title": "1 KB",  "cells": {"2": [1.35, "ahead"], "4": [1.62, "ahead"], "8": [1.95, "ahead"], "16": [2.10, "ahead"], "32": [2.45, "ahead"]}},
                    {"title": "64 KB", "cells": {"2": [1.10, "ahead"], "4": [1.25, "ahead"], "8": [1.44, "ahead"], "16": [1.80, "ahead"], "32": None}},
                ],
            },
            {
                "title": "Cache",
                "loads": [
                    {"title": "1 KB",        "cells": {"2": [2.30, "ahead"], "4": [2.85, "ahead"], "8": [3.40, "ahead"], "16": [4.10, "ahead"], "32": [4.60, "ahead"]}},
                    {"title": "1,000 pages", "cells": {"2": [1.85, "ahead"], "4": [2.15, "ahead"], "8": [2.90, "ahead"], "16": [3.55, "ahead"], "32": [4.12, "ahead"]}},
                ],
            },
        ],
    },
    "terminal": {
        "filename": "check",
        "command": "my-engine check /etc/nginx",
        "lines": [
            ["/etc/nginx is valid: 2 sites in 4 files.", "#4cc38a"],
            ["", ""],
            ["  api.example.com, *  https  app 10.0.0.7:8080", "#f5f6f8"],
            ["  shop.example.com    https  app shop", "#f5f6f8"],
            ["", ""],
            ["Notes:", "#f5f6f8"],
            ["  nginx.conf:8: cache \"shop\" is in memory (256MB)", "#ffc800"],
            ["", ""],
            ["Start it with: my-engine /etc/nginx", "#f5f6f8"],
        ],
    },
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate responsive dark-card README SVGs.")
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--input", type=Path, help="Path to JSON spec file")
    src.add_argument("--demo", action="store_true", help="Generate sample charts using built-in demo data")
    parser.add_argument("--out", type=Path, default=Path("docs/pictures"), help="Output directory (default: docs/pictures)")
    args = parser.parse_args()

    spec = DEMO_SPEC if args.demo else json.loads(args.input.read_text(encoding="utf-8"))
    subject = spec.get("subject", "my-engine")
    accent = spec.get("accent", DEFAULT_ACCENT)
    args.out.mkdir(parents=True, exist_ok=True)

    written = []
    for width, suffix in ((WIDE, ""), (PHONE, "-phone")):
        if "speed" in spec:
            name = f"{spec['speed'].get('filename', 'speed')}{suffix}.svg"
            (args.out / name).write_text(render_speed_chart(width, spec["speed"], subject, accent), encoding="utf-8")
            written.append(name)
        if "heatmap" in spec:
            name = f"{spec['heatmap'].get('filename', 'matrix')}{suffix}.svg"
            (args.out / name).write_text(render_heatmap(width, spec["heatmap"], accent), encoding="utf-8")
            written.append(name)
        if "terminal" in spec:
            name = f"{spec['terminal'].get('filename', 'check')}{suffix}.svg"
            (args.out / name).write_text(render_terminal(width, spec["terminal"], accent), encoding="utf-8")
            written.append(name)

    print(f"Generated {len(written)} SVG files in {args.out}/: {', '.join(sorted(written))}")


if __name__ == "__main__":
    main()
