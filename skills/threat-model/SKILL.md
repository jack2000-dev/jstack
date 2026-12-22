---
name: threat-model
description: Find how a system could be attacked and which controls are missing, using data flows, trust boundaries, STRIDE, and attack paths, ending in ranked fixes with owners. Use for /threat-model, security design review, new internet-facing or multi-tenant infrastructure, or changes to identity, secrets, networking, or client data.
disable-model-invocation: true
---

# Threat model

Find the few attack paths that matter and close them. A long list of generic threats is a failure: every threat names a real component, a real path, and evidence of whether a control exists.

Work read-only, on systems the user owns or is authorized to assess. Do not exploit anything. Proof is a config line, a policy evaluation, or a denied request in staging.

## 1. Draw the system

From the IaC, configs, and code, not from memory, produce a Mermaid data-flow diagram showing:

- Entry points, including CI/CD, admin consoles, VPNs, vendor access, and webhooks
- Data stores and what sensitive data each holds, including backups, logs, and exports
- Every identity, human and machine, and what it can reach
- Trust boundaries, wherever privilege, tenant, network, or ownership changes

Then list what an attacker would want: client data, credentials, the ability to deploy, availability, money.

## 2. Walk each boundary crossing with STRIDE

| | Ask of every flow that crosses a boundary |
|---|---|
| **S**poofing | Can someone act as this caller? Are credentials long-lived, shared, or reused across environments? |
| **T**ampering | Can data, artifacts, images, or state files change without being noticed? |
| **R**epudiation | Would you know who did it? Can the actor delete the log? |
| **I**nformation disclosure | What leaks through backups, logs, errors, metadata endpoints, or public buckets? |
| **D**enial of service | What is unbounded: connections, queries, queue depth, cost? |
| **E**levation of privilege | Can this identity grant itself more, or reach a stronger one? |

Write only threats that apply. For a skipped category, give the reason in a few words.

## 3. Build the paths for the top assets

For the one to three assets that matter most, trace the cheapest route from an entry point to the asset. Mark steps that all must succeed (AND) and steps that are alternatives (OR). Break the path at the step where one control blocks the most routes.

## 4. Check controls, then rank

For each threat, find the control and test that it works: read the effective policy, not the intended one. Mark it `verified`, `present, not tested`, or `missing`. Prefer a control that prevents, then one that detects, then one that limits damage. A high-impact path needs more than one.

Rank by impact on the asset, then by how easy the path is for a realistic attacker. Say why in one line instead of multiplying invented scores. Label anything you could not confirm `inferred`.

## 5. Close it out

- Turn each accepted fix into a change with an owner and a check that fails if it regresses (**principle-encode-lessons-in-structure**).
- Record each accepted risk with who accepted it and when it is reviewed.
- Finding leaked credentials or signs of a live compromise ends this exercise. Report it now and go to `/incident-triage`. Never paste the secret.
- For a high-stakes design, have `/interrogate` attack the result.

**Reply:** the diagram, the top attack paths in plain words, a table of threat, component, control status, evidence, fix, and owner, then accepted risks and what was not assessed.
