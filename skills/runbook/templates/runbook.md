# {{symptom_or_procedure}}

| | |
|---|---|
| Service | {{service}} |
| Owner | {{owning_team}} |
| Triggered by | {{alert_name_or_request}} |
| User impact | {{what_users_experience}} |
| Last tested | {{utc_date}} in {{environment}} by {{who}} |
| Review when | {{review_trigger}} |

## Checklist

- [ ] Confirm access and target
- [ ] Confirm the symptom
- [ ] Pick the branch
- [ ] Mitigate
- [ ] Verify recovery
- [ ] Record what happened

Not better after {{minutes}} minutes, or any sign of data loss or a security breach: escalate now.

## 1. Confirm access and target

```bash
{{read_only_identity_and_context_check}}
```

Expected: `{{account_cluster_or_host}}`. Anything else: stop, you are pointed at the wrong target.
If the command fails: {{how_to_get_access}}

## 2. Confirm the symptom

```bash
{{read_only_check}}
```

Expected when healthy: `{{output}}`
Expected during this problem: `{{output}}`
If the command fails: {{fallback_check}}

## 3. Pick the branch

| What you see | Meaning | Go to |
|---|---|---|
| {{observation}} | {{meaning}} | 4a |
| {{observation}} | {{meaning}} | 4b |
| None of these | Not covered here | Escalate |

## 4a. {{mitigation}}

**Changes state.** Blast radius: {{scope}}. Approval: {{role}}.

Preview what will be affected:

```bash
{{dry_run_or_select}}
```

Continue only if {{safe_condition}}.

```bash
{{mitigation_command}}
```

Expected: `{{output}}`

Rollback:

```bash
{{rollback_command}}
```

## 5. Verify recovery

```bash
{{same_check_as_step_2}}
```

Healthy for {{minutes}} minutes means done. If it returns, undo step 4 and escalate.

## Escalation

| When | Who | How |
|---|---|---|
| {{condition}} | {{role}} | {{contact}} |

## After

Record the start, actions, and end in UTC. If users were affected, open `/rca-report`. Fix any step here that was wrong or slow.
