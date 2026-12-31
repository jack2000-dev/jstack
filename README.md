# jstack

Skills that let an AI agent do infrastructure, database, and data work the way a careful senior engineer would. It works with any [Agent Skills](https://agentskills.io) harness, including Claude Code, omp, Codex, Antigravity, and OpenCode.

You describe the problem. [`/tometo-mode`](./skills/tometo-mode/SKILL.md) starts by itself, opens a playbook when it needs one, and stops for your approval before anything touches production.

```text
orders database is timing out since 14:00 UTC, client is Northwind. find out why.
```

## How it works

![jstack architecture. Your request goes to /tometo-mode, which loads the client's memory, opens at most the one playbook it needs, and uses 0 to 4 sub-agents. Reading and staging changes go ahead. Production changes wait for your approval. Reports pass a leak check, and you send them.](./docs/architecture.drawio.svg)

To change the diagram, open [`docs/architecture.drawio.svg`](./docs/architecture.drawio.svg) in [draw.io](https://www.drawio.com/). The image contains its own source.

## What it covers

| You need | It uses |
|---|---|
| A production problem fixed fast | [`/incident-triage`](./skills/incident-triage/SKILL.md): one read-only snapshot, one suspect layer, then a reversible fix. If the agent has no access, it guides you one step at a time |
| A slow, blocked, or full database | [`/database-troubleshoot`](./skills/database-troubleshoot/SKILL.md), with tested snapshots for PostgreSQL, MySQL, and SQL Server, and official documentation for the rest |
| A report for a client | [`/client-report`](./skills/client-report/SKILL.md) and [`/rca-report`](./skills/rca-report/SKILL.md): short PDFs with charts and diagrams, checked for leaked details |
| A tech stack | [`tech-selection`](./skills/tometo-mode/playbooks/tech-selection.md): compared from today's official documentation and prices |
| A data pipeline built, backfilled, or repaired | [`data-pipeline`](./skills/tometo-mode/playbooks/data-pipeline.md) |
| Infrastructure designed, built, released, maintained | [`/infra-architect`](./skills/infra-architect/SKILL.md), [`infra-develop`](./skills/tometo-mode/playbooks/infra-develop.md), [`progressive-delivery`](./skills/tometo-mode/playbooks/progressive-delivery.md), [`/infra-maintain`](./skills/infra-maintain/SKILL.md) |
| A lower bill, or the price of a change | [`cost.md`](./skills/tometo-mode/references/cost.md) |
| Reliability targets, runbooks, security review | [`/slo`](./skills/slo/SKILL.md), [`/runbook`](./skills/runbook/SKILL.md), [`/threat-model`](./skills/threat-model/SKILL.md) |
| A two-A4 visual spec sheet before building | [`/2a4`](./skills/2a4/SKILL.md): vertical plan, stack, skills, fan-out sub-agent plan, and Q&A + horizontal interactive C4 visuals and output preview |

It also carries engineering playbooks for bugs, features, refactoring, and pull requests. `/tometo-help` answers questions about all of it.

## How it stays safe

- **Production is read-only** until you approve one exact command, with its effect and its undo.
- **Safety does not rest on the agent behaving.** [`access.md`](./skills/incident-triage/references/access.md) sets up logins that cannot write.
- **Clients stay apart.** Each has its own memory in `~/.jstack/clients/<client>/memory.md`, outside your repositories. See [`client-memory.md`](./skills/tometo-mode/references/client-memory.md).
- **Client reports fail closed.** A secret, internal host, ticket ID, or another client's name stops the build. People's names and text inside images still need your eyes.
- **You send, not the agent.**

## Install

```bash
npx skills add jack2000-dev/jstack
```

Claude Code reads `~/.claude/skills/`. omp and most others read `~/.agents/skills/`. Install to both if you use both. Antigravity can also use `agy plugin install https://github.com/jack2000-dev/jstack`.

For PDF reports, install the report tool once. It needs [`uv`](https://docs.astral.sh/uv/) and no browser or LaTeX:

```bash
uv tool install "git+https://github.com/jack2000-dev/jstack.git#subdirectory=tools/jstack-report"
```

Optional: `/setup-jstack` sets which model each role uses. Without it, every role uses your current model.

## Reports

```bash
# Any report, from a short Markdown file
jstack-report build tools/jstack-report/examples/health-check.md --out /tmp/health-check.pdf --preview

# Internal postmortem and client version of one incident
cd tools/jstack-report/examples
jstack-report generate --incident incident.json --timeline timeline.csv --telemetry telemetry.csv --audience both --out-dir /tmp/rca
```

## Development

```bash
python3 scripts/validate_jstack.py                                  # structure, links, routes, policies
(cd tools/jstack-report && uv run --extra dev pytest)               # report tool
python3 scripts/routing_eval.py -- claude -p                        # does a request reach the right playbook? uses your model
```

After adding or removing a skill, run `python3 scripts/codex-policy.py`.

## Attribution

jstack is built on [`pstack`](https://github.com/backnotprop/pstack) by Lauren Tan (`@poteto`). The SLO, runbook, threat-model, progressive-delivery, connectivity, Kubernetes security, on-call handoff, and secrets material is adapted from [`wshobson/agents`](https://github.com/wshobson/agents) by Seth Hobson. Both are under the MIT License. See [`LICENSE`](./LICENSE).
