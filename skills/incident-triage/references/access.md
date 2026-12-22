# Safe access for triage

Set this up on a calm day. It turns the first 20 minutes of an incident into two. Every step creates access, so an administrator runs it and approves it.

The goal is a login that **cannot** do harm, so safety does not depend on the agent behaving well:

- **Separate:** one identity for triage, never a person's or the application's.
- **Read-only at the system itself:** no write grants. A read-only session setting is a seat belt, not a lock, because the session can switch it off.
- **Short-lived and logged:** single sign-on or expiring credentials, through a path that records who did what.
- **Small:** no client table data unless a problem needs it, a low connection limit, and time limits.

Check the current syntax in the vendor's documentation before running anything below.

## Getting to a host

Prefer the provider's access service over an open SSH port: AWS Systems Manager Session Manager, Google Cloud IAP, Azure Bastion, or a VPN or bastion with single sign-on.

- Create a user with no `sudo`. Add it to `systemd-journal` (or `adm` on Debian and Ubuntu) to read logs. Never add it to `docker`, which is the same as root.
- Reuse one connection so later commands are instant:

```text
Host acme-prod-*
    User triage
    IdentitiesOnly yes
    ControlMaster auto
    ControlPath ~/.ssh/cm-%C
    ControlPersist 10m
    ServerAliveInterval 15
```

`BatchMode=yes` makes a missing key fail at once instead of hanging on a password prompt.

## Kubernetes

Bind the built-in `view` ClusterRole, which leaves out Secrets, and add read access to nodes and metrics:

```yaml
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata: { name: triage-nodes }
rules:
  - apiGroups: [""]
    resources: [nodes]
    verbs: [get, list]
  - apiGroups: [metrics.k8s.io]
    resources: [nodes, pods]
    verbs: [get, list]
```

Bind both to a single sign-on group. Check that it cannot do more: `kubectl auth can-i --list` shows no `create`, `delete`, or `patch` on workloads, and no access to `secrets`. Config maps and logs are visible, and may hold secrets that someone put in the wrong place.

## Databases

These let the snapshot scripts run without access to table data. Reading a query plan needs `SELECT` on the tables involved, so grant that per case.

**PostgreSQL**

```sql
CREATE ROLE triage LOGIN CONNECTION LIMIT 3;   -- set the password with \password, or use IAM or certificates
GRANT pg_monitor TO triage;
ALTER ROLE triage SET default_transaction_read_only = on;
ALTER ROLE triage SET statement_timeout = '15s';
```

Keep the connection in `~/.pg_service.conf` and the password in `~/.pgpass`, never on the command line.

**MySQL**

```sql
CREATE USER 'triage'@'<bastion>' IDENTIFIED BY '<generated>' WITH MAX_USER_CONNECTIONS 3;
GRANT PROCESS, REPLICATION CLIENT ON *.* TO 'triage'@'<bastion>';
GRANT SELECT ON performance_schema.* TO 'triage'@'<bastion>';
GRANT SELECT, EXECUTE ON sys.* TO 'triage'@'<bastion>';
```

Store the login in a `[client_<name>]` section of `~/.my.cnf` with file mode 600.

**SQL Server**

```sql
CREATE LOGIN triage WITH PASSWORD = '<generated>';     -- or a Microsoft Entra group
GRANT VIEW SERVER PERFORMANCE STATE TO triage;         -- 2022 and later
-- GRANT VIEW SERVER STATE TO triage;                  -- 2019 and earlier
```

When connections run out, normal logins fail. Know the reserved way in beforehand: `reserved_connections` and `superuser_reserved_connections` in PostgreSQL, the administrative interface in MySQL, and the dedicated administrator connection in SQL Server.

## Cloud accounts

Use the provider's role that can view settings but not data, plus logs and metrics:

| Provider | Start from |
|---|---|
| AWS | `ViewOnlyAccess` with CloudWatch read access. `ReadOnlyAccess` can also read the contents of S3 objects and tables |
| Google Cloud | `roles/monitoring.viewer`, `roles/logging.viewer`, and viewer roles for the services in use |
| Azure | `Reader` with `Monitoring Reader` and `Log Analytics Reader` |

Give each client its own named profile, and pass it on every command. Do not rely on a default.

## Prove it, then record it

Try to break it: create a table, delete a pod, stop a service. Each must be refused. Then run the matching snapshot script. Write the working command, not the secret, in the client's memory under Environments.
