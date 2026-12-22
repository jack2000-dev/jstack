# jstack in Claude Code

This reference maps `jstack`'s vendor-agnostic skill concepts to Claude Code. `<jstack>` is the folder holding `skills/` and `docs/`.

## Install
- **Standalone skills:** `npx skills add jack2000-dev/jstack` (installs into `.claude/skills/` or `~/.claude/skills/`).

## Tool & Concept Mapping

| jstack Concept | Claude Code |
|---|---|
| Spawn subagent (`tometo-agent`) | `Agent` tool (`subagent_type: "general-purpose"`). Start prompt with `Read <jstack>/skills/tometo-mode/worker.md before anything else.` followed by `Read <jstack>/skills/tometo-mode/SKILL.md in full before any work.` |
| Isolated subagent workspace | `isolation: "worktree"` |
| Ask user structured question | `AskUserQuestion` |
| Recurring loop / timer | `/loop` |
| Model settings | `~/.claude/rules/jstack-models.md` (values formatted as `<model> <effort>`, e.g. `opus high`) |
| Transcripts | `~/.claude/projects/<slug>/*.jsonl` |
| Skill folders | Workspace: `.claude/skills/` · User: `~/.claude/skills/` |
