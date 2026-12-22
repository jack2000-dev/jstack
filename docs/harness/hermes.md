# jstack in Hermes Agent

This reference maps `jstack`'s vendor-agnostic skill concepts to Hermes Agent. `<jstack>` is the folder holding `skills/` and `docs/`.

## Install
- **Standalone skills:** `npx skills add jack2000-dev/jstack` or `hermes skills install jack2000-dev/jstack/<name>`.

## Tool & Concept Mapping

| jstack Concept | Hermes Agent |
|---|---|
| Spawn subagent (`tometo-agent`) | `delegate_task` (one entry in `tasks` per worker). Keep the kickoff line pointing at `<jstack>/skills/tometo-mode/worker.md` and `<jstack>/skills/tometo-mode/SKILL.md`. |
| Ask user structured question | Plain text numbered options |
| Model settings | `~/.agents/jstack-models.md` |
| Skill folders | Workspace: `.agents/skills/` · User: `~/.agents/skills/` |
