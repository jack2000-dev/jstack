#!/usr/bin/env python3
"""Render a 2A4 JSON spec into a self-contained two-A4 interactive HTML sheet.

Page 1: A4 Portrait (210mm x 297mm) — Page 0 intake, prerequisites, plan & stack,
        skills, agent fan-out plan, folder structure, and interactive Q&A.
Page 2: A4 Landscape (297mm x 210mm) — interactive drag-and-drop C4 architecture
        diagram, agent fan-out graph, and output preview.

Usage:
  python3 render_2a4.py spec.json --out 2a4-spec.html
  python3 render_2a4.py spec.json --check
"""

from __future__ import annotations

import argparse
import html
import json
import sys
from pathlib import Path
from typing import Any


def esc(value: Any) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def validate_spec(spec: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    if not isinstance(spec, dict):
        return ["Spec root must be a JSON object."]
    for key in ("title", "page0", "page1", "page2"):
        if key not in spec:
            errors.append(f"Missing required top-level key: {key}")

    p0 = spec.get("page0", {})
    if isinstance(p0, dict):
        for key in ("goal", "target", "constraints", "domain"):
            if not p0.get(key):
                errors.append(f"page0.{key} is required")
    else:
        errors.append("page0 must be an object")

    p1 = spec.get("page1", {})
    if isinstance(p1, dict):
        for key in ("needs_from_you", "plan_summary", "tech_stack", "skills", "agents", "folder_structure", "questions"):
            if key not in p1:
                errors.append(f"page1.{key} is required")
    else:
        errors.append("page1 must be an object")

    p2 = spec.get("page2", {})
    if isinstance(p2, dict):
        nodes = p2.get("c4_nodes", [])
        if not isinstance(nodes, list) or not nodes:
            errors.append("page2.c4_nodes must be a non-empty list")
        else:
            node_ids = {n.get("id") for n in nodes if isinstance(n, dict) and n.get("id")}
            for edge in p2.get("c4_edges", []):
                if edge.get("from") not in node_ids or edge.get("to") not in node_ids:
                    errors.append(f"page2.c4_edges references unknown node: {edge}")
    else:
        errors.append("page2 must be an object")

    return errors


def assign_c4_positions(nodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fill in clean default grid positions for any C4 node missing x/y."""
    positioned = []
    cols = 3
    for idx, raw in enumerate(nodes):
        node = dict(raw)
        if "x" not in node or "y" not in node:
            col = idx % cols
            row = idx // cols
            node["x"] = 40 + col * 230
            node["y"] = 45 + row * 145
        positioned.append(node)
    return positioned


def render_fanout_svg(agents: dict[str, Any]) -> str:
    workers = agents.get("workers") or []
    mode = agents.get("mode", "Single owner")
    count = agents.get("count", len(workers))

    width = 980
    height = 175
    parts = [
        f'<svg class="fanout-svg" viewBox="0 0 {width} {height}" role="img" aria-label="Agent fan-out topology">',
        "<defs>"
        '<marker id="fo-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        '<path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b"/>'
        "</marker>"
        "</defs>",
    ]

    # Orchestrator box (left)
    orch_x, orch_y, orch_w, orch_h = 16, 48, 175, 78
    parts.append(
        f'<rect x="{orch_x}" y="{orch_y}" width="{orch_w}" height="{orch_h}" rx="8" fill="#0f172a" stroke="#0f172a"/>'
        f'<text x="{orch_x + orch_w / 2}" y="{orch_y + 28}" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700">Orchestrator</text>'
        f'<text x="{orch_x + orch_w / 2}" y="{orch_y + 46}" text-anchor="middle" fill="#cbd5e1" font-size="9.5">{esc(mode[:26])}</text>'
        f'<text x="{orch_x + orch_w / 2}" y="{orch_y + 62}" text-anchor="middle" fill="#94a3b8" font-size="9">{esc(count)} worker(s)</text>'
    )

    # Gate box (right)
    gate_x, gate_y, gate_w, gate_h = 795, 48, 168, 78
    parts.append(
        f'<rect x="{gate_x}" y="{gate_y}" width="{gate_w}" height="{gate_h}" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>'
        f'<text x="{gate_x + gate_w / 2}" y="{gate_y + 30}" text-anchor="middle" fill="#065f46" font-size="11" font-weight="700">Verify &amp; Merge</text>'
        f'<text x="{gate_x + gate_w / 2}" y="{gate_y + 48}" text-anchor="middle" fill="#047857" font-size="9.5">Tests + real-surface check</text>'
        f'<text x="{gate_x + gate_w / 2}" y="{gate_y + 64}" text-anchor="middle" fill="#047857" font-size="9">Clean context handoff</text>'
    )

    # Workers in the middle
    display_workers = workers[:4] if workers else [{"name": "Single Owner", "slice": "End-to-end scope", "task": ""}]
    n = len(display_workers)
    w_x, w_w = 270, 445
    row_h = min(44, int((height - 20) / max(n, 1)) - 6)
    total_h = n * row_h + (n - 1) * 8
    start_y = (height - total_h) / 2

    for i, w in enumerate(display_workers):
        wy = start_y + i * (row_h + 8)
        mid_y = wy + row_h / 2
        w_name = str(w.get("name", f"Worker {i + 1}"))
        w_slice = str(w.get("slice", ""))
        parts.append(
            f'<path d="M {orch_x + orch_w} {orch_y + orch_h / 2} C {orch_x + orch_w + 35} {orch_y + orch_h / 2}, {w_x - 35} {mid_y}, {w_x - 4} {mid_y}" '
            'fill="none" stroke="#64748b" stroke-width="1.4" marker-end="url(#fo-arrow)"/>'
            f'<path d="M {w_x + w_w} {mid_y} C {w_x + w_w + 35} {mid_y}, {gate_x - 35} {gate_y + gate_h / 2}, {gate_x - 4} {gate_y + gate_h / 2}" '
            'fill="none" stroke="#64748b" stroke-width="1.4" marker-end="url(#fo-arrow)"/>'
            f'<rect x="{w_x}" y="{wy}" width="{w_w}" height="{row_h}" rx="6" fill="#eff6ff" stroke="#3b82f6" stroke-width="1.2"/>'
            f'<text x="{w_x + 12}" y="{wy + 16}" fill="#1e3a8a" font-size="10.5" font-weight="700">{esc(w_name)}</text>'
            f'<text x="{w_x + 12}" y="{wy + 31}" fill="#334155" font-size="9.5" font-family="ui-monospace, SFMono-Regular, Menlo, monospace">{esc(w_slice[:68])}</text>'
        )

    parts.append("</svg>")
    return "\n".join(parts)


def render_html(spec: dict[str, Any]) -> str:
    title = spec.get("title", "2A4 Spec Sheet")
    subtitle = spec.get("subtitle", "Two-A4 Spec Sheet")
    date = spec.get("date", "")
    status = spec.get("status", "Draft")

    p0 = spec["page0"]
    p1 = spec["page1"]
    p2 = spec["page2"]

    # Page 1: Needs from you
    needs_rows = []
    for idx, need in enumerate(p1.get("needs_from_you", [])):
        if isinstance(need, str):
            item, why, req = need, "", True
        else:
            item = need.get("item", "")
            why = need.get("why", "")
            req = need.get("required", True)
        badge = '<span class="pill pill-req">Required</span>' if req else '<span class="pill pill-opt">Optional</span>'
        needs_rows.append(
            f'<label class="check-row">'
            f'<input type="checkbox" data-need="{idx}" data-label="{esc(item)}">'
            f'<span><strong>{esc(item)}</strong> {badge}'
            f'{f" <span class=\"muted\">— {esc(why)}</span>" if why else ""}</span>'
            f"</label>"
        )

    # Page 1: Tech stack
    stack_rows = []
    for item in p1.get("tech_stack", []):
        stack_rows.append(
            f"<tr><td class=\"nowrap\"><strong>{esc(item.get('name', ''))}</strong></td>"
            f"<td>{esc(item.get('why', ''))}</td></tr>"
        )

    # Page 1: Skills
    skill_rows = []
    for item in p1.get("skills", []):
        skill_rows.append(
            f"<tr><td class=\"nowrap\"><code>{esc(item.get('name', ''))}</code></td>"
            f"<td>{esc(item.get('why', ''))}</td></tr>"
        )

    # Page 1: Agents
    agents = p1.get("agents", {})
    worker_rows = []
    for w in agents.get("workers", []):
        worker_rows.append(
            f"<li><strong>{esc(w.get('name', ''))}</strong> "
            f"<code>{esc(w.get('slice', ''))}</code> — {esc(w.get('task', ''))}</li>"
        )

    # Page 1: Folder structure
    folder_raw = p1.get("folder_structure", [])
    folder_text = "\n".join(folder_raw) if isinstance(folder_raw, list) else str(folder_raw)

    # Page 1: Questions
    question_blocks = []
    for idx, q in enumerate(p1.get("questions", []), start=1):
        qid = q.get("id", f"q{idx}")
        qtext = q.get("question", "")
        options = q.get("options", [])
        recommended = q.get("recommended", options[0] if options else "")
        qwhy = q.get("why", "")
        opt_html = []
        for opt in options:
            checked = " checked" if opt == recommended else ""
            opt_html.append(
                f'<label class="opt-pill">'
                f'<input type="radio" name="q_{esc(qid)}" value="{esc(opt)}"{checked}>'
                f'<span>{esc(opt)}</span>'
                f"</label>"
            )
        question_blocks.append(
            f'<div class="q-card" data-qid="{esc(qid)}" data-qtext="{esc(qtext)}">'
            f'<div class="q-title"><span class="q-num">Q{idx}</span> {esc(qtext)}</div>'
            f'{f"<div class=\"q-why\">{esc(qwhy)}</div>" if qwhy else ""}'
            f'<div class="opt-row">{"".join(opt_html)}</div>'
            f'<input class="q-custom" type="text" placeholder="Or type your answer / override..." data-custom="{esc(qid)}">'
            f"</div>"
        )

    # Page 2: C4 interactive data
    c4_nodes = assign_c4_positions(p2.get("c4_nodes", []))
    c4_edges = p2.get("c4_edges", [])
    c4_payload = json.dumps({"nodes": c4_nodes, "edges": c4_edges}).replace("</", "<\\/")

    # Page 2: Output preview
    preview = p2.get("output_preview", {})
    preview_title = preview.get("title", "Output preview")
    preview_lines = preview.get("lines", [])
    preview_text = "\n".join(preview_lines) if isinstance(preview_lines, list) else str(preview_lines)

    fanout_svg = render_fanout_svg(agents)

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — 2A4 Spec Sheet</title>
<style>
  :root {{
    --ink: #0f172a;
    --muted: #475569;
    --border: #cbd5e1;
    --soft: #f8fafc;
    --accent: #1d4ed8;
    --accent-soft: #eff6ff;
    --good: #047857;
    --warn: #b45309;
  }}
  * {{ box-sizing: border-box; }}
  body {{
    margin: 0;
    padding: 24px 16px 64px;
    background: #e2e8f0;
    color: var(--ink);
    font: 11.5px/1.42 -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  }}
  .toolbar {{
    position: sticky;
    top: 10px;
    z-index: 20;
    max-width: 297mm;
    margin: 0 auto 16px;
    padding: 8px 14px;
    background: #0f172a;
    color: #f8fafc;
    border-radius: 10px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    box-shadow: 0 8px 24px rgba(15, 23, 42, 0.2);
  }}
  .toolbar-title {{ font-weight: 700; font-size: 13px; }}
  .toolbar-actions {{ display: flex; gap: 8px; flex-wrap: wrap; }}
  .btn {{
    border: 1px solid #475569;
    background: #1e293b;
    color: #f8fafc;
    padding: 6px 11px;
    border-radius: 6px;
    font-size: 11.5px;
    font-weight: 600;
    cursor: pointer;
  }}
  .btn:hover {{ background: #334155; }}
  .btn-primary {{ background: #2563eb; border-color: #3b82f6; }}
  .btn-primary:hover {{ background: #1d4ed8; }}
  .toast {{ font-size: 11px; color: #86efac; margin-left: 6px; }}

  .sheet {{
    background: #ffffff;
    margin: 0 auto 24px;
    padding: 11mm 12mm;
    box-shadow: 0 10px 30px rgba(15, 23, 42, 0.14);
    border-radius: 4px;
    position: relative;
  }}
  .sheet-portrait {{
    width: 210mm;
    min-height: 297mm;
    page: portrait-page;
  }}
  .sheet-landscape {{
    width: 297mm;
    min-height: 210mm;
    page: landscape-page;
    break-before: page;
  }}

  .sheet-header {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    border-bottom: 2px solid var(--ink);
    padding-bottom: 7px;
    margin-bottom: 9px;
  }}
  .sheet-header h1 {{ margin: 0; font-size: 18px; letter-spacing: -0.02em; }}
  .sheet-header .sub {{ color: var(--muted); font-size: 11px; margin-top: 2px; }}
  .meta-right {{ text-align: right; font-size: 10.5px; color: var(--muted); }}
  .badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    background: var(--accent-soft);
    color: var(--accent);
    font-weight: 700;
    font-size: 10px;
    margin-bottom: 3px;
  }}

  .section {{ margin-bottom: 9px; }}
  .section-title {{
    font-size: 10.5px;
    font-weight: 800;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    color: var(--accent);
    border-bottom: 1px solid var(--border);
    padding-bottom: 2px;
    margin: 0 0 6px;
  }}

  .p0-grid {{
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 6px;
    background: var(--soft);
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 7px 9px;
  }}
  .p0-field label {{
    display: block;
    font-size: 9.5px;
    font-weight: 700;
    text-transform: uppercase;
    color: var(--muted);
    margin-bottom: 2px;
  }}
  .p0-field textarea {{
    width: 100%;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 4px 6px;
    font: inherit;
    font-size: 10.8px;
    resize: vertical;
    min-height: 32px;
    background: #ffffff;
    color: var(--ink);
  }}

  .two-col {{ display: grid; grid-template-columns: 1.15fr 0.85fr; gap: 10px; }}
  .two-col-eq {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}

  .check-row {{
    display: flex;
    gap: 6px;
    align-items: flex-start;
    margin-bottom: 4px;
    cursor: pointer;
  }}
  .check-row input {{ margin-top: 2px; }}
  .pill {{
    display: inline-block;
    font-size: 9px;
    font-weight: 700;
    padding: 0 5px;
    border-radius: 4px;
    vertical-align: middle;
  }}
  .pill-req {{ background: #fef3c7; color: var(--warn); }}
  .pill-opt {{ background: #f1f5f9; color: var(--muted); }}
  .muted {{ color: var(--muted); }}

  table {{ width: 100%; border-collapse: collapse; font-size: 10.8px; }}
  th, td {{
    text-align: left;
    padding: 3.5px 5px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
  }}
  th {{ font-size: 9.5px; text-transform: uppercase; color: var(--muted); }}
  .nowrap {{ white-space: nowrap; }}
  code {{
    font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
    font-size: 10px;
    background: #f1f5f9;
    padding: 1px 4px;
    border-radius: 3px;
  }}

  .plan-box {{
    background: var(--soft);
    border-left: 3px solid var(--accent);
    padding: 6px 8px;
    margin-bottom: 6px;
    font-size: 11px;
  }}
  .worker-list {{ margin: 4px 0 0; padding-left: 16px; }}
  .worker-list li {{ margin-bottom: 3px; font-size: 10.6px; }}

  pre.tree {{
    margin: 0;
    padding: 7px 9px;
    background: #0f172a;
    color: #e2e8f0;
    border-radius: 6px;
    font: 10px/1.38 ui-monospace, SFMono-Regular, Menlo, monospace;
    overflow-x: auto;
  }}

  .q-card {{
    border: 1px solid var(--border);
    border-radius: 6px;
    padding: 6px 8px;
    margin-bottom: 6px;
    background: #ffffff;
  }}
  .q-title {{ font-weight: 700; font-size: 11px; margin-bottom: 2px; }}
  .q-num {{
    display: inline-block;
    background: var(--accent);
    color: #fff;
    border-radius: 4px;
    padding: 0 5px;
    font-size: 9.5px;
    margin-right: 4px;
  }}
  .q-why {{ font-size: 10px; color: var(--muted); margin-bottom: 5px; }}
  .opt-row {{ display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 5px; }}
  .opt-pill {{
    display: inline-flex;
    align-items: center;
    gap: 4px;
    padding: 3px 7px;
    border: 1px solid var(--border);
    border-radius: 999px;
    font-size: 10.3px;
    background: var(--soft);
    cursor: pointer;
  }}
  .q-custom, .extra-box {{
    width: 100%;
    border: 1px solid var(--border);
    border-radius: 4px;
    padding: 4px 7px;
    font: inherit;
    font-size: 10.5px;
  }}
  .extra-box {{ min-height: 44px; resize: vertical; }}

  /* Page 2 Landscape visuals */
  .p2-grid {{
    display: grid;
    grid-template-columns: 1.55fr 0.95fr;
    gap: 10px;
    margin-bottom: 9px;
  }}
  .canvas-wrap {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: radial-gradient(#e2e8f0 1px, transparent 1px) 0 0 / 16px 16px, #ffffff;
    overflow: hidden;
    position: relative;
  }}
  .canvas-bar {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 5px 9px;
    background: var(--soft);
    border-bottom: 1px solid var(--border);
    font-size: 10.5px;
    font-weight: 700;
  }}
  .canvas-hint {{ font-weight: 400; color: var(--muted); font-size: 10px; }}
  #c4-svg {{ width: 100%; height: 340px; display: block; user-select: none; }}
  .c4-node {{ cursor: grab; }}
  .c4-node:active {{ cursor: grabbing; }}
  .c4-detail {{
    padding: 6px 9px;
    border-top: 1px solid var(--border);
    background: var(--soft);
    font-size: 10.5px;
    min-height: 30px;
  }}
  .preview-box {{
    border: 1px solid var(--border);
    border-radius: 8px;
    background: #0f172a;
    color: #e2e8f0;
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
  .preview-bar {{
    padding: 6px 10px;
    background: #1e293b;
    color: #cbd5e1;
    font-size: 10.5px;
    font-weight: 700;
    border-bottom: 1px solid #334155;
  }}
  .preview-box pre {{
    margin: 0;
    padding: 10px;
    font: 10.2px/1.48 ui-monospace, SFMono-Regular, Menlo, monospace;
    white-space: pre-wrap;
    flex: 1;
  }}
  .fanout-card {{
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 6px 10px;
    background: #ffffff;
  }}
  .fanout-svg {{ width: 100%; height: auto; display: block; }}

  .legend {{ display: flex; gap: 10px; flex-wrap: wrap; font-size: 9.8px; color: var(--muted); }}
  .dot {{ display: inline-block; width: 9px; height: 9px; border-radius: 2px; margin-right: 4px; vertical-align: middle; }}

  @page portrait-page {{ size: A4 portrait; margin: 0; }}
  @page landscape-page {{ size: A4 landscape; margin: 0; }}
  @media print {{
    body {{ background: #ffffff; padding: 0; }}
    .toolbar {{ display: none !important; }}
    .sheet {{ margin: 0; box-shadow: none; border-radius: 0; }}
    .btn-mini {{ display: none !important; }}
  }}
</style>
</head>
<body>

<div class="toolbar">
  <div>
    <span class="toolbar-title">2A4 Spec Sheet — {esc(title)}</span>
    <span id="toast" class="toast"></span>
  </div>
  <div class="toolbar-actions">
    <button class="btn btn-primary" onclick="copyAnswers()">Copy Answers for Agent</button>
    <button class="btn" onclick="resetLayout()">Reset Diagram</button>
    <button class="btn" onclick="window.print()">Print / Save 2×A4 PDF</button>
  </div>
</div>

<!-- PAGE 1: VERTICAL A4 (PORTRAIT) -->
<section class="sheet sheet-portrait" aria-label="Page 1: Plan and Q&A">
  <header class="sheet-header">
    <div>
      <h1>{esc(title)}</h1>
      <div class="sub">{esc(subtitle)}</div>
    </div>
    <div class="meta-right">
      <div class="badge">{esc(status)}</div><br>
      Page 1 of 2 (A4 Portrait) {f"· {esc(date)}" if date else ""}
    </div>
  </header>

  <div class="section">
    <h2 class="section-title">Page 0 — Intake Brief (editable)</h2>
    <div class="p0-grid">
      <div class="p0-field">
        <label for="p0-goal">Main Prompt / Goal</label>
        <textarea id="p0-goal">{esc(p0.get("goal", ""))}</textarea>
      </div>
      <div class="p0-field">
        <label for="p0-target">Target, Output, Users, Format</label>
        <textarea id="p0-target">{esc(p0.get("target", ""))}</textarea>
      </div>
      <div class="p0-field">
        <label for="p0-constraints">Constraints</label>
        <textarea id="p0-constraints">{esc(p0.get("constraints", ""))}</textarea>
      </div>
      <div class="p0-field">
        <label for="p0-domain">Your Domain &amp; Skills</label>
        <textarea id="p0-domain">{esc(p0.get("domain", ""))}</textarea>
      </div>
    </div>
  </div>

  <div class="section">
    <h2 class="section-title">What I Need From You</h2>
    {"".join(needs_rows) or '<div class="muted">No prerequisites needed before build.</div>'}
  </div>

  <div class="section">
    <h2 class="section-title">Brief System Plan &amp; Tech Stack</h2>
    <div class="plan-box">{esc(p1.get("plan_summary", ""))}</div>
    <div class="two-col-eq">
      <table>
        <thead><tr><th>Tech Stack</th><th>Why (one line)</th></tr></thead>
        <tbody>{"".join(stack_rows)}</tbody>
      </table>
      <table>
        <thead><tr><th>Skills to Use</th><th>Why (one line)</th></tr></thead>
        <tbody>{"".join(skill_rows)}</tbody>
      </table>
    </div>
  </div>

  <div class="section two-col">
    <div>
      <h2 class="section-title">Agent Fan-Out Plan ({esc(agents.get("count", 0))} workers)</h2>
      <div><strong>Mode:</strong> {esc(agents.get("mode", ""))}</div>
      <div class="muted" style="margin-top:2px">{esc(agents.get("why", ""))}</div>
      <ul class="worker-list">{"".join(worker_rows)}</ul>
    </div>
    <div>
      <h2 class="section-title">Folder Structure</h2>
      <pre class="tree">{esc(folder_text)}</pre>
    </div>
  </div>

  <div class="section">
    <h2 class="section-title">Questions &amp; Extra Requirements</h2>
    {"".join(question_blocks)}
    <label for="extra-req" style="display:block;font-weight:700;font-size:10.5px;margin:5px 0 3px;">Extra requirements or adjustments</label>
    <textarea id="extra-req" class="extra-box" placeholder="Add any extra requirements, scope changes, or constraints before saying go..."></textarea>
  </div>
</section>

<!-- PAGE 2: HORIZONTAL A4 (LANDSCAPE) -->
<section class="sheet sheet-landscape" aria-label="Page 2: Architecture Visuals">
  <header class="sheet-header">
    <div>
      <h1>{esc(title)} — Architecture &amp; Output Visuals</h1>
      <div class="sub">{esc(p2.get("c4_title", "C4 Architecture, Fan-Out Topology, and Output Preview"))}</div>
    </div>
    <div class="meta-right">
      <div class="badge">Visual Spec</div><br>
      Page 2 of 2 (A4 Landscape) {f"· {esc(date)}" if date else ""}
    </div>
  </header>

  <div class="p2-grid">
    <div class="canvas-wrap">
      <div class="canvas-bar">
        <span>C4 System &amp; Container Diagram</span>
        <span class="canvas-hint">Drag nodes to rearrange · Click a node for details</span>
      </div>
      <svg id="c4-svg" viewBox="0 0 700 340" role="img" aria-label="Interactive C4 diagram"></svg>
      <div class="c4-detail" id="c4-detail">
        <div class="legend">
          <span><i class="dot" style="background:#1e3a8a"></i>Person</span>
          <span><i class="dot" style="background:#2563eb"></i>Container / Service</span>
          <span><i class="dot" style="background:#0f766e"></i>Database</span>
          <span><i class="dot" style="background:#64748b"></i>External System</span>
          <span><i class="dot" style="background:#7c3aed"></i>Component</span>
        </div>
      </div>
    </div>

    <div class="preview-box">
      <div class="preview-bar">{esc(preview_title)}</div>
      <pre>{esc(preview_text)}</pre>
    </div>
  </div>

  <div class="fanout-card">
    <h2 class="section-title" style="margin-bottom:4px">Agent Fan-Out Topology (Context-Window Isolation)</h2>
    {fanout_svg}
  </div>
</section>

<script>
const C4_INITIAL = {c4_payload};
const KIND_STYLE = {{
  person:    {{ fill: "#1e3a8a", stroke: "#1e3a8a", text: "#ffffff", sub: "#bfdbfe", tag: "PERSON" }},
  system:    {{ fill: "#1d4ed8", stroke: "#1d4ed8", text: "#ffffff", sub: "#dbeafe", tag: "SYSTEM" }},
  container: {{ fill: "#eff6ff", stroke: "#2563eb", text: "#0f172a", sub: "#334155", tag: "CONTAINER" }},
  component: {{ fill: "#f5f3ff", stroke: "#7c3aed", text: "#0f172a", sub: "#4c1d95", tag: "COMPONENT" }},
  database:  {{ fill: "#f0fdfa", stroke: "#0f766e", text: "#0f172a", sub: "#115e59", tag: "DATABASE" }},
  external:  {{ fill: "#f1f5f9", stroke: "#64748b", text: "#0f172a", sub: "#475569", tag: "EXTERNAL" }}
}};
const NODE_W = 164;
const NODE_H = 68;

let c4State = JSON.parse(JSON.stringify(C4_INITIAL));

function svgEl(tag, attrs = {{}}) {{
  const el = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
  return el;
}}

function renderC4() {{
  const svg = document.getElementById("c4-svg");
  svg.innerHTML = "";
  const defs = svgEl("defs");
  const marker = svgEl("marker", {{
    id: "c4-arrow", viewBox: "0 0 10 10", refX: "9", refY: "5",
    markerWidth: "6", markerHeight: "6", orient: "auto-start-reverse"
  }});
  marker.appendChild(svgEl("path", {{ d: "M 0 1 L 10 5 L 0 9 z", fill: "#475569" }}));
  defs.appendChild(marker);
  svg.appendChild(defs);

  const edgeLayer = svgEl("g");
  const nodeLayer = svgEl("g");
  svg.appendChild(edgeLayer);
  svg.appendChild(nodeLayer);

  const byId = Object.fromEntries(c4State.nodes.map(n => [n.id, n]));

  for (const edge of c4State.edges) {{
    const a = byId[edge.from];
    const b = byId[edge.to];
    if (!a || !b) continue;
    const ax = a.x + NODE_W / 2, ay = a.y + NODE_H / 2;
    const bx = b.x + NODE_W / 2, by = b.y + NODE_H / 2;
    const dx = bx - ax, dy = by - ay;
    const dist = Math.hypot(dx, dy) || 1;
    const sx = ax + (dx / dist) * (NODE_W * 0.48);
    const sy = ay + (dy / dist) * (NODE_H * 0.48);
    const ex = bx - (dx / dist) * (NODE_W * 0.52);
    const ey = by - (dy / dist) * (NODE_H * 0.52);

    edgeLayer.appendChild(svgEl("line", {{
      x1: sx, y1: sy, x2: ex, y2: ey,
      stroke: "#475569", "stroke-width": "1.6", "marker-end": "url(#c4-arrow)"
    }}));
    if (edge.label) {{
      const mx = (sx + ex) / 2;
      const my = (sy + ey) / 2 - 4;
      const bg = svgEl("rect", {{
        x: mx - edge.label.length * 3.1 - 4, y: my - 9,
        width: edge.label.length * 6.2 + 8, height: 13,
        rx: "3", fill: "#ffffff", opacity: "0.9"
      }});
      const txt = svgEl("text", {{
        x: mx, y: my, "text-anchor": "middle",
        fill: "#334155", "font-size": "9.5", "font-weight": "600"
      }});
      txt.textContent = edge.label;
      edgeLayer.appendChild(bg);
      edgeLayer.appendChild(txt);
    }}
  }}

  for (const node of c4State.nodes) {{
    const st = KIND_STYLE[node.kind] || KIND_STYLE.container;
    const g = svgEl("g", {{ class: "c4-node", transform: `translate(${{node.x}}, ${{node.y}})` }});
    g.appendChild(svgEl("rect", {{
      width: NODE_W, height: NODE_H, rx: node.kind === "database" ? "16" : "8",
      fill: st.fill, stroke: st.stroke, "stroke-width": "1.6"
    }}));
    const tag = svgEl("text", {{ x: "10", y: "16", fill: st.sub, "font-size": "8", "font-weight": "800", "letter-spacing": "0.06em" }});
    tag.textContent = st.tag;
    const lbl = svgEl("text", {{ x: "10", y: "34", fill: st.text, "font-size": "12", "font-weight": "700" }});
    lbl.textContent = node.label || node.id;
    const tech = svgEl("text", {{ x: "10", y: "51", fill: st.sub, "font-size": "9.5" }});
    tech.textContent = node.tech || "";
    g.appendChild(tag);
    g.appendChild(lbl);
    g.appendChild(tech);

    g.addEventListener("pointerdown", (ev) => {{
      const detail = document.getElementById("c4-detail");
      const strong = document.createElement("strong");
      strong.textContent = node.label || node.id;
      const info = document.createTextNode(` (${{node.tech || node.kind}}): ${{node.desc || "No description."}}`);
      detail.replaceChildren(strong, info);
      const pt = svg.createSVGPoint();
      const toSvg = (e) => {{
        pt.x = e.clientX; pt.y = e.clientY;
        return pt.matrixTransform(svg.getScreenCTM().inverse());
      }};
      const start = toSvg(ev);
      const origX = node.x, origY = node.y;
      g.setPointerCapture(ev.pointerId);
      const onMove = (e) => {{
        const cur = toSvg(e);
        node.x = Math.max(8, Math.min(700 - NODE_W - 8, origX + (cur.x - start.x)));
        node.y = Math.max(8, Math.min(340 - NODE_H - 8, origY + (cur.y - start.y)));
        renderC4();
      }};
      const onUp = () => {{
        window.removeEventListener("pointermove", onMove);
        window.removeEventListener("pointerup", onUp);
      }};
      window.addEventListener("pointermove", onMove);
      window.addEventListener("pointerup", onUp);
    }});

    nodeLayer.appendChild(g);
  }}
}}

function resetLayout() {{
  c4State = JSON.parse(JSON.stringify(C4_INITIAL));
  renderC4();
  showToast("Diagram layout reset.");
}}

function showToast(msg) {{
  const el = document.getElementById("toast");
  el.textContent = msg;
  setTimeout(() => {{ if (el.textContent === msg) el.textContent = ""; }}, 3000);
}}

function copyAnswers() {{
  const lines = [
    "## 2A4 Review & Approval",
    "",
    "### Page 0 (Intake)",
    "- **Goal:** " + document.getElementById("p0-goal").value.trim(),
    "- **Target / Output:** " + document.getElementById("p0-target").value.trim(),
    "- **Constraints:** " + document.getElementById("p0-constraints").value.trim(),
    "- **Domain:** " + document.getElementById("p0-domain").value.trim(),
    "",
    "### Prerequisites Checked"
  ];
  document.querySelectorAll("input[data-need]").forEach(cb => {{
    lines.push(`- [${{cb.checked ? "x" : " "}}] ${{cb.dataset.label}}`);
  }});
  lines.push("", "### Answers");
  document.querySelectorAll(".q-card").forEach((card, i) => {{
    const qid = card.dataset.qid;
    const qtext = card.dataset.qtext;
    const selected = card.querySelector(`input[name="q_${{qid}}"]:checked`);
    const custom = card.querySelector(`input[data-custom="${{qid}}"]`).value.trim();
    const answer = custom || (selected ? selected.value : "(unanswered)");
    lines.push(`${{i + 1}}. **${{qtext}}** -> ${{answer}}`);
  }});
  const extra = document.getElementById("extra-req").value.trim();
  if (extra) {{
    lines.push("", "### Extra Requirements", extra);
  }}
  lines.push("", "Approved — go ahead and build.");
  const text = lines.join("\\n");
  if (navigator.clipboard && navigator.clipboard.writeText) {{
    navigator.clipboard.writeText(text).then(() => showToast("Copied answers to clipboard!"));
  }} else {{
    prompt("Copy your 2A4 answers:", text);
  }}
}}

renderC4();
</script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Render a 2A4 JSON spec into a two-A4 interactive HTML file.")
    parser.add_argument("spec", type=Path, help="Path to 2A4 JSON spec file")
    parser.add_argument("--out", type=Path, help="Output HTML path (defaults to <spec-stem>.html)")
    parser.add_argument("--check", action="store_true", help="Validate spec JSON only without writing HTML")
    args = parser.parse_args()

    try:
        data = json.loads(args.spec.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"Failed to read JSON from {args.spec}: {exc}", file=sys.stderr)
        return 1

    errors = validate_spec(data)
    if errors:
        print(f"{len(errors)} spec error(s):", *errors, sep="\n  - ", file=sys.stderr)
        return 1

    if args.check:
        print(f"OK: {args.spec} is valid.")
        return 0

    out_path = args.out or args.spec.with_suffix(".html")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(render_html(data), encoding="utf-8")
    print(f"Wrote {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
