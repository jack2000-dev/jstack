#!/bin/sh
# Read-only first look at one Kubernetes namespace. Uses only `get`, `top`, and `logs`.
# The context is required, so this never runs against whatever cluster happens to be active.
#
#   snapshot-k8s.sh <context> <namespace>

if [ $# -ne 2 ]; then
	echo "usage: $0 <context> <namespace>" >&2
	kubectl config get-contexts -o name >&2
	exit 2
fi
ns="$2"
k() { kubectl --context "$CTX" --request-timeout=8s "$@" 2>&1; }
CTX="$1"
# A check that was refused must never read as "none".
only() { awk '/^(Error|error|Unable|The connection)/ {print "CHECK FAILED: " $0; n++; next} '"$1"' END {if (!n) print "none"}'; }
section() { printf '\n== %s\n' "$1"; }

section "target"
echo "context=$CTX namespace=$ns utc=$(date -u +%Y-%m-%dT%H:%M:%SZ)"
k get --raw /readyz >/dev/null || { echo "cannot reach the cluster with this context"; k get --raw /readyz; exit 1; }

section "nodes not ready or under pressure"
k get nodes -o jsonpath='{range .items[*]}{.metadata.name}{" unschedulable="}{.spec.unschedulable}{range .status.conditions[*]}{" "}{.type}={.status}{end}{"\n"}{end}' |
	only '/ Ready=(False|Unknown)/ || /Pressure=True/ || /unschedulable=true/ {print; n++}'

section "workloads missing replicas"
k get deploy,statefulset,daemonset -n "$ns" --no-headers |
	only '{split($2, r, "/"); if ($1 ~ /^daemonset/) {if ($2 != $4) {print; n++}} else if (r[1] != r[2]) {print; n++}}'

section "pods not running, not ready, or restarting"
pods=$(k get pods -n "$ns" --no-headers -o wide)
echo "$pods" | only '{split($2, r, "/"); if (($3 != "Running" && $3 != "Completed") || ($3 == "Running" && r[1] != r[2]) || $4+0 > 0) {print; n++}}' | head -n 20

section "why containers last stopped"
k get pods -n "$ns" -o jsonpath='{range .items[*]}{.metadata.name}{range .status.containerStatuses[*]}{" "}{.name}{" restarts="}{.restartCount}{" last="}{.lastState.terminated.reason}{"/"}{.lastState.terminated.exitCode}{" waiting="}{.state.waiting.reason}{end}{"\n"}{end}' |
	grep -E 'last=[A-Za-z]|waiting=[A-Za-z]|^Error' | head -n 15

section "warning events, newest last"
k get events -n "$ns" --field-selector type=Warning --sort-by=.lastTimestamp --no-headers | tail -n 15

section "services with no ready backend"
k get endpointslices -n "$ns" -o jsonpath='{range .items[*]}{.metadata.labels.kubernetes\.io/service-name}{" ready="}{.endpoints[*].conditions.ready}{"\n"}{end}' |
	only '!/ready=.*true/ {print; n++}'

section "recent rollouts, newest last"
k get replicasets -n "$ns" --sort-by=.metadata.creationTimestamp -o custom-columns='CREATED:.metadata.creationTimestamp,NAME:.metadata.name,WANT:.spec.replicas,READY:.status.readyReplicas,IMAGE:.spec.template.spec.containers[*].image' | tail -n 8

section "autoscalers and claims"
k get hpa,pvc -n "$ns" --no-headers

section "highest usage"
k top pods -n "$ns" --sort-by=memory | head -n 8
k top nodes | head -n 8

worst=$(echo "$pods" | awk '$4+0 > 0 || $3 ~ /BackOff|Error/ {print $4+0, $1}' | sort -rn | awk 'NR==1 {print $2}')
if [ -n "$worst" ]; then
	section "last log lines before $worst restarted"
	k logs -n "$ns" "$worst" --all-containers --previous --tail=25 --prefix
fi
printf '\n== end\n'
