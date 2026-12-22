# Client memory

One file per client keeps what you would otherwise ask again: how to get in, what is production, who approves, what their reports look like.

```text
~/.jstack/clients/<client>/memory.md    one client, outside every repository
<workspace>/.jstack/client              one line: the client this workspace belongs to
```

It lives in the home folder so it can never be committed into another client's repository.

## Load

1. Find the client: the user named one, or `.jstack/client` in the workspace says so.
2. If neither, and the work is clearly for a client, ask which one in the same message as your first result. Then write `.jstack/client`. During an outage, do not wait for the answer.
3. Open that client's `memory.md` by its exact path. If there is none, create it from the template below with what you know. Leave the rest empty.

## Keep clients apart

- Open only the active client's folder, by its exact path. Never list or search `~/.jstack/clients/`. The names alone tell one client who the others are.
- Never carry a name, host, number, or finding from one client into another's work. A general lesson belongs in a jstack skill, with nothing that identifies the source.
- When the client changes mid-session, say so, load the new memory, and stop using facts from the old one. A new session is cleaner.
- If memory and the live system disagree on which client you are in, stop and ask.

## Use

Memory is a hint, not proof. Check an access path, version, or owner before acting on it, and correct the file when it is wrong.

## Save

At the end of a task, add only what will still help in a month. Replace old facts instead of adding a second version. Date each entry. Keep the file under about 150 lines, and move long material to a file beside it.

Never store passwords, keys, tokens, or client records. Write where the secret lives, such as "password: 1Password, item `prod-db-triage`".

Add `.jstack/` to the workspace's `.gitignore` unless the team wants incident files in Git.

## Template

```markdown
# <Client>

## Environments
| Name | Production? | What it is | How to recognize it | How to get in (read-only) |
|---|---|---|---|---|

## Stack
<!-- engines, versions, clouds, key services, dashboards -->

## People and approvals
<!-- who approves production changes, who receives reports, how to reach on-call -->

## Rules
<!-- change windows, compliance, data location, monthly budget, spend that needs approval -->

## Reports
<!-- brand color, logo path, language, page size, time zone, level of detail -->

## Never in reports
<!-- one term per line. jstack-report refuses to build a client report that contains one -->

## Known problems
<!-- date, symptom, cause, fix, link to the incident folder -->

## Decisions
<!-- date, choice, reason -->
```
