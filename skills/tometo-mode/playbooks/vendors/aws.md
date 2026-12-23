### Vendor playbook: AWS

**Lazy-loaded by `/tometo-mode` only when AWS resources are in scope.** Pair with `incident-triage`, `infra-architect`, `infra-develop`, `infra-troubleshoot`, or `infra-maintain`.

**Pre-flight (always read-only first):**
1. Confirm account, IAM principal, and region before any action:
   `aws sts get-caller-identity && aws configure list`
2. Verify blast radius by account/region/AZ isolation (**principle-blast-radius-first**). Never assume `default` profile is non-prod.

**Triage & Troubleshooting Scouts (read-only):**
- **Edge & Network:** ALB/NLB target health (`elbv2 describe-target-health`), CloudFront 5xx, Route 53 health checks, VPC Flow Logs, Security Group / NACL / Transit Gateway route tables, NAT Gateway port allocation errors.
- **Compute:** ECS task stopped reasons, EKS node/pod events, EC2 status checks & instance retirement, Lambda throttles/cold-starts/DLQ depth, Auto Scaling Group activities.
- **Data & Storage:** RDS/Aurora failover events, Enhanced Monitoring, Performance Insights, DynamoDB `ThrottledRequests`, ElastiCache evictions, SQS `ApproximateAgeOfOldestMessage`, EBS IOPS/burst balance.
- **Change Audit:** CloudTrail `lookup-events` for recent IAM, SG, Route 53, or deploy mutations.

**Design & Change Guardrails:**
- Separate AWS accounts (or OUs) for prod vs staging; least-privilege IAM roles (OIDC/IRSA/Pod Identity — never static long-lived IAM keys).
- Prefer Multi-AZ for stateful services (RDS/Aurora/ElastiCache) with automated PITR backups and tested restore drills.
- Before any `apply` or mutation, document rollback (previous task definition / AMI / Launch Template / Route 53 weighted shift) (**principle-reversibility-and-rollback**).
