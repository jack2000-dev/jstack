---
name: tometo-help
description: Guides users through jstack setup, /tometo-mode, and picking the infrastructure or engineering skill, playbook, or principle for a task. Type /tometo-help with a question.
disable-model-invocation: true
---

# Tometo help

Answer the user's question about `jstack`, hand them a prompt they can send, and link the file the answer came from. For a help question, don't start the work.

A message that asks for work (e.g. "use jstack to triage this outage") is not a help question. Read [`tometo-mode`](../tometo-mode/SKILL.md) and execute the work under it.

## Quick Skill Map

| The user wants to | Skill |
|---|---|
| Run any rigorous infrastructure or engineering task (auto-picks playbook, sub-agent count, what/when/where/how) | [`/tometo-mode`](../tometo-mode/SKILL.md) |
| Triage an active production outage or alert (SEV1–SEV4, 3–4 parallel scouts, mitigation-first) | [`/incident-triage`](../incident-triage/SKILL.md) |
| Run structured incident command, live UTC timeline, comms, or design a custom incident response format | [`/incident-response`](../incident-response/SKILL.md) |
| Generate an Internal or External (Client) RCA report in Markdown or PDF (`pdf_oxide` + `polars`) | [`/rca-report`](../rca-report/SKILL.md) |
| Design schemas, indexes, query plans, or zero-downtime migrations (Postgres, MySQL, SQL Server, and others) | [`/database-design`](../database-design/SKILL.md) |
| Architect cloud/network/compute/HA/DR/security/FinOps infrastructure | [`/infra-architect`](../infra-architect/SKILL.md) |
| Troubleshoot Linux, DNS/TLS/network, Kubernetes, containers, storage, or distributed systems (USE/RED) | [`/infra-troubleshoot`](../infra-troubleshoot/SKILL.md) |
| Run Day-2 maintenance (upgrades, patching, secret/cert rotation, DR drills, canary waves) | [`/infra-maintain`](../infra-maintain/SKILL.md) |
| Configure per-role models and reasoning budget | [`/setup-jstack`](../setup-jstack/SKILL.md) |
| Know what a diff or infra change could break outside itself | [`/blast-radius`](../blast-radius/SKILL.md) |
| Get competing designs or implementations merged into the best one | [`/arena`](../arena/SKILL.md) |
| Run parallel fan-out checks or bounded fleet waves | [`/swarm`](../swarm/SKILL.md) |
| Have different models adversarially review a diff, migration, or RCA | [`/interrogate`](../interrogate/SKILL.md) |
| Clean AI tells out of prose, comms, or RCA reports | [`/unslop`](../unslop/SKILL.md) |
| Write docs, RFCs, runbooks, PR descriptions, or RCA narratives to a standard | [`/technical-writing`](../technical-writing/SKILL.md) |
| Plan or run a large cross-cutting task | [`/figure-it-out`](../figure-it-out/SKILL.md) |

## Playbooks inside `/tometo-mode`

- **Infrastructure & Operations:** `incident-triage`, `incident-response`, `rca-report`, `database-design`, `infra-design`, `infra-develop`, `infra-troubleshoot`, `infra-maintain`
- **Engineering & Delivery:** `investigation`, `bug-fix`, `perf-issue`, `hillclimb`, `runtime-forensics`, `trace-forensics`, `feature`, `refactoring`, `prototype`, `visual-parity`, `authoring-a-skill`, `eval`, `babysit`, `shipping`, `autonomous-run`, `autopilot-full`, `autopilot-stack`, `session-pickup`, `pause-safely`, `multi-phase-plan`, `worktree-cleanup`, `opening-a-pr`

## Setup

1. Install with `npx skills add jack2000-dev/jstack` or `agy plugin install https://github.com/jack2000-dev/jstack`.
2. Run `/setup-jstack` to pick your reasoning budget and per-role models.
3. Start any infrastructure or engineering task with `/tometo-mode`.
