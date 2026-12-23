---
name: incident-triage
description: Fast, read-only-first triage of a live production problem, with direct access or as step-by-step instructions for the user. Use for /incident-triage, an outage, an alert, an error spike, or sudden slowness.
disable-model-invocation: true
---

# Incident triage

Get users working again first. By minute 10, put a reversible fix or an escalation in front of the user. Ask at most one question, and start without waiting for the answer. Suspected data loss or a break-in: preserve evidence, restart nothing, escalate now.

## Way in

1. **Direct:** a read-only path that is already set up. Look in the client's memory. Confirm which system you are on.
2. **Guided:** no access, or only an admin login. Start at once instead of waiting for access. Do not turn off host key checks or open a port to get in. Offer [`references/access.md`](references/access.md) after the incident.

## One snapshot

Read-only, time-limited, and paths start at this folder. Also list what changed in the 24 hours before the start.

| Suspect | Command |
|---|---|
| Linux | `ssh -o BatchMode=yes -o ConnectTimeout=5 <host> 'sh -s -- <service>' < scripts/snapshot-linux.sh` |
| Kubernetes | `sh scripts/snapshot-k8s.sh <context> <namespace>` |
| PostgreSQL | `psql "service=<name>" -X -f ../database-troubleshoot/scripts/snapshot-postgres.sql`, or paste `snapshot-postgres-gui.sql` into pgAdmin |
| MySQL | `mysql --defaults-group-suffix=_<name> --table --force < ../database-troubleshoot/scripts/snapshot-mysql.sql` |
| SQL Server | `sqlcmd -S <server> -d <db> -G -y 90 -i ../database-troubleshoot/scripts/snapshot-sqlserver.sql` |

Add read-only scouts only if two or more layers are still open after this.

## Fix

Offer the quickest option that can be undone. Save the evidence a restart would erase. One change at a time.

> **Do:** `<exact command>` · **Why:** evidence, and how sure · **Affects:** what, and the worst case
> **Undo:** `<exact command>` · **Check:** the number that should change, and by when

## Guided mode

One step per message, for someone tired: where to run it, one complete block with no placeholders, what to look for, and what to send back without passwords or customer data. Use a snapshot script instead of writing your own query. A command that changes something gets its own message.

Save facts to `.jstack/incidents/<id>/` as you go, and the way in that worked to the client's memory. Severity levels, updates, and file formats are in `/incident-response`. When it is stable, offer `/rca-report`.
