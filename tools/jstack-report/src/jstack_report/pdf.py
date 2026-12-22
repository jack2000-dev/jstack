"""Compile a parsed report to PDF with Typst. No browser, LaTeX, or system package needed."""

from __future__ import annotations

import json
import shutil
import tempfile
from importlib.resources import files
from pathlib import Path
from typing import Any

import typst


def _localize(node: Any, folder: Path) -> Any:
    """Copy images beside the template, because Typst reads only below its root."""
    if isinstance(node, dict):
        out = {k: _localize(v, folder) for k, v in node.items()}
        for key in ("path", "logo"):
            if out.get(key):
                source = Path(out[key])
                name = f"img{len(list(folder.iterdir()))}{source.suffix.lower()}"
                shutil.copyfile(source, folder / name)
                out[key] = name
        return out
    if isinstance(node, list):
        return [_localize(v, folder) for v in node]
    return node


def render(document: dict[str, Any], out: Path, preview: bool = False) -> list[Path]:
    """Write the PDF, and with `preview` one PNG per page. Returns the files written."""
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        data = _localize(document, folder)
        (folder / "data.json").write_text(json.dumps(data), encoding="utf-8")
        template = folder / "report.typ"
        template.write_text(files("jstack_report").joinpath("report.typ").read_text(encoding="utf-8"), encoding="utf-8")
        out.write_bytes(typst.compile(str(template), root=tmp))
        if not preview:
            return [out]
        pages = typst.compile(str(template), root=tmp, format="png", ppi=80)
    written = [out]
    for number, page in enumerate(pages if isinstance(pages, list) else [pages], 1):
        path = out.with_name(f"{out.stem}-p{number}.png")
        path.write_bytes(page)
        written.append(path)
    return written
