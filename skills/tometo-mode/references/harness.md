# Harness names

jstack describes actions, not tools. Use your harness's own tool for each. This table covers the common ones. When a name here is wrong, trust the tools you actually have. With no sub-agent tool, do the parts yourself, one after another.

| Action | Claude Code | omp | Codex | Antigravity | OpenCode | Hermes |
|---|---|---|---|---|---|---|
| Start a sub-agent | `Agent` | `task` | `spawn_agent` | `invoke_subagent` | `task` | `delegate_task` |
| Separate copy for a writer | `isolation: "worktree"` | `git worktree` | `git worktree` | `Workspace: "branch"` | `git worktree` | `git worktree` |
| Ask the user | `AskUserQuestion` | `ask` | chat | `ask_question` | `question` | chat |
| Wait or repeat | `/loop` | `wait` | chat | `schedule` | chat | chat |
| Model settings | `~/.claude/rules/jstack-models.md` | `~/.agents/jstack-models.md` | same | same | same | same |
| Personal skills folder | `~/.claude/skills/` | `~/.agents/skills/` | `~/.agents/skills/` | `~/.gemini/config/skills/` | `~/.agents/skills/` | `~/.agents/skills/` |

omp does not read `~/.claude/skills/`. To use jstack in both Claude Code and omp, install it in both folders, or link one to the other.

## Session records

Read only the current workspace's sessions. Other folders hold other projects, and other clients.

| Harness | Where |
|---|---|
| Claude Code | `~/.claude/projects/<slug>/*.jsonl`, where the slug is the workspace path with every character that is not a letter or digit turned into `-` |
| omp | `session://` lists this project's sessions, and `session://<id>` opens one |
| Codex | `~/.codex/sessions/`, files whose first line has `payload.cwd` equal to the workspace path |
| Antigravity | `<appDataDir>/brain/<conversation-id>/.system_generated/logs/transcript.jsonl` |
| OpenCode | `~/.local/share/opencode/storage/` |
| Pi | `~/.pi/agent/sessions/--<slug>--/` |

## Driving the real surface

Some playbooks ask you to check a change on its real surface. Use the project's `verify-*` skill if it has one. Otherwise use the browser, terminal, or HTTP tool your harness provides. For a repeated need, `/create-verification-skill` builds one.
