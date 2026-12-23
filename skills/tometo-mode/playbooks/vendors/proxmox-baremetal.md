### Vendor playbook: Proxmox & Bare-Metal Linux

**Lazy-loaded by `/tometo-mode` only when Proxmox VE, KVM/LXC, ZFS, or bare-metal Linux servers are in scope.** Pair with `incident-triage`, `infra-architect`, `infra-troubleshoot`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm hostname, cluster quorum, and node status:
   `hostname -f && pvecm status 2>/dev/null || true`
2. Verify storage health and fresh backups (`vzdump` / Proxmox Backup Server) before any maintenance, kernel upgrade, or storage change (**principle-reversibility-and-rollback**).

**Triage & Troubleshooting Scouts (read-only):**
- **Host & Hardware:** `dmesg -T | tail -n 50`, `journalctl -p err --since "2h ago"`, `smartctl -H`, `sensors`, ECC/MCE errors, CPU/RAM/swap (`vmstat`, `free -h`, `uptime`).
- **Storage & ZFS:** `zpool status -x`, `zpool iostat -v 1 3`, `zfs list`, `df -h`, `df -i`, `lsblk`, Ceph health (`ceph -s` if clustered). Watch for ZFS pool >80% full, degraded vdevs, or scrub/resilver I/O contention.
- **Virtualization & Containers:** `qm list`, `pct list`, `pvesh get /cluster/resources`, VM/LXC memory ballooning, OOM kills, and Proxmox task logs (`/var/log/pve/tasks/`).
- **Network:** `ip -br a`, `ip route`, Linux bridge/VLAN config (`/etc/network/interfaces`), `ss -s`, `nft list ruleset` / `iptables -S`, WireGuard/Tailscale/VPN tunnels.

**Maintenance Guardrails:**
- Snapshot/backup VMs/LXCs before upgrades; migrate workloads off a node before rebooting in a cluster; keep quorum healthy (odd number of nodes or QDevice).
- Always have out-of-band recovery (IPMI/iDRAC/PiKVM or console rollback timer like `at` job reverting firewall/network config) before editing remote network or firewall rules (**principle-blast-radius-first**).
