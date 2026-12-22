# jstack in Antigravity

This reference maps `jstack`'s vendor-agnostic skill concepts to Google Antigravity (`agy` CLI, App, and IDE). `<jstack>` is the folder holding `skills/` and `docs/`.

## Install
- **Plugin:** `agy plugin install https://github.com/jack2000-dev/jstack` (invoked as `/jstack:<name>`).
- **Standalone skills:** `npx skills add jack2000-dev/jstack` (invoked as `/<name>`).

## Tool & Concept Mapping

| jstack Concept | Antigravity |
|---|---|
| Spawn subagent (`tometo-agent`) | `invoke_subagent` with `TypeName: "self"` (writes/MCP) or `"research"` (read-only). Start `Prompt` with `Read <jstack>/skills/tometo-mode/worker.md before anything else.` followed by `Read <jstack>/skills/tometo-mode/SKILL.md in full before any work.` |
| Isolated subagent workspace | `Workspace: "share"` or `"branch"` |
| Ask user structured question | `ask_question` (plain text in headless `agy -p` mode) |
| Task checklist / todolist | `update_steps` (3–12 imperative steps) |
| Recurring loop / timer | `schedule` (`DurationSeconds` or `CronExpression`) |
| Model tiers | `Model` accepts `"inherit"`, `"flash_lite"`, `"flash"`, or `"pro"`. Settings file: `~/.agents/jstack-models.md`. |
| Transcripts | `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` |
| Skill folders | Workspace: `.agents/skills/` · User: `~/.gemini/config/skills/` |
