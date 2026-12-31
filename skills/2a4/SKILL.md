---
name: 2a4
description: Build a two-A4 interactive spec sheet before coding — Page 0 intake, Page 1 vertical plan, prerequisites, skills, fan-out sub-agent plan, folder structure, and Q&A, plus Page 2 horizontal visuals (interactive C4 diagram, agent fan-out graph, and output preview) — then fan out sub-agents to build it after human review. Use for /2a4, "2a4 spec", "two-page spec", or when the user wants a visual spec sheet to review and adjust before building.
disable-model-invocation: true
---

# 2A4

Two A4 pages so the human can review, answer questions, adjust requirements, and approve — then you orchestrate fan-out sub-agents to build it cleanly without context-window bloat.

Do not write implementation code until the human approves the spec.

## Phase 0: Intake (Page 0)

Extract what the user already gave you (plus repo context and client memory if applicable) into four fields:

1. **Main prompt (goal):** what we are building and why.
2. **Target, output, users, format:** who uses it and what the finished deliverable is.
3. **Constraints:** timeline, budget, stack or hosting limits, security/compliance, non-goals.
4. **Domain:** the user's profession, skills, and technical depth (calibrate jargon and detail to match).

Do not stop to interview before drafting. Fill missing fields with your best assumption, mark each assumption clearly, and put the real choices in Page 1's Questions.

## Phase 1: Decide and render the 2A4 spec

You decide the engineering plan — do not punt technical choices to the user unless they change scope, cost, or product behavior:

- **Tech stack:** pick concrete tools and state *why* in one line each. Use `../tometo-mode/playbooks/tech-selection.md` when comparing unfamiliar or costly options.
- **Skills and playbooks:** pick the jstack or workspace skills you will use during the build and state *why* in one line each.
- **Agent fan-out plan:** decide orchestration mode (`single owner`, `/swarm` parallel slices, `/arena` competing designs, or `/interrogate` adversarial review), exact worker count, each worker's owned files/slice, and why — keeping every context window focused (**principle-guard-the-context-window** and **principle-separate-before-serializing-shared-state**).

Write a JSON spec following `templates/spec.example.json` (save as `2a4-spec.json` in the workspace or a temporary folder if the repo should stay clean), then render the interactive two-A4 HTML sheet:

```bash
python3 skills/2a4/scripts/render_2a4.py 2a4-spec.json --out 2a4-spec.html
```

If this skill is installed outside the current repo, call `scripts/render_2a4.py` using this skill's directory path.

### Page 1 — Vertical A4 (Plan & Q&A)

Keep every item dense and scannable so it fits one portrait A4 page:

1. **Page 0 strip:** editable Goal, Target/Output/Users/Format, Constraints, Domain.
2. **What I need from you:** checklist of permissions, env setup, secrets, API keys, accounts, or access.
3. **System plan & tech stack:** 2–3 line architecture summary + table of each tool and one-line *why*.
4. **Skills to use:** each skill/playbook and one-line *why*.
5. **Agent fan-out plan:** orchestration mode, worker count, each worker's slice and owned paths, and one-line *why*.
6. **Folder structure:** compact tree of files to create or change.
7. **Questions & extra requirements:** 3–6 sharp, decision-changing questions (recommended default + short options + free-text box) and an "Extra requirements" box for anything the user wants to add or change.

### Page 2 — Horizontal A4 (Visuals)

Visuals, visuals, visuals — the goal is for a human to understand the whole system and what the output will look like at a glance:

1. **C4 architecture diagram:** Context and Container/Component nodes (`person`, `system`, `container`, `component`, `database`, `external`), labeled edges, and interactive drag-and-drop layout. If a draw.io MCP or skill is available (or the user asks for an editable diagram file), also emit a `.drawio.svg` C4 diagram alongside the HTML sheet.
2. **Agent fan-out graph:** Orchestrator -> parallel worker slices (with owned scope) -> verification and merge gate.
3. **Output preview:** wireframe, CLI transcript, or artifact sketch showing what the finished output looks like.

## Phase 2: Human review gate

Present:
- The path to `2a4-spec.html` (open it in a preview pane if your harness supports one).
- A short in-chat summary of Page 0 assumptions, the tech stack and agent count, what you need from the user, and the numbered Page 1 questions.
- Tell the user they can edit/answer directly in `2a4-spec.html` (and click **Copy Answers for Agent**) or reply in chat, then say **go** to start building.

Stop here and wait for approval.

## Phase 3: Fan-out build

Once the user replies with answers, overrides, and approval:

1. Apply every answer and extra requirement; confirm any prerequisites from Page 1 (secrets, env, access) before writing code.
2. Run blocking foundation steps first (scaffolding, shared types/schemas, contracts).
3. Fan out independent slices using your harness's sub-agent tool (`../tometo-mode/references/harness.md`). Start every worker brief with `Read <absolute path of tometo-mode>/worker.md before anything else.`, give each writing worker disjoint files or its own worktree, and use `/swarm` for parallel slices, `/arena` for contested designs, or `/interrogate` for adversarial checks.
4. Verify each unit on its real surface (**principle-sequence-verifiable-units** and **principle-prove-it-works**), integrate, and clean up temporary `2a4-spec.*` files if they do not belong in the repository.

**Reply (after Phase 2):** spec HTML path, Page 0 summary, key decisions, prerequisites needed, and numbered questions.
**Reply (after Phase 3):** what was built, how workers were orchestrated, verification evidence, and next step.
