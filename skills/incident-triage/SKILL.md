---
name: incident-triage
description: Fast, read-only-first triage of a live production problem. Gets a safe first look within minutes, narrows it to one layer, and proposes the quickest reversible fix. Works with direct access, or as step-by-step instructions for the user to run. Use for /incident-triage, an outage, an alert, an error spike, or sudden slowness.
disable-model-invocation: true
---

# Incident triage

Get users working again first. The full explanation can wait for `/rca-report`.

Triage is slow when the agent hunts for access, reads logs line by line, or starts many agents that each rediscover the system. So: **known way in, one snapshot, one suspect layer, then dig.**

| Minutes | Do | Have at the end |
|---|---|---|
| 0–2 | Frame it and choose the way in | Symptom, start time, access mode |
| 2–5 | One snapshot of the most likely layer, and recent changes | Facts in UTC |
| 5–10 | Two or three causes, each with a check that would rule it out | One leading cause |
| By 10 | Put a fix or an escalation in front of the user | An approval request |

At 10 minutes with no leading cause, say so, propose the safest mitigation anyway, and widen the search.

## 1. Frame it

From the user's message and the client's memory, fill in what you can: what users see, since when (UTC), how many are affected, what still works, what changed. Ask at most one question, and only when it decides where to look. Start on the snapshot without waiting for the answer.

| Severity | Means | Update every |
|---|---|---|
| SEV1 | Full outage, data loss, or a security breach | 15 min |
| SEV2 | Major feature broken, or many users affected | 30 min |
| SEV3 | Partial problem with a workaround | 2 h |
| SEV4 | No real user impact | next working day |

Suspected data loss or a break-in changes the rules: preserve evidence, do not restart or clean up anything, and escalate now.

## 2. Choose the way in

Take the first that works. Spend two minutes at most.

- **A. Direct.** A read-only path that is already set up: an SSH alias, Kubernetes context, cloud profile, database login, or monitoring API. Look in the client's memory first. Confirm who you are and which system you are on before anything else.
- **B. Guided.** You have no access, or only an admin login. The user runs the commands and pastes the result. Start here at once instead of waiting for access to be arranged. See section 6.
- **C. Dashboards only.** Ask for a screenshot or export covering one hour before the start until now.

Do not use a personal admin login because it is quicker, turn off host key checks, or open a port to the internet. If only admin access exists, use mode B now, and offer to set up safe access after the incident with [`references/access.md`](references/access.md).

## 3. Take one snapshot

The scripts only read, limit their own run time, and write nothing on the target. Paths are relative to this folder.

| Suspect | Run from your machine |
|---|---|
| Linux host or VM | `ssh -o BatchMode=yes -o ConnectTimeout=5 <host> 'sh -s -- <service>' < scripts/snapshot-linux.sh` |
| Kubernetes | `sh scripts/snapshot-k8s.sh <context> <namespace>` |
| PostgreSQL | `psql "service=<name>" -X -f ../database-troubleshoot/scripts/snapshot-postgres.sql` |
| PostgreSQL in pgAdmin or another GUI | Paste all of `../database-troubleshoot/scripts/snapshot-postgres-gui.sql` |
| MySQL | `mysql --defaults-group-suffix=_<name> --table --force < ../database-troubleshoot/scripts/snapshot-mysql.sql` |
| SQL Server | `sqlcmd -S <server> -d <db> -G -y 90 -i ../database-troubleshoot/scripts/snapshot-sqlserver.sql` |
| Anything else | The same questions from its official documentation: is it up, what is full, what is waiting, what is failing, what changed |

Not sure where to look? Start where users touch the system and follow the request inward. Take the first component whose errors or waiting time are abnormal while what it depends on looks fine.

At the same time, list what changed in the 24 hours before the start: deploys, config, flags, migrations, certificates, scheduled jobs, traffic, and provider status pages.

## 4. Narrow it down

Line up the facts in UTC. Write two or three possible causes, each with the one check most likely to rule it out, and run the cheapest first. A cause that started after the symptom is not the cause. Count distinct failures, not retries.

**Add agents only now,** and only if two or more layers are still open: one read-only scout per open layer, four at most, each with the UTC window and the facts so far. With one suspect left, dig yourself.

## 5. Mitigate

Offer the quickest option that can be undone, usually in this order: roll back the change, switch off the feature, take the bad node out, shed or limit load, add capacity, fail over. Before suggesting a restart, save the evidence it would erase.

Ask for approval in this shape:

> **Do:** `<exact command>`
> **Why:** the evidence, and how sure you are
> **Affects:** what and who, and the worst case
> **Undo:** `<exact command>`
> **Check:** the number that should change, and by when

After it runs, look at the same number the users felt. If it has not moved by the time you stated, undo it and take the next option. One change at a time.

## 6. Guided mode

Write for someone tired and under pressure. Send **one step per message**, and wait for the result:

> **Step 1 of about 4: see whether the database is stuck** (1 minute, safe, only reads)
> **Where:** pgAdmin, connected to the *production* database → Query Tool
> **Run:** one block to copy, complete, with no placeholders left to guess
> **Look for:** any rows under "who blocks whom"
> **Send me:** the whole output. Hide passwords and customer data.
> **If it fails:** send me the error text, and we go on to step 2 without it

Batch read-only checks into one block. Do not write your own diagnostic query when a snapshot script fits. Give the user the whole script to paste. For PostgreSQL in a GUI, use the `-gui` version, because the other one needs `psql`. Put a command that changes something in its own message, with the approval box from section 5. When the result arrives, say in one line what it means before the next step.

## 7. Hand off

- Save the facts in `.jstack/incidents/<id>/` as you go: `incident.json` and `timeline.csv`, in the format in `/incident-response`.
- An incident that needs updates, or more than one person, continues in `/incident-response`.
- When it is stable, offer `/rca-report`. Record the way in that worked in the client's memory, so the next triage starts at minute 2.

**Reply:** user impact and severity, what is confirmed and what is ruled out (with evidence), the leading cause and your confidence, the approval request, and when the next update comes.
