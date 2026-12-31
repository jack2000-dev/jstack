#!/usr/bin/env python3
"""Check that every skill loads, every reference resolves, and only tometo-mode starts itself."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / "skills"
MODE = SKILLS / "tometo-mode"
AUTO_START = {"tometo-mode"}

FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
MODEL_ID = re.compile(r"\b(?:claude-(?:opus|sonnet|haiku|fable)|gemini-\d|gpt-\d)[\w.-]*")
# Harness commands, placeholders, and URL paths that look like a jstack skill.
NOT_SKILLS = {"loop", "name", "ping"}


def frontmatter(path: Path) -> dict[str, str]:
    match = FRONTMATTER.match(path.read_text(encoding="utf-8"))
    pairs = (line.split(":", 1) for line in match.group(1).splitlines() if ":" in line) if match else ()
    return {k.strip(): v.strip().strip('"') for k, v in pairs}


def check_skills(errors: list[str]) -> set[str]:
    names = set()
    for folder in sorted(p for p in SKILLS.iterdir() if p.is_dir()):
        names.add(folder.name)
        skill = folder / "SKILL.md"
        if not skill.exists():
            errors.append(f"{folder.name}: no SKILL.md")
            continue
        meta = frontmatter(skill)
        if meta.get("name") != folder.name:
            errors.append(f"{folder.name}: frontmatter name is {meta.get('name')!r}")
        if not 1 <= len(meta.get("description", "")) <= 1024:
            errors.append(f"{folder.name}: description must be 1 to 1024 characters")
        manual = meta.get("disable-model-invocation") == "true"
        if manual == (folder.name in AUTO_START):
            errors.append(f"{folder.name}: only {sorted(AUTO_START)} may start without being called")
        if manual and not (folder / "agents" / "openai.yaml").exists():
            errors.append(f"{folder.name}: no Codex policy, run scripts/codex-policy.py")
    return names


def check_references(errors: list[str], skills: set[str]) -> int:
    principles = {p.stem for p in (MODE / "principles").glob("*.md")}
    playbooks = {str(p.relative_to(MODE / "playbooks").with_suffix("")) for p in (MODE / "playbooks").rglob("*.md")}
    docs = [ROOT / "README.md", *sorted(ROOT.glob("agents/*.md")), *sorted(SKILLS.rglob("*.md"))]
    for doc in docs:
        text = doc.read_text(encoding="utf-8")
        name = doc.relative_to(ROOT)
        for target in LINK.findall(text):
            path = target.split("#", 1)[0]
            if path and not re.match(r"[a-z]+:", path) and not (doc.parent / path).exists():
                errors.append(f"{name}: broken link {target}")
        for ref in set(re.findall(r"\bprinciple-[a-z][a-z-]*[a-z]", text)) - principles:
            errors.append(f"{name}: no principle {ref}")
        for ref in set(re.findall(r"`playbooks/([a-z0-9/-]+)\.md`", text)) - playbooks:
            errors.append(f"{name}: no playbook {ref}")
        for ref in set(re.findall(r"`(?:\.\./tometo-mode/)?(references/[\w-]+\.md)`", text)):
            if not (doc.parent / ref).exists() and not (MODE / ref).exists():
                errors.append(f"{name}: no file {ref}")
        # Tab-separated lines are sample logs, not instructions.
        for ref in set(re.findall(r"(?:^|[\s`(])((?:\.\./[a-z-]+/)?scripts/[\w/.-]*\w)", re.sub(r"(?m)^.*\t.*$", "", text))):
            if not any((base / ref).exists() for base in (doc.parent, ROOT)):
                errors.append(f"{name}: no script {ref}")
        for ref in set(re.findall(r"`/([a-z0-9][a-z0-9-]+)`", text)) - skills - NOT_SKILLS:
            errors.append(f"{name}: no skill /{ref}")
        for ref in set(MODEL_ID.findall(text)):
            errors.append(f"{name}: names the model {ref}; say `your fast tier` or `the parent model`")
    return len(docs)


def routes() -> set[str]:
    """Every destination named in the Routes section of tometo-mode."""
    section = (MODE / "SKILL.md").read_text(encoding="utf-8").split("## Routes", 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"`(?:\.\./|playbooks/|references/|/)?([a-z0-9][a-z0-9/-]*?[a-z0-9])(?:/SKILL)?(?:\.md)?`", section)) - {"playbooks"}


def check_routes(errors: list[str], skills: set[str]) -> None:
    listed = routes()
    playbooks = {str(p.relative_to(MODE / "playbooks").with_suffix("")) for p in (MODE / "playbooks").rglob("*.md")}
    for name in sorted(listed - skills - playbooks - {"cost"}):
        errors.append(f"tometo-mode routes to {name}, which does not exist")
    for name in sorted(playbooks - listed):
        errors.append(f"playbook {name} is not listed in tometo-mode, so nothing can reach it")
    for case in json.loads((ROOT / "tests" / "routing.json").read_text(encoding="utf-8"))["cases"]:
        for name in case["route"]:
            if name not in listed | {"none"}:
                errors.append(f"tests/routing.json expects {name}, which tometo-mode does not list")


def main() -> int:
    errors: list[str] = []
    skills = check_skills(errors)
    docs = check_references(errors, skills)
    check_routes(errors, skills)
    if errors:
        print(f"{len(errors)} problem(s):", *errors, sep="\n  - ", file=sys.stderr)
        return 1
    print(f"OK: {len(skills)} skills, {docs} documents, {len(routes())} routes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
