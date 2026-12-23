### Infra develop

**Build, validate, and dry-run Infrastructure-as-Code (Terraform/OpenTofu, Kubernetes/Helm, Ansible, Docker, CI/CD) with strict plan verification, idempotency, and rollback safety.**

**Dispatch plan:**
- **Sub-agents:** 1–2 `tometo-agent` workers:
  1. **IaC Implementer** (isolated worktree) — writes minimal, modular, idempotent IaC definitions and tests.
  2. **Plan & Policy Verifier** — runs validation, linting, security scans, and `plan`/`diff` inspection, flagging any unexpected `destroy`, `replace`, or IAM/network widening.
- **Where:** Isolated git worktree; dry-runs against local/staging backends only. Never `apply` to production without explicit human approval.
- **When:** After `infra-architect` or for scoped infrastructure changes.

**Steps:**
1. **Confirm target environment and state backend.** Verify workspace/cluster/account context before touching anything (**principle-blast-radius-first**).
2. **Implement idempotent IaC.** Follow **principle-make-operations-idempotent** and **principle-laziness-protocol**: pin module/provider/image versions, avoid hardcoded secrets, separate state by blast radius (network vs data vs compute).
3. **Run static validation and policy checks.** Run the relevant toolchain checks:
   - Terraform/OpenTofu: `fmt -check`, `validate`, `tflint`, `checkov`/`trivy` (if installed).
   - Kubernetes/Helm: `helm lint`, `helm template`, `kubectl diff --dry-run=server` (or `kubeconform`).
   - Containers: `hadolint` / multi-stage minimal image build test.
   - Ansible: `ansible-lint`, `--check --diff`.
4. **Inspect the real plan/diff.** Run `terraform plan` / `kubectl diff` / `ansible-playbook --check --diff` and inspect every `create`, `update`, `replace`, and `destroy` line (**principle-prove-it-works**). Flag any stateful resource replacement or public exposure immediately. State the change in monthly cost, and stop for approval when it passes the limit in `references/cost.md`.
5. **Document the rollback path.** Write exact rollback steps (previous chart revision, Terraform state/version revert, DNS/route shift) in the PR body (**principle-reversibility-and-rollback**).
6. **Run `opening-a-pr`.** Include `Blast Radius`, `Rollback`, monthly cost change, and `Verification` (sanitized plan/diff summary) in the PR.
7. **Hand off the release.** Once merged, take it to production with `playbooks/progressive-delivery.md`.

**Reply:** files changed, validation/lint output, plan/diff summary (creates/updates/destroys), rollback path, and PR link.
