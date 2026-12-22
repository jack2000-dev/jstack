---
name: runbook
description: Write or refresh an operational runbook that a tired on-call engineer or an agent can follow step by step, with checks, expected output, rollback, and escalation. Use for /runbook, "write a runbook for X", documenting a repeatable procedure, or turning an incident or RCA into a response procedure.
disable-model-invocation: true
---

# Runbook

Write for someone paged at 3 AM who has never seen this system. One runbook covers one alert, symptom, or procedure. If the fix can be a script, write the script and make the runbook call it (**principle-build-the-lever**).

## Steps

1. **Start from evidence.** Read the alert rule, the past incidents in `.jstack/incidents/`, the IaC, and the dashboards. Ask only for what you cannot find, usually escalation contacts and access. Mark an unknown `UNKNOWN: <what is missing>`. Never invent a hostname, command output, or contact.
2. **Order it by what the responder can see.** Symptom, then a read-only check, then the branch it selects. Likely causes go first only when past incidents support the order.
3. **Give every step four parts:** the command, the expected output, what a different result means, and what to do if the command itself fails. A step that fails during an outage usually fails on access or context, so check those first.
4. **Mark every step that changes state** with its blast radius, rollback command, and who approves it (**principle-blast-radius-first**, **principle-reversibility-and-rollback**). For a bulk or destructive action, show the affected rows or resources before the command that acts on them.
5. **Prefer mitigation to diagnosis.** The runbook ends when users are healthy. Root cause belongs to `/rca-report`.
6. **Run it.** Execute every read-only command, and the changing ones in staging. Record what ran, where, and when. A command you did not run is labeled `not tested` in the runbook (**principle-prove-it-works**).
7. **Keep it alive.** Store it beside the code it operates, link it from the alert's `runbook_url`, and set an owner and a review trigger, such as after each use.

Use [`templates/runbook.md`](templates/runbook.md). Drop sections that do not apply. Finish with `/unslop`.

**Reply:** the runbook path, which alert links to it, which commands were tested and where, and every `UNKNOWN` or `not tested` left.
