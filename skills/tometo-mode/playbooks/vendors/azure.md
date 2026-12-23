### Vendor playbook: Microsoft Azure

**Lazy-loaded by `/tometo-mode` only when Azure resources are in scope.** Pair with `incident-triage`, `infra-architect`, `infra-develop`, `infra-troubleshoot`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm subscription, tenant, and active identity:
   `az account show --output table`
2. Verify Resource Group and subscription scope before any write (**principle-blast-radius-first**).

**Triage & Troubleshooting Scouts (read-only):**
- **Edge & Network:** Front Door / Application Gateway backend health & WAF logs, Azure DNS, NSG/UDR effective routes, Private Endpoints / Private DNS Zones, SNAT port exhaustion on Load Balancer / NAT Gateway.
- **Compute:** AKS node pool/pod events, Container Apps revision traffic, App Service slots & HTTP 5xx, VMSS health probes.
- **Data & Storage:** Azure SQL / Managed Instance Query Store & DTU/vCore saturation, Cosmos DB 429 throttling, Service Bus dead-letter queues, Storage Account throttling.
- **Change Audit:** Azure Activity Log (`az monitor activity-log list`) for recent RBAC, network, or deployment changes.

**Design & Change Guardrails:**
- Use Managed Identities / Workload Identity Federation instead of client secrets; store secrets in Key Vault with soft-delete + purge protection.
- Use Availability Zones (zones 1/2/3) and deployment slots / canary traffic splitting.
- Document rollback (slot swap, previous AKS revision, Azure SQL PITR) before any apply (**principle-reversibility-and-rollback**).
