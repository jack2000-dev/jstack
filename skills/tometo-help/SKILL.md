---
name: tometo-help
description: Guides users through jstack setup, /tometo-mode, and picking the skill or playbook for a task. Type /tometo-help with a question.
disable-model-invocation: true
---

# Tometo help

Answer the question about jstack, give the user a prompt they can send, and link the file the answer came from. Do not start the work.

A message that asks for work, such as "use jstack to triage this outage", is not a help question. Read [`tometo-mode`](../tometo-mode/SKILL.md) and do the work under it.

## The short answer

Describe the problem in plain words. [`/tometo-mode`](../tometo-mode/SKILL.md) starts by itself for infrastructure, database, data, and client-report work, and picks everything else. Type `/tometo-mode` to force it on any other task. The full list of routes and playbooks is in that file.

## Calling one skill directly

| The user wants to | Skill |
|---|---|
| Handle something that is broken in production now | [`/incident-triage`](../incident-triage/SKILL.md) |
| Give the agent safe, read-only access before the next incident | [`access.md`](../incident-triage/references/access.md) |
| Run a long incident with roles, updates, and handoffs | [`/incident-response`](../incident-response/SKILL.md) |
| Find out why a database is slow, blocked, or full | [`/database-troubleshoot`](../database-troubleshoot/SKILL.md) |
| Design a schema, index, or safe migration | [`/database-design`](../database-design/SKILL.md) |
| Debug a host, network, container, or cluster | [`/infra-troubleshoot`](../infra-troubleshoot/SKILL.md) |
| Design infrastructure | [`/infra-architect`](../infra-architect/SKILL.md) |
| Upgrade, patch, rotate, or test restores | [`/infra-maintain`](../infra-maintain/SKILL.md) |
| Send a client a report that is not about an incident | [`/client-report`](../client-report/SKILL.md) |
| Explain an incident to the team or a client | [`/rca-report`](../rca-report/SKILL.md) |
| Set reliability targets, or fix noisy alerts | [`/slo`](../slo/SKILL.md) |
| Write a runbook | [`/runbook`](../runbook/SKILL.md) |
| Find how a system could be attacked | [`/threat-model`](../threat-model/SKILL.md) |
| See what a change could break | [`/blast-radius`](../blast-radius/SKILL.md) |
| Get competing designs, or a harsh review | [`/arena`](../arena/SKILL.md), [`/interrogate`](../interrogate/SKILL.md) |
| Review a two-A4 visual spec sheet and fan-out plan before building | [`/2a4`](../2a4/SKILL.md) |
| Learn a topic, with a structured explanation | [`/super-explainer`](../super-explainer/SKILL.md) |
| Clean up writing | [`/unslop`](../unslop/SKILL.md), [`/technical-writing`](../technical-writing/SKILL.md) |
| Choose models per role | [`/setup-jstack`](../setup-jstack/SKILL.md) |

Choosing a tech stack, data pipelines, releases, IaC, and lowering a bill have no command of their own. Ask for them in plain words, or after `/tometo-mode`.

## Common questions

- **What will it do without asking?** Read, work on local files and staging, and draft. It asks before any production write, new access, extra spend, or message to a client. See Production rules in [`tometo-mode`](../tometo-mode/SKILL.md).
- **Where does it remember a client?** `~/.jstack/clients/<client>/memory.md`, one file per client. See [`client-memory.md`](../tometo-mode/references/client-memory.md).
- **More prompts to copy:** [`recipes.md`](references/recipes.md). **How to write a good one:** [`prompting.md`](references/prompting.md).
