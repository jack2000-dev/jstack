### Vendor playbook: Terraform & OpenTofu

**Lazy-loaded by `/tometo-mode` only when Terraform or OpenTofu IaC is in scope.** Pair with `infra-architect`, `infra-develop`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm workspace, backend state, and target cloud account:
   `terraform workspace show` (or `tofu workspace show`) + provider identity check.
2. Never run `apply` or `destroy` on production state without explicit human approval and full plan inspection (**principle-blast-radius-first**).

**Develop & Review Checklist:**
1. **State isolation:** Separate state by blast radius and change velocity (`network`, `data`, `compute`, `edge`) with remote locking enabled.
2. **Pinning & hygiene:** Pin provider and module versions; run `fmt -check`, `validate`, `tflint`, and policy/security scans (`trivy`/`checkov` if available).
3. **Plan audit:** Run `terraform plan -out=tfplan` (or `tofu plan -out=tfplan`) and inspect every `+ create`, `~ update`, `-/+ replace`, and `- destroy` line (**principle-prove-it-works**).
   - Flag any stateful resource `replace` (databases, KMS keys, S3/GCS buckets, VPCs, volumes) as a **hard stop** unless explicitly intended with a verified backup/migration path.
   - Use `moved {}` and `import {}` blocks for safe state refactors instead of destroy-and-recreate.
4. **Rollback path:** Name exact rollback strategy (revert commit + plan/apply, or restore previous artifact/route) before applying (**principle-reversibility-and-rollback**).
