---
name: setup-jstack
description: Configure which models or reasoning tiers jstack uses per role. Detects available models in your current agent harness and writes a vendor-agnostic settings file (~/.agents/jstack-models.md, or ~/.claude/rules/jstack-models.md in Claude Code) that overrides skill defaults. Use for /setup-jstack, "configure jstack models", or "jstack budget".
disable-model-invocation: true
---

# Setup jstack

Write jstack's per-role model and reasoning configuration to your harness's settings file:

- **Default (vendor-agnostic):** `~/.agents/jstack-models.md` (read by `tometo-mode` and routed skills at task start).
- **Claude Code:** `~/.claude/rules/jstack-models.md` (automatically loaded into new sessions).

## Steps

### 1. Detect available models or tiers
Inspect the model/tier values accepted by your harness's subagent tool (for example: Antigravity tiers `inherit`, `flash_lite`, `flash`, `pro`; Claude Code `model` + `effort` pairs like `opus high`; Codex/OpenCode model IDs). The aliases `inherit-parent` and `auto` are always valid and run the role on the parent session's model. Never write a model ID your harness cannot run.

### 2. Choose a reasoning budget
Ask the user to pick a starting budget (prefer your harness's structured question tool, otherwise numbered chat options):

- `large` — highest reasoning tier for architecture, infra design, database design, RCA prose, and code
- `medium` — balanced reasoning tier for daily infrastructure and engineering work
- `small` — lightweight/fast tier to minimize token spend

### 3. Map roles and confirm
Show the proposed role table and let the user accept as-is or override any role:

```text
# jstack model configuration. One line per role. Delete a line to fall back to defaults.
# `inherit-parent` or `auto`: run the role on the parent session's model.
# budget: large
infra-architect, database-design: inherit-parent
incident-triage scouts: inherit-parent
rca-report, judgment and prose: inherit-parent
feature, refactoring, bug-fix, perf-issue, hillclimb: inherit-parent
swarm workers: inherit-parent
arena runners: inherit-parent, inherit-parent, inherit-parent
interrogate reviewers: inherit-parent, inherit-parent, inherit-parent
```

Replace `inherit-parent` with any detected model/tier the user prefers for each role.

### 4. Write the settings file
Overwrite the settings file cleanly so re-runs are idempotent, and tell the user the exact path written.

### 5. Optional verification skills
If the repository does not yet have a `verify-*` skill, offer once to generate one with `/create-verification-skill`. Move on without pushing if declined.
