# 02 • IT general controls audit

**Conclusion.** Preserve all 174 release exceptions. A new access snapshot supports four clean follow-up tests. It cannot establish that last year's approvals occurred on time.

**Résumé.** Les contrôles d'accès se sont améliorés. Les 174 écarts de changement restent au dossier. Une nouvelle période de vérification est nécessaire pour juger de la correction.

## Audit working paper

Test the full synthetic population, record each exception and repeat the same queries on a separate follow-up snapshot. The three annual transaction populations contain 6,320 records in total. Their monthly pass rate is weighted by test instance. Identity tests overlap, so adding the exception counts does not give a count of people.

| Test and criterion | Baseline exceptions / tested | Follow-up | Owner | Required evidence |
|---|---:|---:|---|---|
| IT-01 • No live grant beyond exit + 24h | 24 / 430 | 0 / 430 | People | Daily exit reconciliation |
| IT-02 • Independent administrator approval | 47 / 786 | 0 / 735 | Security | Ticket and approver |
| IT-03 • Separate creation and release | 16 / 959 | 0 / 957 | Payments | Incompatible role report |
| IT-04 • Review within 90 days | 258 / 9,594 | 0 / 9,507 | IT | Owner attestations |
| IT-05 • Approval before deployment | 174 / 5,000 | 174 / 5,000 | IT | New release sample |
| IT-06 • Severity-based response window | 38 / 1,200 | 38 / 1,200 | Security | New tickets and escalation trail |
| IT-07 • Successful copy and restore proof | 9 / 120 | 9 / 120 | IT | Restore log with signed reconciliation |
| IT-08 • Second factor on enabled grants | 115 / 9,594 | 26 / 9,507 | Security | Updated MFA export |

## Finding IT-05 • High priority

The release process permits missing, late or self-approved changes. That design leaves the team unable to demonstrate independent authorization before deployment. Use a preventive approval gate and a separate emergency path with independent review. IT owns implementation by 31 October. Risk should reperform the query on the next month of changes and close only after checking the full population and any approved exceptions.

The simulated access remediation revokes conflicts and unapproved administrator rights, completes overdue reviews and enables MFA for a subset. Terminations occurred at least two days before cutoff. No inference is made about the first 24 hours. Severity targets are 15, 60 and 240 minutes. Missing backup evidence prevents assurance even where the copy job succeeded.

## Reperform

Run `python -m nordaxis audit`. Then run `python -m nordaxis export`, extract NordAxis-Q3.zip, and pass the extracted evidence folder to `python -m nordaxis audit --evidence PATH --out out/review`. Use lab records only. Replace access.csv in a **copy** with followup_access.csv to reproduce the second column. Investigate any unmatched employee or duplicate ID before interpreting the report. In the UI, assign a correction as analyst and validate as reviewer. Outstanding exceptions keep the action open.

[SQL tests](../../nordaxis/audit.sql) · [Fixtures and follow-up](../../nordaxis/itgc.py)
