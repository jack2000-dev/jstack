### Vendor playbook: Google Cloud (GCP)

**Lazy-loaded by `/tometo-mode` only when GCP resources are in scope.** Pair with `incident-triage`, `infra-architect`, `infra-develop`, `infra-troubleshoot`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm active project, account, and region/zone:
   `gcloud config list && gcloud auth list`
2. Verify project boundary (prod vs non-prod) before running any mutating command (**principle-blast-radius-first**).

**Triage & Troubleshooting Scouts (read-only):**
- **Edge & Network:** Cloud Load Balancing backend health & HTTP 5xx logs (`resource.type="http_load_balancer"`), Cloud Armor blocks, Cloud DNS, VPC firewall rules, Cloud NAT port exhaustion, Private Service Connect.
- **Compute:** GKE cluster/node/pod events & Autopilot scaling, Cloud Run revision traffic splits & cold starts/concurrency limits, GCE serial console & preemptions.
- **Data & Storage:** Cloud SQL HA failover & `Query Insights`, Spanner CPU/lock contention, AlloyDB, Pub/Sub unacked message age, Memorystore evictions, GCS IAM/lifecycle policies.
- **Change Audit:** Cloud Audit Logs (`protoPayload.methodName`) for recent IAM, firewall, or deployment changes.

**Design & Change Guardrails:**
- Use Workload Identity Federation / GKE Workload Identity instead of exported Service Account JSON keys.
- Prefer Regional clusters, Regional Cloud SQL HA, and gradual traffic splits on Cloud Run / GKE Gateway API.
- Document rollback (previous Cloud Run revision traffic shift, GKE release channel/deployment rollback, Cloud SQL PITR) before any apply (**principle-reversibility-and-rollback**).
