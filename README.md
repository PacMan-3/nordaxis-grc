# NordAxis Financial

**Seven connected governance, risk and compliance labs for a fictional Montréal financial services company.** Start with a failed control, trace it to a business service, compare treatment options and document a decision.

[Five-minute walkthrough](docs/walkthrough.md) · [Committee brief in English and French](docs/committee.pdf) · [Excel working papers](docs/working-papers.xlsx) · [Architecture and testing](docs/architecture.md)

![Risk office dashboard with control history and a drillable risk heatmap](docs/overview.png)

## Start with a case

An audit finds **24 enabled grants after employee exits**. The team revokes access, but **26 MFA exceptions** remain after remediation. Separately, a payment processor's assurance letter excludes the contracted service. Decide whether to accept exposure, invest in controls or pause onboarding.

The common dataset represents 1,000 employees in 12 departments, 2,500 assets, 10,000 grants, 5,000 deployments and 12 months of transactional evidence. It is entirely synthetic. The review cutoff is 30 September 2026.

| Lab | Question | What you can inspect |
|---|---|---|
| [01 · Enterprise GRC](labs/01-enterprise/) | Who accepts the remaining risk? | 150 risks, heatmap, role separation and decision log |
| [02 · IT general controls](labs/02-itgc/) | Did controls operate as intended? | Eight SQL tests, exceptions, action plans and retests |
| [03 · Loss modelling](labs/03-quantification/) | How should a $350,000 budget be spent? | 100,000 synthetic years, loss curves and 32 investment choices |
| [04 · ISO 27001 readiness](labs/04-isms/) | What evidence supports management claims? | 93 Annex A references, 7 local requirements, policies and scope decisions |
| [05 · Supplier risk](labs/05-vendors/) | Can the processor go live? | 30 vendors, evidence challenges and reassessment dates |
| [06 · Continuous compliance](labs/06-compliance/) | What changed between snapshots? | Terraform, Rego, OSCAL and a deliberately blocked release |
| [07 · Continuity](labs/07-continuity/) | Can operations recover on time? | A dependency model and a real local SQLite restore test |

## Run locally

Use Python 3.12, Node 24 and pnpm 11. The first installation retrieves dependencies. No cloud credentials are required. From the repository root on Windows PowerShell run the following commands.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
pnpm --dir web install --frozen-lockfile
pnpm --dir web run build
.\.venv\Scripts\python.exe run.py
```

On macOS or Linux create the environment with `python3.12 -m venv .venv`, use `.venv/bin/python` and run the same two pnpm commands. Alternatively use the [Docker Compose configuration](docs/architecture.md).

Open [the risk office](http://127.0.0.1:8765). Browse as a viewer. For changes, select the account badge and enter the analyst or reviewer code printed in the server terminal. Roles use separate codes. Use a single server process. Stop with Ctrl+C. Local changes remain in `state/cases.db`. For a fresh exercise use a new database path through `DATABASE_URL`.

## Reproduce the analysis

Run inside the Python environment. Each command works without the web client.

```sh
python -m unittest discover -v
python -m nordaxis audit
python -m nordaxis drill
python -m nordaxis export
```

The export command rebuilds the baseline Excel, bilingual PDF, evidence archive and OSCAL files in `out/`. The application's Export menu includes saved register changes. Model and tabletop experiments are exploratory and leave the baseline intact. The optional native policy comparison uses `python -m nordaxis.cloud`. Run `python -m nordaxis gate` to see the expected nonzero status for the remaining archive exception.

## Piste de lecture

Dans le registre, ouvrir le risque R-001 et suivre le lien vers le contrôle A.8.13, puis le test IT-07. Examiner les preuves manquantes avant de proposer une mesure corrective. Utiliser le rôle de révision pour valider le suivi. Le rapport du comité comprend une synthèse en français.

All decisions and monetary assumptions are illustrative. Scope is a local training environment. No production systems are queried.
