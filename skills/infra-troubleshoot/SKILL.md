---
name: infra-troubleshoot
description: Systematic infrastructure troubleshooting and debugging across Linux/OS, networking (DNS, TCP/TLS, routing, load balancers), Kubernetes/containers, storage/I/O, and distributed systems using USE and RED methods. Use for /infra-troubleshoot or debugging infra failures.
disable-model-invocation: true
---

# Infrastructure Troubleshoot

Binary-search infrastructure failures from evidence — never guess across layers (**principle-evidence-over-intuition**, **principle-fix-root-causes**).

## 1. Method: USE (Resources) & RED (Services)

- **USE (for hosts, nodes, pools, disks, NICs):**
  - **Utilization:** % busy (CPU, memory, disk, network, connection pool)
  - **Saturation:** queue depth, run-queue length, CPU throttling, swap/page faults, pending pods
  - **Errors:** packet drops, retransmits, OOMKills, I/O errors, TLS/DNS failures
- **RED (for services, APIs, ingress, databases):**
  - **Rate:** requests/sec, queries/sec
  - **Errors:** 4xx/5xx, failed jobs, timeouts, deadlocks
  - **Duration:** p50, p95, p99 latency distributions

## 2. Read-Only Diagnostic Checklist by Layer

Always start read-only (**principle-blast-radius-first**):

- **First look:** the read-only snapshot scripts in `../incident-triage/scripts/` cover a Linux host or a Kubernetes namespace in one run.
- **Linux / Host / Container:** `uptime`, `dmesg -T | tail`, `journalctl -u <svc> --since "1h ago"`, `free -h`, `df -h`, `df -i` (inodes!), `vmstat 1 5`, `iostat -xz 1 3`, `ss -s`, `ulimit -n`.
- **Network / DNS / TLS:** `dig +trace <host>`, `curl -svI --connect-timeout 5 <url>`, `openssl s_client -connect <host>:443 -servername <host>`, `ss -tinp`, `ip route`, `mtr -rwzbc 20 <host>`.
  For a timeout, disconnect, DNS failure, or packet loss, follow [`references/connectivity.md`](references/connectivity.md) to isolate one fault domain.
- **Kubernetes:** `kubectl get events --sort-by=.lastTimestamp`, `kubectl describe pod <pod>`, `kubectl logs <pod> --previous`, `kubectl top nodes/pods`, `kubectl get pdb,hpa,netpol`.
- **Databases:** use `/database-troubleshoot`.

## 3. Output Standard

Every troubleshooting report states:
1. Exact symptom and UTC start time.
2. Layers checked and eliminated (with raw output).
3. Proven root cause (with the specific probe that confirmed it).
4. Minimal fix + verified rollback + structural guard (alert, limit, or check) so it doesn't recur (**principle-encode-lessons-in-structure**).
