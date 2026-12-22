#!/usr/bin/env python3
"""Validate jstack skills, frontmatter, playbooks, principles, Codex policies, and markdown links."""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
TOMETO_MODE = SKILLS_DIR / "tometo-mode" / "SKILL.md"
PLAYBOOKS_DIR = SKILLS_DIR / "tometo-mode" / "playbooks"

FRONTMATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")


def parse_frontmatter(path: Path) -> dict[str, str]:
    text = path.read_text(encoding="utf-8")
    m = FRONTMATTER_RE.match(text)
    if not m:
        return {}
    out: dict[str, str] = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def main() -> int:
    errors: list[str] = []

    # 1. Validate every skill directory
    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    if not skill_dirs:
        errors.append("No skill directories found in skills/")

    for skill_dir in skill_dirs:
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            errors.append(f"Missing SKILL.md in {skill_dir.relative_to(ROOT)}")
            continue
        fm = parse_frontmatter(skill_md)
        if not fm:
            errors.append(f"Missing YAML frontmatter in {skill_md.relative_to(ROOT)}")
            continue
        if fm.get("name") != skill_dir.name:
            errors.append(
                f"Frontmatter name mismatch in {skill_md.relative_to(ROOT)}: "
                f"expected {skill_dir.name!r}, got {fm.get('name')!r}"
            )
        if not fm.get("description"):
            errors.append(f"Missing description in {skill_md.relative_to(ROOT)}")
        if fm.get("disable-model-invocation") == "true":
            openai_yaml = skill_dir / "agents" / "openai.yaml"
            if not openai_yaml.exists():
                errors.append(f"Missing Codex policy {openai_yaml.relative_to(ROOT)}")

    # 2. Verify all required infrastructure playbooks exist
    required_playbooks = [
        "incident-triage",
        "incident-response",
        "rca-report",
        "database-design",
        "infra-design",
        "infra-develop",
        "infra-troubleshoot",
        "infra-maintain",
    ]
    for pb in required_playbooks:
        pb_path = PLAYBOOKS_DIR / f"{pb}.md"
        if not pb_path.exists():
            errors.append(f"Missing required playbook: {pb_path.relative_to(ROOT)}")

    # 3. Verify all playbooks (including lazy-loaded vendors/*) referenced in tometo-mode/SKILL.md exist
    tm_text = TOMETO_MODE.read_text(encoding="utf-8")
    for pb_name in re.findall(r"`((?:vendors/)?[a-z0-9-]+)`", tm_text.split("## Playbooks", 1)[1]):
        pb_path = PLAYBOOKS_DIR / f"{pb_name}.md"
        if not pb_path.exists():
            errors.append(f"Playbook listed in tometo-mode/SKILL.md does not exist: {pb_path.relative_to(ROOT)}")

    total_playbooks = len(list(PLAYBOOKS_DIR.rglob("*.md")))

    # 4. Verify all relative markdown links in key docs resolve
    for doc in [ROOT / "README.md", TOMETO_MODE, SKILLS_DIR / "tometo-help" / "SKILL.md"]:
        text = doc.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            rel = target.split("#", 1)[0]
            if not rel:
                continue
            resolved = (doc.parent / rel).resolve()
            if not resolved.exists():
                errors.append(f"Broken link in {doc.relative_to(ROOT)}: {target}")

    if errors:
        print(f"Validation failed with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1

    print(
        f"Validated {len(skill_dirs)} skills, {total_playbooks} playbooks (incl. vendors), "
        "Codex policies, and links: all passed."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
