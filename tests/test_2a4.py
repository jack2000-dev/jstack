#!/usr/bin/env python3
"""Unit tests for skills/2a4/scripts/render_2a4.py."""

from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "skills" / "2a4" / "scripts" / "render_2a4.py"
EXAMPLE = ROOT / "skills" / "2a4" / "templates" / "spec.example.json"

spec = importlib.util.spec_from_file_location("render_2a4", SCRIPT)
assert spec and spec.loader
render_2a4 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render_2a4)


class TestRender2A4(unittest.TestCase):
    def test_example_spec_validates_and_renders(self) -> None:
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        self.assertEqual(render_2a4.validate_spec(data), [])

        html_out = render_2a4.render_html(data)
        self.assertIn("sheet-portrait", html_out)
        self.assertIn("sheet-landscape", html_out)
        self.assertIn("@page portrait-page { size: A4 portrait;", html_out)
        self.assertIn("@page landscape-page { size: A4 landscape;", html_out)
        self.assertIn("Copy Answers for Agent", html_out)
        self.assertIn("Invoice Triage Bot", html_out)
        self.assertIn("PDF Parser", html_out)
        self.assertIn("fanout-svg", html_out)

    def test_missing_fields_reported(self) -> None:
        errors = render_2a4.validate_spec({"title": "Incomplete"})
        self.assertTrue(any("page0" in e for e in errors))
        self.assertTrue(any("page1" in e for e in errors))
        self.assertTrue(any("page2" in e for e in errors))

    def test_unknown_c4_edge_rejected(self) -> None:
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        data["page2"]["c4_edges"].append({"from": "missing", "to": "parser", "label": "bad"})
        errors = render_2a4.validate_spec(data)
        self.assertTrue(any("unknown node" in e for e in errors))

    def test_html_escaping(self) -> None:
        data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
        data["title"] = '<script>alert("xss")</script>'
        html_out = render_2a4.render_html(data)
        self.assertNotIn('<script>alert("xss")</script>', html_out)
        self.assertIn("&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;", html_out)

    def test_cli_check_and_render(self) -> None:
        check = subprocess.run(
            [sys.executable, str(SCRIPT), str(EXAMPLE), "--check"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(check.returncode, 0, check.stderr)

        with tempfile.TemporaryDirectory() as tmp:
            out_file = Path(tmp) / "out.html"
            run = subprocess.run(
                [sys.executable, str(SCRIPT), str(EXAMPLE), "--out", str(out_file)],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(run.returncode, 0, run.stderr)
            self.assertTrue(out_file.exists())
            self.assertGreater(out_file.stat().st_size, 5000)


if __name__ == "__main__":
    unittest.main()
