---
name: infra-architect
description: Design new infrastructure or a redesign for cloud, hybrid, or on-premises systems, covering topology, failure and recovery, security boundaries, observability, and monthly cost, before any IaC is written. Use for /infra-architect.
disable-model-invocation: true
---

# Infrastructure architect

Settle the design before writing IaC. If the tools are not chosen, run [`tech-selection`](../tometo-mode/playbooks/tech-selection.md) first. Read the existing IaC so the design fits what is there.

**Agree first:** load and bursts, what holds state, availability target, how much data may be lost (RPO) and how long recovery may take (RTO), data location rules, and the monthly budget.

## The design contains

1. **Topology** as a Mermaid diagram: entry points, networks, compute, data, queues, and outside dependencies.
2. **Failure table:** for each part, how it fails, how you notice, what else it takes down, and how you recover. Include a lost zone, a failed primary database, an expired certificate, a bad deploy, and a leaked secret.
3. **Security:** network segments, least-privilege roles, where secrets live, and encryption. Run `/threat-model` when it faces the internet, serves several tenants, or holds client data.
4. **IaC layout:** separate state by how often it changes and how much it can break, such as network, data, compute, edge. Pin versions.
5. **Signals:** the alerts, from `/slo`, and log retention.
6. **Cost** per month from official prices, per `../tometo-mode/references/cost.md`, with a cheaper option.

## The bar

- No single point of failure on a path that promises 99.9% or more.
- Every store has automated backups and a tested restore.
- An expensive or unusual design goes through `/interrogate`, or `/arena` for competing designs.

Use up to three scouts only when compute and network, data and recovery, and security and cost are large enough to split.

**Reply:** the design in a paragraph, diagram, failure table, security summary, cost with sources and the cheaper option, and build steps for `infra-develop` that can each be verified.
