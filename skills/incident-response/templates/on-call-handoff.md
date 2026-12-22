# On-call handoff: {{team}}

- **From:** {{outgoing}}
- **To:** {{incoming}}
- **At (UTC):** {{handoff_at}}
- **In one line:** {{state_summary}}

Write "none" in an empty section, so the reader knows it was checked.

## Active incidents
<!-- One block per incident. Mid-incident, fill this in and hand over before anything else. -->
### {{incident_id}} — {{title}} ({{severity}}, {{status}})
- **User impact now:** {{impact}}
- **Confirmed (with evidence):** {{facts}}
- **Suspected, not confirmed:** {{hypotheses}}
- **Already tried, and the result:** {{actions}}
- **In flight, and how to undo it:** {{mitigation_and_rollback}}
- **Next action and owner:** {{next_action}}
- **Next update due (UTC):** {{next_update_at}}
- **Incident doc:** `.jstack/incidents/{{incident_id}}/`

## Watch list
| What | Act when | Do this | Link |
|---|---|---|---|
| {{signal}} | {{threshold}} | {{runbook_or_action}} | {{dashboard}} |

## Changed this shift
| Time (UTC) | Change | Rollback | State |
|---|---|---|---|
| {{time}} | {{change}} | {{rollback}} | {{stable_or_baking}} |

## Temporary state to undo
<!-- Silenced alerts, scaled resources, paused syncs or jobs, elevated access. -->
- {{what}}, set by {{who}}, remove by {{when}}

## Coming up
- {{time}}: {{event}}, expected impact {{impact}}, contact {{contact}}

## Acceptance
- [ ] Incoming engineer restated the active incidents and the next action
- [ ] Test page reached the incoming engineer
- [ ] Incoming engineer confirmed production and VPN access
- [ ] Command transferred explicitly: "{{incoming}} has it as of {{handoff_at}}"
