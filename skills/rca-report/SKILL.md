---
name: rca-report
description: Turn an incident into a blameless root cause analysis, as an internal postmortem, a client report, or both, in PDF or Markdown with charts and a timeline. Use for /rca-report, "write the RCA", "postmortem", or explaining an outage to a client. For reports that are not about an incident, use /client-report.
disable-model-invocation: true
---

# RCA report

Explain what happened, why it was possible, and what now stops it. Start once service is stable.

**Sub-agents:** 0 when the incident folder is complete. Otherwise 1 to rebuild the timeline from logs and changes. For SEV1 or a client report, add 1 reviewer who did not write it, to check each number and time against its source.

## 1. Collect the facts

Work in `.jstack/incidents/<id>/`. Fill the gaps from logs, metrics, deploy history, and chat:

- `incident.json`: times in UTC, impact, cause, fix, actions. The field list is in the example, `tools/jstack-report/examples/incident.json` in the jstack repository.
- `timeline.csv`: `timestamp,actor,category,summary,evidence,audience`. A row is internal unless `audience` says `both` or `external`.
- `telemetry.csv`: `timestamp,service,requests,errors,latency_ms`, optional.

Let the tool compute durations. **Service affected** runs from the start until recovery. **Start to close** also includes the time you spent watching it.

## 2. Find the real cause

- **Trigger:** what set it off. **Root cause:** what made that enough to break the service. **Contributing factors:** what made it worse or slower to fix.
- Keep asking why until the answer is something you can change in a system. "Human error" is never the end. Ask what let one mistake through (**principle-fix-root-causes**).
- Tie each step to evidence. Where the evidence ends, write "we do not know" and what would tell you.
- Say why it was not caught before users noticed, and where you got lucky.

## 3. Choose actions

A few that will be done beat a long list. Each has a type (`Prevent`, `Mitigate`, or `Detect`), an owner, a date, and a check that proves it works. Prefer one that makes the failure impossible to one that asks people to be careful. Send a missing alert to `/slo`, and a slow response to `/runbook`.

## 4. Write the client version separately

It is a different document, not a censored copy. The tool never falls back to internal text, and it stops if a client field is missing:

| Internal field | Client field |
|---|---|
| `title` | `external_title` |
| `summary` | `external_summary` |
| `root_cause` | `external_root_cause` |
| `resolution` | `external_resolution` |
| `affected_services` | `public_services` |
| `action_items` | `prevention_commitments` |

`customer_impact` appears in both, so write it for the client. To show the error chart, set `external_chart: {"service": "checkout-api", "label": "Checkout"}`.

Say what they experienced, for how long, whether their data is safe, what caused it in plain words, and what you are doing, with dates. Own it without excuses. Promise only what someone has agreed to do. The fields accept Markdown and the figures from `/client-report`, so a small `flow` often explains the cause best.

If the contract, a regulator, or lost data is involved, ask the user whether legal should see it first.

## 5. Build and check

```bash
jstack-report generate --incident incident.json --timeline timeline.csv --telemetry telemetry.csv \
  --audience both --format both --out-dir reports --preview
```

`--template <file>` applies a custom format from `.jstack/incident-formats/`. If the command is missing, or the build is blocked, follow section 4 of `/client-report`, including the check of every page. Put allowed terms in an `allow` list in `incident.json`.

**The user sends the client version, not you.**

**Reply:** file paths, how long service was affected, the cause in one sentence, the actions with owners, what is still unknown, and anything allowed through the check.
