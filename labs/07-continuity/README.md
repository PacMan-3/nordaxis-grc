# 07 • Business continuity and disaster recovery

**Exercise finding.** The ledger misses its 90-minute target by 12 minutes. The delay pushes payments 16 minutes beyond their objective. Accelerating ledger recovery fixes both timing misses. Credit decisions still need a more recent copy.

**Résumé.** La reprise accélérée du grand livre règle les retards de paiement. Les données de crédit ont toujours dix minutes de retard sur la cible. Le responsable du crédit doit valider une copie plus récente avant la reprise.

## Business impact analysis

| Process | Upstream | Target / finish (min) | Maximum / observed age (min) | Fallback |
|---|---|---:|---:|---|
| Identity | Declaration | 45 / 33 | 10 / 8 | Continuity roles |
| Ledger | Identity | 90 / 102 | 5 / 12 | Signed offline queue |
| Payments | Ledger | 120 / 136 | 15 / 6 | Hold release |
| Customer portal | Identity, ledger | 150 / 130 | 30 / 17 | Status notice |
| Customer care | Identity | 90 / 78 | 60 / 45 | Offline call log |
| Credit | Ledger, care | 240 / 186 | 60 / 70 | Defer decisions |
| Risk reporting | Ledger, payments | 360 / 248 | 240 / 90 | Flag prior report |

## Tabletop runbook

- **Minute 0.** The incident lead declares a processing interruption, records the cutoff and freezes posting. Assign a scribe and a second approver. Keep a timestamped record of each decision.
- **Minute 15.** Customer care issues the following exercise update. “Payment processing is delayed. Please retain your confirmation and avoid duplicate submissions. Our next update will follow in 30 minutes.”
- **Minute 33.** IT restores identity. Ledger and support recovery can now proceed in parallel. Each dependent service waits for its last prerequisite. The simulation assumes adequate parallel staff.
- **Minute 90.** The operations lead identifies the ledger breach. Escalate and retain queued requests. Verify integrity, copy age, missing transactions and totals before dual approval to resume.
- **Debrief.** Switch to the accelerated option and add a 30-minute mobilization delay. Record which services miss their objectives. Recommend a 32-minute ledger recovery procedure, a three-minute copy age and a separate credit replication review. Target times remain unchanged.

Recovery time objective (RTO) measures interruption duration. Recovery point objective (RPO) limits data loss measured as copy age. The chart marker is the time objective. Exposure multiplies each interruption by an assumed hourly impact. Shared impacts can overlap.

## Measured restoration

Run `python -m nordaxis drill` or select **Run restore drill** as analyst. The test creates a disposable SQLite ledger, copies 10,000 entries, posts one more and restores to a fresh path. It compares the backup-time digest, row count, amount and SQLite integrity result. A verified recovery still leaves one transaction to replay. Record elapsed milliseconds separately from the fictional service timeline.

[Recovery code](../../nordaxis/recovery.py)
