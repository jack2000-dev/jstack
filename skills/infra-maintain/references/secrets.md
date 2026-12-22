# Secrets: storage, delivery, rotation

Never print a secret into the chat, a log, a command line, or an incident file. Check that it exists, or compare versions, instead of showing its value.

## Choose the least secret that works

1. **None.** Workload identity: IRSA or Pod Identity, GKE Workload Identity, Azure Workload Identity, OIDC from CI.
2. **Short-lived.** Issued on demand and expiring by itself, such as Vault database credentials or IAM database authentication.
3. **Stored and rotated.** A cloud secret manager or Vault KV, with an owner, a consumer list, and a rotation date.

A static cloud key in CI variables is a finding, not an option.

## Delivery

- **Kubernetes:** External Secrets Operator or the Secrets Store CSI driver. A Kubernetes Secret is base64, not encryption, so enable encryption at rest and restrict RBAC. Check the served version with `kubectl api-resources --api-group=external-secrets.io` before copying a manifest.
- **Reload:** environment variables are read once at start. Changing the secret does nothing until the pod restarts. Mounted files update, but only if the app rereads them, and `subPath` mounts never update.
- **Terraform and OpenTofu:** a value read through a data source or passed to a normal argument is stored in state in plain text, and `sensitive = true` only hides it from output. Let the service manage it (`manage_master_user_password` on RDS), or use write-only arguments where the tool and provider versions support them. Encrypt and restrict state either way.
- **CI:** masking matches exact strings, so an encoded or split secret still leaks. Do not expose secrets to jobs that run code from forks.

## Planned rotation

Both values must work during the change (**principle-reversibility-and-rollback**).

1. **List every consumer** from access logs, not memory. An unknown consumer is the outage.
2. **Add the new credential.** The old one still works. For databases, alternate between two users.
3. **Deploy it** to consumers, canary first, and force the reload.
4. **Prove the new one is used** and that the old one has had no use for a full business cycle, including weekly and monthly jobs.
5. **Disable the old one, wait, then delete it.** Disabling can be undone.
6. **Automate the next rotation** and alert before expiry.

Encryption keys differ: keep old key versions for as long as any data or backup needs them.

## A secret has leaked

This is an incident. Go to `/incident-triage`.

1. **Revoke or rotate now.** Overlap is a luxury here. Weigh the outage against the exposure, and get approval for a production cutoff.
2. **Check what it was used for** since the first exposure, not since discovery.
3. **Remove the copy** from code, logs, images, and tickets. Rewriting Git history does not make a leaked secret safe again.
4. **Prevent the next one:** `gitleaks` or `trufflehog` in pre-commit and as a blocking CI check.

**Report:** the secret's name (never its value), consumers, overlap window, proof of use of the new and non-use of the old, revocation time, and next rotation date.
