# 01 • Enterprise GRC platform

**Decision.** Should Payments accept its recovery exposure until the next exercise? Start on the risk heatmap and open R-001. The case has 150 service risks, 12 departments, 2,500 assets and 100 local controls. At intake 70 risks score 12 or higher. Oversight should prioritize overdue high-impact cases.

**Résumé.** Sur 150 risques, 70 atteignent au moins 12 sur 25. Les responsables doivent expliquer les écarts, fixer une échéance et soumettre les demandes d'acceptation à une deuxième personne.

## Walk through one decision

1. Select **Risk register**, search for R-001 and open the row. Follow A.8.13 to IT-07. Examine backup failures and distinguish them from missing evidence.
2. Select the viewer badge. Use the analyst code printed by the server. Reopen R-001 and record a treatment or request a time-limited acceptance. Enter an expiry after 30 September 2026 and a reason.
3. Switch to the reviewer role. Check the activity log. Return a weak justification or accept the proposal. For a treatment, supply a new likelihood and cite the retest. A score of 12 or higher sends the case back.
4. Reload and compare both versions in **Activity**. A stale browser write fails with a conflict. Accepted exposure stays on the heatmap.

## Local scoring policy

Likelihood ranges from 1 (exceptional) to 5 (routine). Impact ranges from 1 (localized delay) to 5 (critical service interruption or significant disclosure). Multiply both for the inherent score. The exercise provisionally reduces likelihood by one for an implemented control and by one additional point for an owner attestation with initial likelihood 4 or 5. Ratings are Low 1–5, Moderate 6–11, High 12–19 and Critical 20–25. These are local assumptions. Management assertions need independent corroboration before anyone relies on them.

Each of the ten service areas receives fifteen defined scenarios. The first five payment risks correspond to the [financial model](../03-quantification/). A qualitative score is ordinal and cannot be converted directly into dollars. Owners are accountable departments. Review dates are evaluated at the exercise cutoff.

[Scoring logic](../../nordaxis/governance.py) · [Decision transactions](../../nordaxis/store.py) · [Architecture](../../docs/architecture.md)
