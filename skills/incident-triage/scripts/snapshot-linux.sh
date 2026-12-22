#!/bin/sh
# Read-only first look at a Linux host. Writes nothing on the server, needs no root,
# and gives every command a time limit. Prints process names, never their arguments,
# because arguments often hold passwords.
#
#   ssh -o BatchMode=yes -o ConnectTimeout=5 <host> 'sh -s' < snapshot-linux.sh
#   ssh <host> 'sh -s -- nginx' < snapshot-linux.sh     # also show this systemd unit

unit="${1:-}"
LC_ALL=C
export LC_ALL
PATH="$PATH:/usr/sbin:/sbin"

section() { printf '\n== %s\n' "$1"; }
have() { command -v "$1" >/dev/null 2>&1; }
run() {
	if ! have "$1"; then echo "($1 not installed)"; return; fi
	if have timeout; then timeout 8 "$@" 2>&1; else "$@" 2>&1; fi || echo "(exit $? from $1)"
}

section "identity"
echo "host=$(uname -n) kernel=$(uname -r) utc=$(date -u +%Y-%m-%dT%H:%M:%SZ) user=$(id -un)"
[ -r /etc/os-release ] && sed -n 's/^PRETTY_NAME=//p' /etc/os-release
grep -qaE 'docker|kubepods|containerd' /proc/1/cgroup 2>/dev/null || [ -f /.dockerenv ] && echo "note: this is a container, so memory and CPU below may describe the node"

section "load (compare with the CPU count)"
echo "cpus=$(getconf _NPROCESSORS_ONLN) $(run uptime)"

section "pressure (share of time work was stalled)"
for r in cpu memory io; do
	[ -r "/proc/pressure/$r" ] && sed "s/^/$r /" "/proc/pressure/$r"
done

section "memory"
run free -m

section "cpu, swap, and disk wait (ignore the first row, it is an average since boot)"
run vmstat 1 4

section "disks 80% full or more, by space then by inodes (only headers means none)"
run df -P -x tmpfs -x devtmpfs -x overlay -x squashfs | awk 'NR==1 || $5+0 >= 80'
run df -Pi -x tmpfs -x devtmpfs -x overlay -x squashfs | awk 'NR==1 || $5+0 >= 80'
echo "read-only mounts: $(awk '$4 ~ /^ro(,|$)/ && $3 ~ /^(ext|xfs|btrfs|zfs)/ {printf "%s ", $2}' /proc/mounts)"

section "disk latency"
if have iostat; then run iostat -xz 1 2 | awk '/^Device/ {n++} n>=2'; else echo "(iostat not installed)"; fi

section "top processes by cpu, then by memory"
run ps -eo pid,user,pcpu,pmem,rss,etime,stat,comm --sort=-pcpu | head -n 9
run ps -eo pid,user,pcpu,pmem,rss,etime,stat,comm --sort=-rss | head -n 9
echo "stuck in disk wait (state D): $(ps -eo stat= | grep -c '^D')"

section "network sockets"
run ss -s
have ss && echo "listen queues that are filling up:" && run ss -ltn | awk 'NR>1 && $2+0 > 0 {print "  " $4 " waiting=" $2 " limit=" $3; n++} END {if (!n) print "  none"}'
[ -r /proc/sys/net/netfilter/nf_conntrack_count ] &&
	echo "conntrack $(cat /proc/sys/net/netfilter/nf_conntrack_count) of $(cat /proc/sys/net/netfilter/nf_conntrack_max)"
echo "open files $(awk '{print $1 " of " $3}' /proc/sys/fs/file-nr)"

section "failed services"
have systemctl && run systemctl --failed --no-legend --plain | head -n 15

section "kernel problems in the last 2 hours"
# An unreadable log must not look like a quiet one.
bad='out of memory|oom-kill|killed process|i/o error|remount|hung task|segfault|link is down|table full|throttl'
if have journalctl && [ -n "$(run journalctl -k -q -n 1 --no-pager 2>/dev/null)" ]; then
	run journalctl -k -q --since "-2h" --no-pager -o short-iso | grep -iE "$bad" | tail -n 15
elif dmesg >/dev/null 2>&1; then
	echo "(from dmesg, not limited to 2 hours)"
	dmesg | grep -iE "$bad" | tail -n 15
else
	echo "CHECK FAILED: this user cannot read the kernel log"
fi

section "recent changes (packages, reboots)"
for f in /var/log/dpkg.log /var/log/dnf.rpm.log; do
	[ -r "$f" ] && grep -E ' (install|upgrade|remove) |Installed|Upgraded|Erased' "$f" | tail -n 6
done
run last -x -n 4 reboot

if [ -n "$unit" ]; then
	section "service $unit"
	run systemctl show "$unit" -p ActiveState,SubState,NRestarts,ExecMainStatus,ActiveEnterTimestamp,MemoryCurrent
	run journalctl -u "$unit" --since "-1h" -p warning --no-pager -o short-iso | tail -n 25
fi
printf '\n== end\n'
