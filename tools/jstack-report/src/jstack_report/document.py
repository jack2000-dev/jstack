"""Read a Markdown report source into plain data that the PDF template draws."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml
from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

from jstack_report.figures import TONES, ReportError, chart, flow, parse_flow

META_KEYS = {
    "title", "client", "type", "date", "author", "audience", "status", "status_text",
    "summary", "accent", "logo", "page", "lang", "allow",
}
BLOCKS = ("kpis", "steps", "timeline", "flow", "chart")
_MD = MarkdownIt("commonmark", {"html": False}).enable("table")
_ALERT_RE = re.compile(r"\A\[!(\w+)\]\s*")
_ALERTS = {"note": "info", "tip": "good", "important": "info", "warning": "warn", "caution": "bad", **{t: t for t in TONES}}


def split_source(source: str) -> tuple[dict[str, Any], str]:
    match = re.match(r"\A---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z", source, re.DOTALL)
    if not match:
        raise ReportError("start the report with a `---` header that sets at least `title`")
    try:
        meta = yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError as exc:
        raise ReportError(f"header is not valid YAML: {exc}") from None
    if not isinstance(meta, dict) or not meta.get("title"):
        raise ReportError("header needs a `title`")
    unknown = set(meta) - META_KEYS
    if unknown:
        raise ReportError(f"header has unknown key(s) {sorted(unknown)}; use {sorted(META_KEYS)}")
    meta.setdefault("audience", "external")
    if meta["audience"] not in {"external", "internal"}:
        raise ReportError("audience must be external or internal")
    if meta.get("status") and meta["status"] not in TONES:
        raise ReportError(f"status must be one of {', '.join(TONES)}")
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", str(meta.setdefault("accent", "#1f5fae"))):
        raise ReportError("accent must be a hex color such as '#1f5fae' (keep the quotes)")
    if meta.setdefault("page", "a4") not in {"a4", "letter"}:
        raise ReportError("page must be a4 or letter")
    return meta, match.group(2)


def rows(body: str, most: int, name: str) -> list[list[str]]:
    """Split `a | b | c` lines. Write a literal bar as `\\|`."""
    out = []
    for line in filter(None, (raw.strip() for raw in body.splitlines())):
        cells = [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]
        if len(cells) > most:
            raise ReportError(f"{name}: too many `|` parts in {line!r} (at most {most})")
        out.append(cells + [""] * (most - len(cells)))
    if not out:
        raise ReportError(f"{name}: empty block")
    return out


def _tone(value: str, name: str) -> str:
    if value and value not in TONES:
        raise ReportError(f"{name}: unknown mark {value!r}; use {', '.join(TONES)}")
    return value


def _runs(node: SyntaxTreeNode | None, **style: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for child in node.children if node else []:
        if child.type == "text":
            out.append({"t": child.content, **style})
        elif child.type == "code_inline":
            out.append({"t": child.content, **style, "c": True})
        elif child.type == "softbreak":
            out.append({"t": " ", **style})
        elif child.type == "hardbreak":
            out.append({"t": "\n", **style})
        elif child.type == "strong":
            out.extend(_runs(child, **{**style, "b": True}))
        elif child.type == "em":
            out.extend(_runs(child, **{**style, "i": True}))
        elif child.type == "link":
            out.extend(_runs(child, **{**style, "l": str(child.attrs["href"])}))
        elif child.type == "image":
            raise ReportError("put each image on its own line")
        else:
            out.extend(_runs(child, **style))
    return out


def inline(text: str) -> list[dict[str, Any]]:
    root = SyntaxTreeNode(_MD.parseInline(text))
    return _runs(root.children[0]) if root.children else []


def _block(node: SyntaxTreeNode, base: Path) -> list[dict[str, Any]]:
    kind = node.type
    if kind == "heading":
        return [{"k": "h", "lvl": int(node.tag[1]), "runs": _runs(node.children[0])}]
    if kind == "paragraph":
        content = node.children[0]
        if len(content.children) == 1 and content.children[0].type == "image":
            image = content.children[0]
            path = base / str(image.attrs["src"])
            if path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".svg"} or not path.exists():
                raise ReportError(f"image must be an existing local png, jpg, or svg: {path}")
            return [{"k": "image", "path": str(path.resolve()), "alt": image.content}]
        return [{"k": "p", "runs": _runs(content)}]
    if kind in {"bullet_list", "ordered_list"}:
        return [{
            "k": "list",
            "ordered": kind == "ordered_list",
            "start": int(node.attrs.get("start", 1)),
            "items": [_blocks(item, base) for item in node.children],
        }]
    if kind == "table":
        cells = [[(_runs(c.children[0]) if c.children else [], str(c.attrs.get("style", ""))) for c in row.children]
                 for part in node.children for row in part.children]
        align = [style.removeprefix("text-align:") or "left" for _, style in cells[0]]
        plain = [[runs for runs, _ in row] for row in cells]
        return [{"k": "table", "align": align, "widths": _widths(plain), "head": plain[0], "rows": plain[1:]}]
    if kind == "blockquote":
        inner = _blocks(node, base)
        tone = "info"
        if inner and inner[0]["k"] == "p" and inner[0]["runs"]:
            first = inner[0]["runs"][0]
            match = _ALERT_RE.match(first["t"])
            if match:
                tone = _ALERTS.get(match.group(1).lower(), "info")
                first["t"] = first["t"][match.end():]
        return [{"k": "note", "tone": tone, "body": inner}]
    if kind == "hr":
        return [{"k": "hr"}]
    if kind in {"fence", "code_block"}:
        name = (node.info or "").strip()
        return [_figure(name, node.content, base) if name in BLOCKS else {"k": "code", "text": node.content.rstrip("\n")}]
    raise ReportError(f"unsupported Markdown: {kind}")


def _widths(cells: list[list[list[dict[str, Any]]]]) -> list[int]:
    """0 fits the column to its text. Longer columns share the rest by text length."""
    longest = [max(sum(len(run["t"]) for run in cell) for cell in column) for column in zip(*cells)]
    if max(longest) <= 16:
        return [1] * len(longest)
    return [0 if n <= 16 else min(n, 60) for n in longest]


def _blocks(node: SyntaxTreeNode, base: Path) -> list[dict[str, Any]]:
    return [block for child in node.children for block in _block(child, base)]


def _figure(name: str, body: str, base: Path) -> dict[str, Any]:
    if name == "kpis":
        return {"k": "kpis", "items": [
            {"label": a, "value": b, "note": c, "tone": _tone(d, name)} for a, b, c, d in rows(body, 4, name)]}
    if name == "steps":
        return {"k": "steps", "items": [
            {"title": inline(a), "runs": inline(b), "who": c} for a, b, c in rows(body, 3, name)]}
    if name == "timeline":
        return {"k": "timeline", "items": [
            {"at": a, "runs": inline(b), "tone": _tone(c, name)} for a, b, c in rows(body, 3, name)]}
    if name == "flow":
        return flow(body)
    try:
        cfg = yaml.safe_load(body)
    except yaml.YAMLError as exc:
        raise ReportError(f"chart is not valid YAML: {exc}") from None
    return chart(cfg, base)


def parse(source: str, base: Path) -> dict[str, Any]:
    """Markdown source to `{meta, summary, blocks}`. Paths resolve from `base`."""
    meta, body = split_source(source)
    if meta.get("logo"):
        logo = Path(str(meta["logo"])).expanduser()
        logo = logo if logo.is_absolute() else base / logo
        if not logo.exists():
            raise ReportError(f"logo not found: {logo}")
        meta["logo"] = str(logo.resolve())
    meta["date"] = str(meta.get("date") or "")
    summary = [b for b in _blocks(SyntaxTreeNode(_MD.parse(str(meta.pop("summary", "") or ""))), base)]
    return {"meta": meta, "summary": summary, "blocks": _blocks(SyntaxTreeNode(_MD.parse(body)), base)}


def _table(head: list[str], body: list[list[str]]) -> str:
    escape = lambda c: str(c).replace("|", "\\|").replace("\n", " ")  # noqa: E731
    lines = ["| " + " | ".join(head) + " |", "|" + " --- |" * len(head)]
    return "\n".join(lines + ["| " + " | ".join(map(escape, row)) + " |" for row in body])


def _plain_block(match: re.Match[str]) -> str:
    name, body = match.group(1), match.group(2)
    if name == "kpis":
        return _table(["Measure", "Value", "Note"], [r[:3] for r in rows(body, 4, name)])
    if name == "timeline":
        return _table(["Time (UTC)", "Event"], [r[:2] for r in rows(body, 3, name)])
    if name == "steps":
        return "\n".join(
            f"{i}. **{a}**" + (f": {b}" if b else "") + (f" ({c})" if c else "")
            for i, (a, b, c) in enumerate(rows(body, 3, name), 1))
    if name == "flow":
        nodes, edges = parse_flow(body)
        ids = {n: f"n{i}" for i, n in enumerate(nodes)}
        lines = [f'  {ids[n]}["{n.replace(chr(34), chr(39))}"]' for n in nodes]
        lines += [f"  {ids[a]} -->{f'|{label}|' if label else ''} {ids[b]}" for a, b, label in edges]
        return "```mermaid\nflowchart LR\n" + "\n".join(lines) + "\n```"
    title = (yaml.safe_load(body) or {}).get("title") or "Chart"
    return f"*{title} (chart in the PDF version)*"


def to_markdown(source: str) -> str:
    """The same report as ordinary Markdown, for tickets and wikis."""
    meta, body = split_source(source)
    facts = [f"**{label}:** {meta[key]}" for key, label in
             (("client", "Prepared for"), ("type", "Type"), ("date", "Date"), ("author", "Author")) if meta.get(key)]
    parts = [f"# {meta['title']}", "  \n".join(facts), str(meta.get("summary") or "").strip()]
    parts.append(re.sub(rf"^```({'|'.join(BLOCKS)})\n(.*?)^```$", _plain_block, body.strip(), flags=re.DOTALL | re.MULTILINE))
    return "\n\n".join(p for p in parts if p) + "\n"
