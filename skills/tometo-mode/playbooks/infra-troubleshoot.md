### Infra troubleshoot

**Diagnose non-SEV1 or post-mitigation infrastructure, OS, networking, Kubernetes, container, storage, and distributed-system failures systematically using USE and RED methods.**

**Dispatch plan:**
- **Sub-agents:** None while one layer is suspect. When several are open, 1 read-only `tometo-agent` scout per open layer:
  1. **Host & Runtime Scout** — CPU, memory, swap, OOM, file descriptors, cgroups, disk I/O, kernel logs (`dmesg`, `journalctl`), container/pod status.
  2. **Network & Edge Scout** — DNS resolution, TCP/TLS handshakes, routing tables, firewall/SG/NetworkPolicy rules, load balancer health checks, upstream timeouts.
  3. **Service & Dependency Scout** — application logs, thread/connection pools, queues, DB locks/latency, recent config/version drift.
- **Where:** Read-only inspection on the affected host/cluster/telemetry; reproduce in staging/local before proposing production fixes.
- **When:** Whenever an infrastructure component is degraded, flapping, leaking resources, or failing health checks.

**Steps:**
1. **Define the exact symptom and boundary.** What fails, for which traffic/hosts/zones, since what UTC timestamp, and what still works?
2. **Apply USE (for resources) and RED (for services) in parallel.** Use `/infra-troubleshoot` to inspect Utilization, Saturation, Errors and Rate, Errors, Duration across layers (L3/L4/L7/OS/Runtime/Data).
3. **Binary-search the failing layer.** Eliminate healthy layers with real command output or telemetry (**principle-evidence-over-intuition**). Do not guess across layers.
4. **Confirm root cause with a targeted probe.** Prove the mechanism (e.g., `dig`/`curl -v`/`ss`/`kubectl describe`/`EXPLAIN`/strace/tcpdump/metric correlation) — never ship a speculative tweak (**principle-fix-root-causes**).
5. **Design minimal fix + rollback + permanent guard.** Produce the smallest fix, verify rollback (**principle-reversibility-and-rollback**), and add an alert, limit, or check so the failure mode is caught automatically next time (**principle-encode-lessons-in-structure**).
6. **Verify on the same surface.** Confirm the symptom is gone and no secondary saturation appeared (**principle-prove-it-works**).

**Reply:** symptom, eliminated layers, proven root cause (with raw evidence), recommended fix + rollback, and verification check.
