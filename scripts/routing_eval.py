#!/usr/bin/env python3
"""Ask a real model where it would send each request in tests/routing.json, and score the answers.

Uses any command that reads a prompt on stdin and prints a reply. One call covers all cases:

    python3 scripts/routing_eval.py -- claude -p
    python3 scripts/routing_eval.py -- omp -p --no-session --no-tools
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skills" / "tometo-mode" / "SKILL.md"


def main() -> int:
    if "--" not in sys.argv or not sys.argv[sys.argv.index("--") + 1 :]:
        print(__doc__, file=sys.stderr)
        return 2
    command = sys.argv[sys.argv.index("--") + 1 :]
    cases = json.loads((ROOT / "tests" / "routing.json").read_text(encoding="utf-8"))["cases"]
    requests = "\n".join(f"{i}. {c['prompt']}" for i, c in enumerate(cases))
    prompt = f"""Below is a skill file, then a numbered list of separate requests from users. Do not do any of the work and use no tools.
For each request decide, from the skill file alone:
- "route": the one place you would go first, as the bare name from its Routes section, without folders or extension (for example "slo" or "cost"). Use "none" when the description says the skill should not start.
- "agents": how many sub-agents you would start before the first result is back.
Reply with only a JSON array of objects with "id", "route", and "agents", one per request.

<skill>
{SKILL.read_text(encoding="utf-8")}
</skill>

<requests>
{requests}
</requests>"""
    # An empty folder keeps the project's own instructions out of the answer.
    with tempfile.TemporaryDirectory() as folder:
        done = subprocess.run(command, input=prompt, capture_output=True, text=True, cwd=folder, timeout=600)
    match = re.search(r"\[\s*\{.*\}\s*\]", done.stdout, re.DOTALL)
    if done.returncode or not match:
        print(f"no usable reply (exit {done.returncode}):\n{done.stdout[-800:]}{done.stderr[-800:]}", file=sys.stderr)
        return 2
    answers = {a["id"]: a for a in json.loads(match.group(0))}
    wrong = 0
    for i, case in enumerate(cases):
        answer = answers.get(i, {})
        route = str(answer.get("route", "missing")).strip("/`")
        ok = route in case["route"] and int(answer.get("agents") or 0) <= case.get("max_agents", 4)
        if not ok:
            wrong += 1
            print(f"MISS  {case['prompt']}\n      expected {'/'.join(case['route'])}, got {route} with {answer.get('agents')} agent(s)")
    print(f"{len(cases) - wrong} of {len(cases)} requests routed as expected.")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
