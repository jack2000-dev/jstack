---
name: infra-architect
description: Infrastructure architecture and IaC design for cloud, hybrid, and on-prem systems. Covers compute, VPC/networking, DNS/TLS, IAM/security boundaries, HA/DR (RPO/RTO), observability, and FinOps cost modeling. Use for /infra-architect or designing new infrastructure.
disable-model-invocation: true
---

# Infrastructure Architect

Design resilient, least-privilege, cost-aware infrastructure before writing Terraform/OpenTofu, Kubernetes/Helm, Ansible, or cloud configs.

## Core Deliverables

Every infrastructure design must produce:
1. **Workload & SLO Profile** — expected RPS, burst factor, stateful vs stateless components, availability target, RPO (data loss tolerance), RTO (recovery time target), data residency/compliance.
2. **Topology Diagram (Mermaid)** — ingress, edge/CDN, load balancers, subnets (public/private/isolated), compute, data stores, queues, and external dependencies.
3. **Failure-Mode & Blast-Radius Matrix** — for every component (AZ outage, primary DB failure, DNS/cert expiry, bad deploy, upstream timeout, secret leak), state detection signal, blast radius, automated/manual recovery, and rollback (**principle-blast-radius-first**, **principle-reversibility-and-rollback**).
4. **Security & IAM Boundaries** — network segmentation, least-privilege IAM roles, secrets storage/rotation (never plaintext in repo/env), encryption in transit (TLS 1.3) and at rest (KMS).
5. **IaC State & Modularity Plan** — separate Terraform/OpenTofu state files by change velocity and blast radius (`00-foundation/network`, `10-data`, `20-compute`, `30-edge`), pinned provider/module versions, idempotent execution (**principle-make-operations-idempotent**).
6. **Observability & FinOps** — golden signals (RED/USE), SLO burn-rate alerts, log retention tiers, and an explicit monthly cost estimate with primary cost drivers (compute, NAT/egress, storage IOPS, observability ingest).

## Review Bar

- No single point of failure on any path serving an availability SLO >= 99.9%.
- Every stateful resource has automated backups + documented restore verification.
- For novel or high-cost architectures, run `/arena` (2–3 competing designs) or `/interrogate` (adversarial failure-mode review) before writing IaC.
