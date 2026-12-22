# Connectivity triage

For timeouts, disconnects, DNS failures, packet loss, or "it works from here but not from there". Read-only: do not flush DNS, restart networking, or touch firewall or VPN settings while diagnosing.

Run probes **from the host or pod that has the problem**. A test from your laptop proves nothing about its path. Stop as soon as the evidence picks one fault domain.

## Pin the symptom

Record the exact hostname, port, and protocol the application uses, the source, the start time in UTC, whether it is constant or intermittent, and what still works from the same source.

## Probes, in order

| Question | Linux | macOS |
|---|---|---|
| Which resolver is configured? | `resolvectl status`, else `cat /etc/resolv.conf` | `scutil --dns` |
| What does the app's lookup path return? | `getent ahosts <host>` | `dscacheutil -q host -a name <host>` |
| Does the DNS server answer? | `dig +time=2 +tries=1 <host>` | same |
| Which route and source address? | `ip route get <ip>` | `route -n get <ip>` |
| Does the port open? | `nc -vz -w 5 <host> <port>` | `nc -vz -G 5 <host> <port>` |
| Is loss on the path? | `mtr -rwnc 20 <host>` | `traceroute -n -q 1 -m 20 <host>` |
| What is the process connected to? | `ss -tnp` | `nettop -n -L 3 -p <pid>` |

Time an HTTP(S) request with a safe read-only URL:

```bash
curl -sS -o /dev/null --connect-timeout 5 --max-time 15 \
  -w 'dns=%{time_namelookup} connect=%{time_connect} tls=%{time_appconnect} ttfb=%{time_starttransfer} total=%{time_total} code=%{http_code} ip=%{remote_ip}\n' \
  '<url>'
```

These times are cumulative from the start, so subtract neighbors to get each phase.

In Kubernetes, use `kubectl debug` for a pod with no tools. It creates a container, so get approval in production. Check NetworkPolicy, Service endpoints, and `ndots` search expansion before blaming the network.

## Read the evidence carefully

- **Refused** means the host answered and nothing listens there, or a firewall rejects it. **Timeout** usually means packets are dropped: a security group, firewall, or missing route.
- `dig` works but `getent` fails: look at `nsswitch.conf`, `/etc/hosts`, search domains, or split DNS.
- Failed `ping` may only mean ICMP is blocked. Successful `ping` says nothing about the port.
- Loss at one middle hop that later hops do not show is rate limiting, not loss.
- Small requests work and large ones hang: suspect MTU, especially over VPNs and tunnels.
- Works at first, then fails under load: suspect NAT port, conntrack, or connection pool exhaustion.
- Dies after a fixed idle time: suspect a load balancer, NAT, or firewall idle timeout.
- Slow first byte after fast TLS is usually the server working, not the network.

For an intermittent fault, repeat bounded probes across the failing window and match timestamps. If it does not reproduce, say so. Healthy probes afterwards do not clear the incident.

## Report

Tag each statement `observed`, `inferred`, or `unknown`, then name exactly one fault domain with low, medium, or high confidence:

`local host or LAN` · `DNS` · `path, firewall, or routing` · `remote service or application` · `inconclusive`

Finish with the one read-only check that would remove the most doubt. When probes disagree, `inconclusive` is the right answer.
