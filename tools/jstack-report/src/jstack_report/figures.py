"""Lay out charts and flow diagrams as simple shapes. The Typst template only draws them."""

from __future__ import annotations

import csv
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

WIDTH = 490.0
MAX_POINTS = 400
INK = "#374151"
MUTED = "#6b7280"
GRID = "#e5e7eb"
TONES = {"good": "#1a7f4b", "warn": "#b45309", "bad": "#b42318", "info": "#475569"}
SERIES = ["accent", "#d97706", "#0f766e", "#7c3aed", "#64748b"]

CHART_KEYS = {"type", "title", "unit", "x", "y", "series", "data", "threshold", "marks", "height"}


class ReportError(ValueError):
    """The report source is wrong. The message says what to change."""


def _text(x: float, y: float, w: float, text: str, **style: Any) -> dict[str, Any]:
    return {"k": "text", "x": x, "y": y, "w": w, "h": 12, "text": text, "align": "center", "size": 7.5, "color": MUTED, **style}


def _line(points: list[tuple[float, float]], color: str = GRID, width: float = 0.6, dash: bool = False) -> dict[str, Any]:
    return {"k": "line", "pts": points, "color": color, "width": width, "dash": dash}


def _rect(x: float, y: float, w: float, h: float, fill: str, **style: Any) -> dict[str, Any]:
    return {"k": "rect", "x": x, "y": y, "w": w, "h": h, "fill": fill, **style}


# --- charts ---------------------------------------------------------------


def _number(value: Any, where: str) -> float | None:
    if value is None or value == "":
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ReportError(f"chart: {value!r} in {where} is not a number") from None
    return number if math.isfinite(number) else None


def _load_series(cfg: dict[str, Any], base: Path) -> tuple[list[str], dict[str, list[float | None]]]:
    if "data" in cfg:
        path = base / str(cfg["data"])
        if not path.exists():
            raise ReportError(f"chart: data file not found: {path}")
        with path.open(newline="", encoding="utf-8-sig") as handle:
            rows = list(csv.DictReader(handle))
        ys = cfg.get("y")
        ys = ys if isinstance(ys, list) else [ys]
        for column in [cfg.get("x"), *ys]:
            if not rows or column not in rows[0]:
                raise ReportError(f"chart: column {column!r} not in {path.name}")
        return (
            [str(r[cfg["x"]]) for r in rows],
            {str(y): [_number(r[y], str(y)) for r in rows] for y in ys},
        )
    labels = [str(v) for v in cfg.get("x") or []]
    raw = cfg.get("series")
    if raw is None:
        raw = {str(cfg.get("title") or "value"): cfg.get("y") or []}
    if not isinstance(raw, dict):
        raise ReportError("chart: series must map a name to a list of numbers")
    series = {str(name): [_number(v, str(name)) for v in values] for name, values in raw.items()}
    for name, values in series.items():
        if not labels or len(values) != len(labels):
            raise ReportError(f"chart: series {name!r} has {len(values)} values for {len(labels)} x labels")
    return labels, series


def _ticks(low: float, high: float) -> list[float]:
    if high == low:
        high = low + 1
    span = high - low
    raw = span / 4
    magnitude = 10 ** math.floor(math.log10(raw))
    step = next(m * magnitude for m in (1, 2, 2.5, 5, 10) if m * magnitude >= raw * 0.999)
    first = math.floor(low / step + 1e-9)
    last = math.ceil(high / step - 1e-9)
    return [round(i * step, 10) for i in range(first, last + 1)]


def _fmt(value: float, unit: str = "") -> str:
    if abs(value) >= 1e9:
        text = f"{value / 1e9:.3g}B"
    elif abs(value) >= 1e6:
        text = f"{value / 1e6:.3g}M"
    elif abs(value) >= 1e4:
        text = f"{value / 1e3:.3g}k"
    else:
        text = f"{value:,.2f}".rstrip("0").rstrip(".")
    if not unit:
        return text
    if unit in "$€£¥฿":
        return f"-{unit}{text[1:]}" if text.startswith("-") else f"{unit}{text}"
    return f"{text}%" if unit == "%" else f"{text} {unit}"


