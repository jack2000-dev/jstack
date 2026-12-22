"""Sanitization and redaction rules for external/client-facing incident and RCA reports."""

from __future__ import annotations

import re
from typing import Any

# Private RFC1918 IPv4 addresses
_PRIVATE_IP_RE = re.compile(
    r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}"
    r"|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3}"
    r"|192\.168\.\d{1,3}\.\d{1,3})\b"
)

# Internal cluster/host FQDNs and common internal node naming patterns
_INTERNAL_HOST_RE = re.compile(
    r"\b[a-zA-Z0-9-]+(?:\.[a-zA-Z0-9-]+)*\.(?:internal|local|svc\.cluster\.local|corp|lan)\b"
)

# Stack trace lines (Python, JS/Node, Go, Java)
_STACK_TRACE_RE = re.compile(
    r"(?:Traceback \(most recent call last\):[\s\S]*?(?=\n\n|\Z))"
    r"|(?:^\s*at\s+\S+\s+\([^)]+\)$)",
    re.MULTILINE,
)


def sanitize_for_external(text: str, redaction_cfg: dict[str, Any] | None = None) -> str:
    """Redact internal IPs, internal hostnames, stack traces, and custom patterns."""
    if not text:
        return text
    cfg = redaction_cfg or {}
    result = text

    if cfg.get("strip_internal_ips", True):
        result = _PRIVATE_IP_RE.sub("[redacted-ip]", result)

    if cfg.get("strip_internal_hostnames", True):
        result = _INTERNAL_HOST_RE.sub("[internal-host]", result)

    if cfg.get("strip_stack_traces", True):
        result = _STACK_TRACE_RE.sub("[stack trace omitted for external report]", result)

    for pattern in cfg.get("custom_patterns", []):
        result = re.sub(pattern, "[redacted]", result)

    return result
