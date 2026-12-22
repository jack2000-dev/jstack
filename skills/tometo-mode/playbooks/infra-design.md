### Infra design

**Design resilient, secure, cost-aware infrastructure before writing a single line of IaC.** Use `/infra-architect` to model topology, failure domains, RPO/RTO, security boundaries, and operational lifecycle.

**Dispatch plan:**
- **Sub-agents:** None for a small design. Otherwise up to 3 parallel `tometo-agent` domain scouts (or `arena` runners for novel architectures):
  1. **Compute & Network Scout** — VPC/subnet topology, ingress/egress, DNS, TLS, load balancing, autoscaling, service discovery.
  2. **Data, State & Resilience Scout** — databases, queues, object storage, caching, backup/PITR, multi-AZ/multi-region failover, RPO/RTO.
  3. **Security, Observability & FinOps Scout** — IAM least-privilege, secrets management, network policies, encryption, metrics/logs/traces, SLOs, cost estimate.
- **Where:** Design doc / RFC in local worktree (read-only inspection of existing cloud/IaC configs).
- **When:** Before writing Terraform/OpenTofu, Helm charts, Kubernetes manifests, or provisioning cloud resources.

**Steps:**
1. **Capture requirements and constraints.** Define workload shape (RPS, payload size, bursts, stateful vs stateless), availability SLO, RPO/RTO, compliance/data residency, cloud/on-prem constraints, and monthly budget ceiling. If the tools are not settled, run `playbooks/tech-selection.md` first.
2. **Map existing state.** Read existing IaC, network diagrams, and deployment pipelines so the new design integrates cleanly (**principle-subtract-before-you-add**).
3. **Cover each domain,** with a scout per domain when they are truly separate. Each produces a concrete specification for its domain with explicit tradeoffs.
4. **Synthesize the architecture & failure-mode matrix.** Combine into one coherent design covering: topology diagram (Mermaid), every single point of failure and its mitigation, blast-radius boundaries (**principle-blast-radius-first**), IAM/security boundaries, observability signals, and the monthly cost per `references/cost.md`, with a cheaper option.
5. **Adversarial review.** For production or high-cost designs, run `/interrogate` to stress-test failure modes, security gaps, and operational complexity.
6. **Hand off to `infra-develop`.** Break implementation into verifiable, staged IaC units (**principle-sequence-verifiable-units**).

**Reply:** architecture summary, Mermaid topology diagram, failure-mode matrix, security/IAM summary, monthly cost with sources and the cheaper option, and staged implementation plan.
