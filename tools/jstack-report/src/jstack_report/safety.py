"""Find secrets and internal details in what a report would show.

A finding stops the build. Nothing is redacted silently, because a report full of
`[redacted]` marks still tells the client that something leaked, and a pattern list
never catches everything. The author rewrites the sentence instead.
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DEFAULT_CLIENTS_DIR = Path("~/.jstack/clients")

# Blocked for every audience, and `allow` cannot override them.
SECRETS = {
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
    "AWS access key": r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    "GitHub token": r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})",
    "Slack token": r"\bxox[abposr]-[A-Za-z0-9-]{10,}",
    "Google API key": r"\bAIza[A-Za-z0-9_-]{30,}",
    "JSON web token": r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.",
    "login inside a URL": r"\b[a-z][a-z0-9+.-]*://[^\s/:@]+:[^\s/@]+@",
}
# Blocked for every audience, but prose such as "password: rotated" can be allowed.
CREDENTIALS = {
    "credential value": r"(?i)\b(?:password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key)\b\s*[=:]\s*[^\s,;]{4,}",
}
# Blocked for external reports.
INTERNAL = {
    "IP address": r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    "internal host": r"(?i)\b[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:internal|local|localdomain|corp|lan|intra)\b",
    "cloud endpoint": r"(?i)\b[a-z0-9.-]+\.(?:amazonaws\.com|windows\.net|azure\.com|googleapis\.com|cloudapp\.net)\b",
    "server name": r"(?i)\b(?:ip-\d+-\d+-\d+-\d+|(?:db|sql|pg|postgres|mysql|redis|web|app|srv|node|vm|prod|stg)[a-z-]*\d+|[a-z]+(?:-[a-z0-9]+)*-0\d+)\b",
    "cloud account ID": r"\b\d{12}\b",
    "cloud resource name": r"\barn:aws[a-z-]*:\S+",
    "email address": r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b",
    "ticket ID": r"\b(?!(?:UTF|SHA|ISO|RFC|CVE|TLS|SSL|HTTP|AES|RSA|IEC|PCI|SOC|INC|SEV|GPT|COVID)-)[A-Z]{2,10}-\d{1,7}\b",
    "stack trace": r"Traceback \(most recent call last\)|(?m:^\s*at \S+\s?\([^)]*\)\s*$)|(?m:^\s*File \"[^\"]+\", line \d+)",
    "server path": r"(?<![\w.])/(?:etc|var|home|root|opt|usr|srv|mnt|app|data)/[\w./-]+",
}


@dataclass(frozen=True)
class Finding:
    kind: str
    match: str
    context: str

    def __str__(self) -> str:
        return f"{self.kind}: {self.match!r} in \"{self.context}\""


def _mask(text: str) -> str:
    """Hide every secret, so neither the terminal nor the agent's log keeps a copy."""
    for pattern in (*SECRETS.values(), *CREDENTIALS.values()):
        text = re.sub(pattern, lambda m: f"{m.group(0)[:4]}…", text)
    return text


def texts(node: Any) -> Iterator[str]:
    """Every string a reader could see, with styled runs joined back together."""
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for value in node.values():
            yield from texts(value)
    elif isinstance(node, (list, tuple)):
        if node and all(isinstance(n, dict) and "t" in n for n in node):
            yield "".join(n["t"] for n in node)
            yield from (n["l"] for n in node if "l" in n)
        else:
            for value in node:
                yield from texts(value)


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def client_terms(client: str, clients_dir: Path) -> dict[str, str]:
    """Patterns for other clients' names, plus this client's `Never in reports` list."""
    root = clients_dir.expanduser()
    if not root.is_dir():
        return {}
    own = _slug(client)
    others = [d.name for d in sorted(root.iterdir()) if d.is_dir() and _slug(d.name) != own]
    terms: dict[str, str] = {}
    if others:
        names = "|".join("[-_ ]?".join(map(re.escape, re.split(r"[-_ ]+", n))) for n in others)
        terms["another client's name"] = rf"(?i)\b(?:{names})\b"
    memory = next((d / "memory.md" for d in root.iterdir() if d.is_dir() and _slug(d.name) == own), None)
    if own and memory and memory.exists():
        section = re.search(r"^## Never in reports\s*\n(.*?)(?=^## |\Z)", memory.read_text(encoding="utf-8"), re.M | re.S)
        words = re.findall(r"^\s*[-*]\s+(.+?)\s*$", re.sub(r"<!--.*?-->", "", section.group(1), flags=re.S), re.M) if section else []
        if words:
            terms["on this client's never-in-reports list"] = rf"(?i)(?<!\w)(?:{'|'.join(map(re.escape, words))})(?!\w)"
    return terms


def scan(document: dict[str, Any], extra: dict[str, str] | None = None) -> list[Finding]:
    meta = document["meta"]
    allowed = {str(a) for a in meta.get("allow") or []}
    rules = [(k, p, True) for k, p in SECRETS.items()] + [(k, p, False) for k, p in CREDENTIALS.items()]
    if meta["audience"] == "external":
        rules += [(k, p, False) for k, p in {**INTERNAL, **(extra or {})}.items()]
    shown = {
        # Local paths and the allow list never reach the page.
        "meta": {k: v for k, v in meta.items() if k not in {"logo", "allow"}},
        "body": [document["summary"], [_visible(b) for b in document["blocks"]]],
    }
    findings: dict[tuple[str, str], Finding] = {}
    for text in texts(shown):
        secret_spans = [m.span() for _, pattern, hard in rules if hard or pattern in CREDENTIALS.values()
                        for m in re.finditer(pattern, text) if hard or m.group(0).strip() not in allowed]
        for kind, pattern, hard in rules:
            for match in re.finditer(pattern, text):
                value = match.group(0).strip()
                if not hard and value in allowed:
                    continue
                # A match inside a secret is already covered by the secret, and would reveal part of it.
                if any(a <= match.start() and match.end() <= b and (a, b) != match.span() for a, b in secret_spans):
                    continue
                # Mask the whole text before cutting it, so half a secret cannot slip through.
                before, after = _mask(text[: match.start()]), _mask(text[match.end() :])
                shown_value = _mask(value)
                context = " ".join(f"{before[-30:]}{shown_value}{after[:30]}".split())
                findings.setdefault((kind, value), Finding(kind, shown_value, context))
    return list(findings.values())


def _visible(block: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in block.items() if k != "path"}
