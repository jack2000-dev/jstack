"""Command line for jstack-report."""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

from jstack_report.document import parse, to_markdown
from jstack_report.figures import ReportError
from jstack_report.incident import EXTERNAL_SECTIONS, INTERNAL_SECTIONS, build_source
from jstack_report.pdf import render
from jstack_report.safety import DEFAULT_CLIENTS_DIR, client_terms, scan


class Blocked(Exception):
    """The report would show something it must not."""


def _prepare(source: str, base: Path, args: argparse.Namespace, patterns: list[str] | None = None) -> dict[str, Any]:
    document = parse(source, base)
    extra = client_terms(str(document["meta"].get("client") or ""), Path(args.clients_dir))
    extra |= {f"custom pattern {p}": p for p in patterns or []}
    findings = scan(document, extra)
    if findings:
        lines = "\n".join(f"  - {f}" for f in findings)
        raise Blocked(
            f"Blocked: {len(findings)} item(s) must not be in this {document['meta']['audience']} report. Nothing was written.\n"
            f"{lines}\nRewrite the text. If an item is safe for this reader, add its exact text to `allow:` "
            "(secrets cannot be allowed)."
        )
    return document


def _write(jobs: list[tuple[str, dict[str, Any], Path]], args: argparse.Namespace) -> None:
    for source, document, stem in jobs:
        stem.parent.mkdir(parents=True, exist_ok=True)
        if args.format in {"md", "both"}:
            path = stem.with_name(stem.name + ".md")
            path.write_text(to_markdown(source), encoding="utf-8")
            print(path)
        if args.format in {"pdf", "both"}:
            for path in render(document, stem.with_name(stem.name + ".pdf"), args.preview):
                print(path)
        if document["meta"]["audience"] == "external":
            allowed = document["meta"].get("allow")
            if allowed:
                print(f"Allowed by the author: {', '.join(map(str, allowed))}")
            print("Before sending: read it once for people's names and anything a pattern cannot catch, such as text inside images.")


def _cmd_build(args: argparse.Namespace) -> None:
    path = Path(args.source)
    source = path.read_text(encoding="utf-8")
    document = _prepare(source, path.parent, args)
    out = Path(args.out) if args.out else path.with_suffix("")
    stem = out.with_suffix("") if out.suffix in {".pdf", ".md"} else out
    if args.format in {"md", "both"} and stem.with_name(stem.name + ".md").resolve() == path.resolve():
        raise ReportError("the Markdown output would overwrite the source; set --out")
    _write([(source, document, stem)], args)


def _cmd_generate(args: argparse.Namespace) -> None:
    incident = json.loads(Path(args.incident).read_text(encoding="utf-8"))
    custom = json.loads(Path(args.template).read_text(encoding="utf-8")) if args.template else {}
    base = Path(args.template or args.incident).parent
    slug = re.sub(r"[^a-z0-9]+", "-", str(incident.get("incident_id") or "incident").lower()).strip("-")
    patterns = (custom.get("redaction") or {}).get("custom_patterns")
    jobs = []
    for audience in ("internal", "external") if args.audience == "both" else (args.audience,):
        source = build_source(
            incident, audience,
            Path(args.timeline) if args.timeline else None,
            Path(args.telemetry) if args.telemetry else None,
            custom,
        )
        jobs.append((source, _prepare(source, base, args, patterns), Path(args.out_dir) / f"{slug}-rca-{audience}"))
    _write(jobs, args)


def _cmd_init_format(args: argparse.Namespace) -> None:
    spec = {
        "name": args.name,
        "audience": args.audience,
        "organization": args.organization,
        "title_template": "{title}",
        "severities": [
            {"code": "SEV1", "label": "Critical", "update_cadence_minutes": 15},
            {"code": "SEV2", "label": "High", "update_cadence_minutes": 30},
            {"code": "SEV3", "label": "Medium", "update_cadence_minutes": 120},
            {"code": "SEV4", "label": "Low", "update_cadence_minutes": 1440},
        ],
        "sections": EXTERNAL_SECTIONS if args.audience == "external" else INTERNAL_SECTIONS,
        "redaction": {"custom_patterns": []},
        "pdf": {"page_size": "a4", "accent_color": "#1f5fae"},
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")
    print(out)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="jstack-report", description="Build client-ready PDF reports from short Markdown or incident JSON.")
    sub = parser.add_subparsers(dest="command", required=True)

    output = argparse.ArgumentParser(add_help=False)
    output.add_argument("--format", choices=["md", "pdf", "both"], default="pdf")
    output.add_argument("--preview", action="store_true", help="also write one small PNG per page, to check the layout")
    output.add_argument("--clients-dir", default=str(DEFAULT_CLIENTS_DIR), help="client memory folder, used to block other clients' names")

    build = sub.add_parser("build", parents=[output], help="build any report from a Markdown source")
    build.add_argument("source")
    build.add_argument("--out", help="output path; defaults to the source path with .pdf")
    build.set_defaults(func=_cmd_build)

    gen = sub.add_parser("generate", parents=[output], help="build an incident report from incident.json")
    gen.add_argument("--incident", required=True)
    gen.add_argument("--timeline", help=".csv, .json, or .parquet")
    gen.add_argument("--telemetry", help=".csv, .json, or .parquet")
    gen.add_argument("--template", help="custom format JSON")
    gen.add_argument("--audience", choices=["internal", "external", "both"], required=True)
    gen.add_argument("--out-dir", required=True)
    gen.set_defaults(func=_cmd_generate)

    fmt = sub.add_parser("init-format", help="write a starter custom incident format")
    fmt.add_argument("--name", required=True)
    fmt.add_argument("--audience", choices=["internal", "external"], default="internal")
    fmt.add_argument("--organization", default="")
    fmt.add_argument("--out", required=True)
    fmt.set_defaults(func=_cmd_init_format)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        args.func(args)
    except Blocked as exc:
        print(exc, file=sys.stderr)
        return 3
    except (ReportError, FileNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
