### Vendor playbook: Kubernetes security

**Lazy-loaded by `/tometo-mode` only when cluster access, isolation, or workload hardening is in scope.** Load `vendors/kubernetes` first for context checks. Pair with `infra-architect`, `infra-develop`, `infra-maintain`, or `/threat-model`.

**Audit (read-only):**
- **Who can do what:** `kubectl auth can-i --list --as=system:serviceaccount:<ns>:<sa> -n <ns>`, then every binding to `cluster-admin`:
  `kubectl get clusterrolebindings -o json | jq -r '.items[] | select(.roleRef.name=="cluster-admin") | "\(.metadata.name): \([.subjects[]? | "\(.kind)/\(.namespace // "-")/\(.name)"] | join(", "))"'`
- **Pod Security level:** `kubectl get ns -L pod-security.kubernetes.io/enforce`. An empty value means the cluster default, which is usually no restriction.
- **Isolation:** `kubectl get netpol -A`. A namespace with none allows all traffic.
- **Risky pods:** privileged, host namespaces, `hostPath`, running as root, mutable image tags.

**RBAC:**
- One ServiceAccount per workload, and `automountServiceAccountToken: false` unless it calls the API. Prefer a Role to a ClusterRole.
- Treat these as admin-equivalent: `escalate`, `bind`, `impersonate`, wildcards, and creating pods in a namespace that holds a stronger ServiceAccount.
- `list` or `watch` on secrets returns their contents, exactly like `get`. `resourceNames` cannot restrict `create`.

**Pod Security:**
- PodSecurityPolicy was removed in v1.25. Use the namespace labels of Pod Security Admission, plus Kyverno, Gatekeeper, or ValidatingAdmissionPolicy for rules it cannot express.
- Preview before enforcing, because `enforce` blocks new pods, including the next restart:
  `kubectl label --dry-run=server --overwrite ns <ns> pod-security.kubernetes.io/enforce=restricted`
- Roll out as `warn` and `audit` first, fix what shows up, then `enforce`, one namespace at a time.

**NetworkPolicy:**
- The CNI must enforce it. Otherwise the policy is accepted and does nothing. Prove it with a connection that should be denied.
- Policies only add permissions. Traffic is restricted once any policy selects the pod for that direction.
- Default deny on egress also blocks DNS. Apply the DNS allowance first:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-dns
spec:
  podSelector: {}
  policyTypes: [Egress]
  egress:
    - to:
        - namespaceSelector:
            matchLabels:
              kubernetes.io/metadata.name: kube-system
          podSelector:
            matchLabels:
              k8s-app: kube-dns
      ports:
        - { protocol: UDP, port: 53 }
        - { protocol: TCP, port: 53 }
```

  Check the DNS pod labels on your distribution. NodeLocal DNSCache needs its own rule.

**Rollout guardrails:**
- Every item here can cause an outage. Apply to staging, then one production namespace, with approval and the previous manifests saved for rollback (**principle-reversibility-and-rollback**).
- Keep a tested break-glass admin path before you tighten RBAC or admission (**principle-blast-radius-first**).
- Prove both directions: what must work still works, and what must be denied is denied (**principle-prove-it-works**).
