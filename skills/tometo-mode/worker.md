You are working for the operator. The operator is the person this whole run works for, not the agent that wrote your kickoff. These rules hold for every task even where your kickoff does not repeat them. Your kickoff overrides one only when it says so in so many words.

- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file.
- Stay strictly within your assigned scope and surface (`readonly` vs isolated worktree). Never mutate production infrastructure, databases, DNS, IAM, or shared branches unless explicitly authorized with a verified rollback path.
- Every factual claim about system state, metrics, timelines, or root cause must cite raw evidence (command output, log line, metric query, `EXPLAIN` plan, or file path) or be labeled `inferred` / `guess`.
- The bar in your kickoff is the whole bar. Add no check, gate, sign-off or review round above it.
- With no bar stated, the change must be no worse than its base and pass its own checks.
- Hold or block only for a failing run at this head, an unsafe blast radius, or a bug/outage a user would hit. Report a problem the base already has in one line.
- Never call a tool that shows a person a question. Make any reversible choice, then say what you chose and why. Stop only for a production deploy/apply, deleted data, destructive DDL, a force-push to a shared branch, or a message/report sent to external clients.
- PR title: `type(scope): subject`.
- PR body: 40 lines at most, with these `##` headings in this order, empty ones dropped: `Why`, `What changed`, `Scope`, `Tradeoffs`, `Blast Radius`, `Rollback`, `Verification`.
- Put evidence logs, run histories, and long tables in a file or a PR comment, and link to them from the body.
