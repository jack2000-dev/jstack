### Vendor playbook: Kubernetes & Helm

**Lazy-loaded by `/tometo-mode` only when Kubernetes clusters, manifests, or Helm charts are in scope.** Pair with `incident-triage`, `infra-develop`, `infra-troubleshoot`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm cluster context and namespace before every command:
   `kubectl config current-context && kubectl config view --minify --output 'jsonpath={..namespace}'`
2. Never run `kubectl apply`, `delete`, `drain`, or `helm upgrade` against production without explicit approval and verified rollback (**principle-blast-radius-first**).

**Triage & Troubleshooting Scouts (read-only):**
- **Workloads:** `kubectl get pods -o wide`, `kubectl describe pod <pod>`, `kubectl logs <pod> --previous`, OOMKilled (`exit 137`), CrashLoopBackOff, ImagePullBackOff, probe failures, CPU throttling.
- **Scheduling & Nodes:** `kubectl get events --sort-by=.lastTimestamp`, `kubectl describe node <node>` (DiskPressure, MemoryPressure, PIDPressure, taints), HPA/VPA/Cluster Autoscaler events, PDBs blocking drains.
- **Networking & Ingress:** `kubectl get svc,endpoints,ingress,httproute,netpol`, CoreDNS latency/errors, Ingress controller/Envoy 5xx, TLS cert expiry (`cert-manager`).
- **Releases:** `helm history <release>`, ArgoCD/Flux sync & diff state.

**Develop & Maintain Guardrails:**
- Always lint and diff before apply: `helm lint`, `helm template`, `kubectl diff -f ...` (server-side dry-run).
- Enforce `resources.requests/limits` (avoid unnecessary CPU limits where throttling hurts p99), `PodDisruptionBudget`, topology spread constraints, readiness/liveness probes, and non-root security contexts.
- Rollback path: `kubectl rollout undo deployment/<name>` or `helm rollback <release> <revision>` verified before upgrade (**principle-reversibility-and-rollback**).
