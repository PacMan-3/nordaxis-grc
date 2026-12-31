# 06 • Continuous configuration assurance

**Release decision.** Block release until the archive has a recovery replica. Three existing failures became six in the observed snapshot. Remediation resolved five and left one open.

**Résumé.** Maintenir le blocage de la mise en service. Sur six écarts, cinq sont corrigés. La réplication des archives reste à démontrer.

## Local policy pipeline

```mermaid
flowchart LR
    A[inventory.json] --> B[Terraform plan]
    B --> C[OPA policy]
    A --> D[Python checks]
    C --> E[Parity test]
    D --> E
    D --> F[OSCAL observations]
```

The Terraform contract selects one of three local snapshots. It provisions no resources. The same five controls apply to six services. A field must be the literal boolean true. Missing values fail. A new failure since baseline is drift. A failure carried forward is a continuing exception.

Run `python -m nordaxis.cloud` with Terraform 1.13+ and OPA 1.x on PATH. This generates offline plans and compares each Rego violation set with the Python evaluator. Run `python -m nordaxis gate` separately to enforce the final snapshot. It should exit **1** and print `archive/replicated` for the supplied case. In a copy, correct the final replica flag, rerun both checks and confirm that the gate returns zero. Never rewrite the original observation.

[Rule logic](rules.rego) · [Inventory](inventory.json) · [Crosswalk and exporter](../../nordaxis/cloud.py)

## Evidence and scope

The export command packages inventory.json, assessment-plan.json and assessment-results.json together. The [OSCAL assessment models](https://pages.nist.gov/OSCAL/documentation/schema/assessment-results-layer/) give assessors structured fields for results and evidence. This example uses version 1.1.2. The plan identifies a fictional boundary by URN. The underlying system security plan is outside this exercise. No authorization or regulatory conclusion is implied.

Archive remediation belongs to IT. Require evidence that a second copy can be restored and independently reconciled. A passing configuration flag alone is insufficient. See the [recovery exercise](../07-continuity/).