def _time(label: str) -> datetime | None:
    # Bare numbers such as "2024" are categories, not dates.
    if not re.match(r"\d{4}-\d{2}", label):
        return None
    text = f"{label}-01" if re.fullmatch(r"\d{4}-\d{2}", label) else label
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed.replace(tzinfo=timezone.utc) if parsed.tzinfo is None else parsed.astimezone(timezone.utc)


def _thin(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Keep the lowest and highest point of each slice, so spikes survive."""
    if len(points) <= MAX_POINTS:
        return points
    size = math.ceil(len(points) / (MAX_POINTS / 2))
    kept: list[tuple[float, float]] = []
    for start in range(0, len(points), size):
        part = points[start : start + size]
        pair = {part.index(min(part, key=lambda p: p[1])), part.index(max(part, key=lambda p: p[1]))}
        kept.extend(part[i] for i in sorted(pair))
    return kept


def chart(cfg: Any, base: Path) -> dict[str, Any]:
    if not isinstance(cfg, dict):
        raise ReportError("chart: write it as `key: value` lines")
    unknown = set(cfg) - CHART_KEYS
    if unknown:
        raise ReportError(f"chart: unknown key(s) {sorted(unknown)}; use {sorted(CHART_KEYS)}")
    kind = cfg.get("type", "line")
    if kind not in {"line", "bar"}:
        raise ReportError(f"chart: type must be line or bar, not {kind!r}")
    labels, series = _load_series(cfg, base)
    values = [v for vs in series.values() for v in vs if v is not None]
    if not values:
        raise ReportError("chart: no numbers to plot")
    if len(series) > len(SERIES):
        raise ReportError(f"chart: at most {len(SERIES)} series stay readable; split it into two charts")

    threshold = cfg.get("threshold")
    if threshold is not None and not isinstance(threshold, dict):
        threshold = {"value": threshold, "label": "Target"}
    if threshold:
        threshold = {"value": _number(threshold.get("value"), "threshold"), "label": str(threshold.get("label", "Target"))}
        values.append(threshold["value"])

    unit = str(cfg.get("unit") or "")
    ticks = _ticks(min(0.0, *values), max(0.0, *values))
    horizontal = kind == "bar" and len(series) == 1 and (len(labels) > 8 or max(map(len, labels)) > 14)
    if horizontal:
        items, height = _bars_across(labels, next(iter(series.values())), ticks, unit, threshold)
    else:
        items, height = _plot(kind, labels, series, ticks, unit, threshold, cfg)
    names = list(series)
    return {
        "k": "canvas",
        "title": str(cfg.get("title") or ""),
        "alt": f"{kind} chart: {cfg.get('title') or ', '.join(names)}",
        "legend": [{"name": n, "color": SERIES[i]} for i, n in enumerate(names)] if len(names) > 1 else [],
        "w": WIDTH,
        "h": height,
        "items": items,
    }


def _bars_across(labels, values, ticks, unit, threshold) -> tuple[list[dict[str, Any]], float]:
    left, right, row = 150.0, 50.0, 18.0
    low, high = ticks[0], ticks[-1]
    height = row * len(labels) + 4
    scale = lambda v: left + (v - low) / (high - low) * (WIDTH - left - right)  # noqa: E731
    items = [_line([(scale(0), 0), (scale(0), height)], MUTED)]
    for i, (label, value) in enumerate(zip(labels, values)):
        y = i * row + 2
        items.append(_text(0, y + 2, left - 8, label, align="right", size=8, color=INK))
        if value is None:
            continue
        x0, x1 = sorted((scale(0), scale(value)))
        items.append(_rect(x0, y + 1, max(x1 - x0, 0.5), row - 6, SERIES[0]))
        items.append(_text(x1 + 4, y + 2, right + 20, _fmt(value, unit), align="left", color=INK))
    if threshold:
        x = scale(threshold["value"])
        items.append(_line([(x, 0), (x, height)], TONES["bad"], 0.9, True))
        items.append(_text(x - 60, height, 120, f"{threshold['label']} {_fmt(threshold['value'], unit)}", color=TONES["bad"]))
        height += 12
    return items, height


def _plot(kind, labels, series, ticks, unit, threshold, cfg) -> tuple[list[dict[str, Any]], float]:
    left, right, top, plot_h = 48.0, 14.0, 14.0, float(cfg.get("height") or 140)
    plot_w = WIDTH - left - right
    low, high = ticks[0], ticks[-1]
    bottom = top + plot_h
    ypos = lambda v: bottom - (v - low) / (high - low) * plot_h  # noqa: E731
    items: list[dict[str, Any]] = []
    for tick in ticks:
        items.append(_line([(left, ypos(tick)), (left + plot_w, ypos(tick))], MUTED if tick == 0 else GRID))
        items.append(_text(0, ypos(tick) - 6, left - 6, _fmt(tick, unit), align="right"))

    times = [_time(label) for label in labels]
    timed = kind == "line" and len(labels) > 1 and all(times)
    slot = plot_w / len(labels)
    if timed:
        begin, end = min(times), max(times)
        span = (end - begin).total_seconds() or 1.0
        place = lambda t: left + (t - begin).total_seconds() / span * plot_w  # noqa: E731
        xs = [place(t) for t in times]
        monthly = all(t.day == 1 and t.hour == t.minute == 0 for t in times)
        style = "%H:%M" if span <= 2 * 86400 else "%b %Y" if monthly or span > 300 * 86400 else "%d %b"
        stops = sorted(set(times))
        spaced = all((b - a).total_seconds() / span * plot_w >= 48 for a, b in zip(stops, stops[1:]))
        if not spaced:
            stops = [begin + timedelta(seconds=span * i / 5) for i in range(6)]
        for i, moment in enumerate(stops):
            x, last = place(moment), i == len(stops) - 1
            align = "left" if i == 0 else "right" if last else "center"
            offset = 0 if i == 0 else -60 if last else -30
            suffix = " UTC" if last and style == "%H:%M" else ""
            items.append(_text(x + offset, bottom + 5, 60, moment.strftime(style) + suffix, align=align))
    else:
        xs = [left + slot * (i + 0.5) for i in range(len(labels))]
        every = math.ceil(len(labels) / 12)
        for i in range(0, len(labels), every):
            items.append(_text(xs[i] - slot * every / 2, bottom + 5, slot * every, labels[i]))

    if kind == "bar":
        group = min(slot * 0.7, 46.0 * len(series))
        bar = group / len(series)
        for s, values in enumerate(series.values()):
            for i, value in enumerate(values):
                if value is None:
                    continue
                y0, y1 = sorted((ypos(0), ypos(value)))
                x = xs[i] - group / 2 + s * bar
                items.append(_rect(x, y0, bar * 0.92, max(y1 - y0, 0.5), SERIES[s]))
                if len(labels) * len(series) <= 12:
                    items.append(_text(x - 20, y0 - 11, bar * 0.92 + 40, _fmt(value, unit), color=INK))
    else:
        for s, values in enumerate(series.values()):
            run: list[tuple[float, float]] = []
            for x, value in [*sorted(zip(xs, values), key=lambda p: p[0]), (0.0, None)]:
                if value is not None:
                    run.append((x, ypos(value)))
                    continue
                # A gap in the data stays a gap in the line.
                if len(run) == 1:
                    items.append(_rect(run[0][0] - 1.5, run[0][1] - 1.5, 3, 3, SERIES[s]))
                elif run:
                    items.append(_line(_thin(run), SERIES[s], 1.6))
                run = []

    if threshold:
        y = ypos(threshold["value"])
        items.append(_line([(left, y), (left + plot_w, y)], TONES["bad"], 0.9, True))
        items.append(_text(left + 3, y - 11, 160, f"{threshold['label']} {_fmt(threshold['value'], unit)}", align="left", color=TONES["bad"]))
    for mark in cfg.get("marks") or []:
        at, label = str(mark.get("x")), str(mark.get("label", ""))
        if timed:
            moment = _time(at)
            x = place(moment) if moment else None
        else:
            x = xs[labels.index(at)] if at in labels else None
        if x is None or not left - 1 <= x <= left + plot_w + 1:
            raise ReportError(f"chart: mark x {at!r} is not on the x axis")
        items.append(_line([(x, top - 2), (x, bottom)], INK, 0.8, True))
        before = x > left + plot_w / 2
        items.append(_text(x - 123 if before else x + 3, top - 4, 120, label, align="right" if before else "left", color=INK))
    return items, bottom + 18


# --- flow diagrams --------------------------------------------------------


def parse_flow(body: str) -> tuple[dict[str, str], list[tuple[str, str, str]]]:
    """Read `A -> B: label` and `A !bad` lines into nodes (name to tone) and edges."""
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str, str]] = []
    for line in filter(None, (raw.strip() for raw in body.splitlines())):
        parts = [p.strip() for p in line.split("->")]
        label = ""
        if len(parts) > 1 and ": " in parts[-1]:
            parts[-1], label = (p.strip() for p in parts[-1].split(": ", 1))
        names = []
        for part in parts:
            match = re.fullmatch(r"(.+?)(?:\s+!(\w+))?", part)
            if not match:
                raise ReportError(f"flow: cannot read {line!r}; write `A -> B` or `A -> B: label`")
            name, tone = match.group(1), match.group(2)
            if tone and tone not in TONES:
                raise ReportError(f"flow: unknown mark !{tone}; use {', '.join('!' + t for t in TONES)}")
            nodes[name] = tone or nodes.get(name, "")
            names.append(name)
        edges.extend((a, b, label if i == len(names) - 2 else "") for i, (a, b) in enumerate(zip(names, names[1:])))
    if not nodes:
        raise ReportError("flow: empty diagram")
    return nodes, edges


def _layers(nodes: list[str], edges: list[tuple[str, str]]) -> dict[str, int]:
    """Longest-path layering. Edges that close a loop are ignored for placement."""
    state: dict[str, int] = {}
    children: dict[str, list[str]] = {n: [] for n in nodes}
    forward: list[tuple[str, str]] = []
    for a, b in edges:
        children[a].append(b)

    def visit(node: str) -> None:
        state[node] = 1
        for child in children[node]:
            if state.get(child) == 1:
                continue
            forward.append((node, child))
            if child not in state:
                visit(child)
        state[node] = 2

    for node in nodes:
        if node not in state:
            visit(node)
    layer = dict.fromkeys(nodes, 0)
    for _ in nodes:
        for a, b in forward:
            layer[b] = max(layer[b], layer[a] + 1)
    return layer


def flow(body: str) -> dict[str, Any]:
    nodes, edges = parse_flow(body)
    if len(nodes) > 16:
        raise ReportError(f"flow: {len(nodes)} boxes is too many to read; keep it to 16 or split it")
    layer = _layers(list(nodes), [(a, b) for a, b, _ in edges])
    count = max(layer.values()) + 1

    # Long edges get an invisible stop in each layer they cross, so they route around boxes.
    columns: list[list[str]] = [[] for _ in range(count)]
    for name in nodes:
        columns[layer[name]].append(name)
    links: list[tuple[str, str]] = []
    routes: list[tuple[list[str], str]] = []
    for index, (a, b, label) in enumerate(edges):
        path = [a]
        step = 1 if layer[b] >= layer[a] else -1
        for level in range(layer[a] + step, layer[b], step):
            stop = f"\0{index}.{level}"
            columns[level].append(stop)
            path.append(stop)
        path.append(b)
        links.extend(zip(path, path[1:]))
        routes.append((path, label))
    near: dict[str, set[str]] = {}
    for a, b in links:
        near.setdefault(a, set()).add(b)
        near.setdefault(b, set()).add(a)
    for sweep in range(6):
        order = range(1, count) if sweep % 2 == 0 else range(count - 2, -1, -1)
        for level in order:
            beside = columns[level - 1 if sweep % 2 == 0 else level + 1]
            rank = {n: i / max(len(beside) - 1, 1) for i, n in enumerate(beside)}
            own = {n: i / max(len(columns[level]) - 1, 1) for i, n in enumerate(columns[level])}

            def pull(name: str) -> float:
                seen = [rank[m] for m in near.get(name, ()) if m in rank]
                return sum(seen) / len(seen) if seen else own[name]

            columns[level].sort(key=pull)

    labelled = any(label for _, _, label in edges)
    across = count <= (4 if labelled else 5)
    widest = max(len(c) for c in columns)
    if across:
        gap = 62.0 if labelled else 30.0
        box_w = min((WIDTH - gap * (count - 1)) / count, 130.0)
    else:
        gap = 30.0 if labelled else 20.0
        box_w = min((WIDTH - 14 * (widest - 1)) / widest, 190.0)
    per_line = max(int((box_w - 12) / 4.5), 6)

    def lines(name: str) -> int:
        used, total = 0, 1
        for word in name.split():
            if used and used + 1 + len(word) > per_line:
                total, used = total + 1, 0
            used += len(word) + (1 if used else 0)
            total += (len(word) - 1) // per_line
        return total

    box_h = 14.0 + 10.5 * max(lines(n) for n in nodes)
    spot: dict[str, tuple[float, float]] = {}
    if across:
        height = widest * box_h + (widest - 1) * 14
        start = (WIDTH - count * box_w - (count - 1) * gap) / 2
        for level, column in enumerate(columns):
            for i, name in enumerate(column):
                spot[name] = (start + level * (box_w + gap) + box_w / 2, height * (i + 0.5) / len(column))
    else:
        height = count * box_h + (count - 1) * gap
        for level, column in enumerate(columns):
            for i, name in enumerate(column):
                spot[name] = (WIDTH * (i + 0.5) / len(column), level * (box_h + gap) + box_h / 2)

    items: list[dict[str, Any]] = []
    tags: list[dict[str, Any]] = []
    loop = 0
    for path, label in routes:
        a, b = path[0], path[-1]
        ahead = layer[b] > layer[a]
        if ahead:
            points = [spot[n] for n in path]
            (x0, y0), (x1, y1) = points[0], points[-1]
            if across:
                points[0], points[-1] = (x0 + box_w / 2, y0), (x1 - box_w / 2 - 1, y1)
            else:
                points[0], points[-1] = (x0, y0 + box_h / 2), (x1, y1 - box_h / 2 - 1)
        else:
            # A loop back runs along the outside, clear of the boxes.
            loop += 1
            (x0, y0), (x1, y1) = spot[a], spot[b]
            if across:
                rail = height + 6 + 12 * loop
                points = [(x0 + 6, y0 + box_h / 2), (x0 + 6, rail), (x1 - 6, rail), (x1 - 6, y1 + box_h / 2 + 1)]
            else:
                rail = max(p[0] for p in spot.values()) + box_w / 2 + 8 * loop
                points = [(x0 + box_w / 2, y0 + 4), (rail, y0 + 4), (rail, y1 - 4), (x1 + box_w / 2 + 1, y1 - 4)]
        items.append(_line(points, MUTED, 1.0))
        items.append(_arrow(points[-2], points[-1]))
        if label:
            mid = len(points) // 2
            (x0, y0), (x1, y1) = points[mid - 1], points[mid]
            wide = (gap - 6) if across and ahead else 110.0
            rows = max(1, math.ceil(len(label) * 3.8 / wide))
            tall = 9.0 * rows + 1
            tags.append(_text((x0 + x1) / 2 - wide / 2, (y0 + y1) / 2 - tall / 2, wide, label, size=7, h=tall, halo=True))
    if across and loop:
        height += 12 + 12 * loop
    for name, tone in nodes.items():
        x, y = spot[name]
        color = TONES.get(tone, "accent")
        items.append(_rect(x - box_w / 2, y - box_h / 2, box_w, box_h, "tint" if not tone else f"{color}14", stroke=color, radius=4))
        items.append(_text(x - box_w / 2 + 5, y - box_h / 2, box_w - 10, name, size=8.5, h=box_h, color=INK))
    return {
        "k": "canvas",
        "title": "",
        "alt": "Flow: " + "; ".join(f"{a} to {b}" for a, b, _ in edges),
        "legend": [],
        "w": WIDTH,
        "h": height,
        "items": items + tags,
    }


def _arrow(start: tuple[float, float], end: tuple[float, float]) -> dict[str, Any]:
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    wing = lambda turn: (end[0] - 6 * math.cos(angle + turn), end[1] - 6 * math.sin(angle + turn))  # noqa: E731
    return {"k": "fill", "pts": [end, wing(0.42), wing(-0.42)], "color": MUTED}
