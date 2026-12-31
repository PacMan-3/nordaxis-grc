# How the case works

```mermaid
flowchart LR
    S[Seeded HR, access and event records] --> Q[SQLite audit queries]
    Q --> T[Original and follow-up exceptions]
    T --> L[Control catalogue]
    L --> R[Risk register]
    V[Vendor assessments] --> R
    P[Local Terraform inventory] --> O[Rego check and Python parity]
    O --> L
    R --> D[SQLite or PostgreSQL decisions]
    M[Annual loss model] --> A[FastAPI]
    B[Recovery plan and restore drill] --> A
    D --> A
    T --> A
    A --> U[React workbench]
    A --> X[PDF, Excel and evidence ZIP]
```

## Evidence boundary

The case cutoff is 30 September 2026. Transactional history covers October 2025 through September 2026. The personnel and entitlement tables represent a point in time. Application decisions use actual UTC timestamps, so two users can reconstruct a review without modifying the observations. All business entities, costs and incidents are invented.

The audit runs SQLite queries in a private in-memory database even when PostgreSQL stores decisions. The server persists register records and a journal in one transaction. SQLite serializes writes with an immediate transaction. PostgreSQL locks the selected row. Stale versions return HTTP 409. A fresh browser session has read-only access. Process-local role codes expire when the server restarts. Browser sessions expire after four hours. The reviewer and analyst are simulated roles. Anyone with access to the local terminal can use both.

## Reproducing the tests

Run `python -m unittest discover -v`. The suite includes a CSV evidence round trip, risk scoring, origin checks, invalid decisions, restart persistence, model constraints, policy drift and backup integrity. A blocked policy decision is a successful test when a known violation remains.

For the optional browser suite, build the interface and install Playwright for Node at the repository root with `npm install --no-save --no-package-lock playwright`. Install its browser with `npx playwright install chromium` or set `CHROME_PATH` to your Chrome executable. Run `python -m tests.browser`. This starts an isolated database on loopback port 8766. Set `NX_PREVIEW` to a scratch directory to save screenshots.

For PostgreSQL, set `DATABASE_URL` to an empty disposable PostgreSQL database and install `psycopg[binary]`, or use Compose. Use a dedicated database. With Compose set `DB_PASSWORD` to a new random alphanumeric string and run `docker compose up --build`. The database has no host port. Run `docker compose down` to stop the services and retain the data volume.

## Limitations

Single-process, local demonstration with synthetic inputs. The journal captures application changes but a database administrator could alter it. No external identity provider, live cloud resources, customer files or private credentials belong here. The application records evidence references rather than storing uploaded confidential documents. What-if simulations do not alter the baseline committee pack.

The workflow rebuilds the baseline on supported pushes or manually. Automatic recurring runs are off. A reviewer can add a weekly schedule after checking the repository's Actions allowance. The tests expect the supplied exercise findings. Change their expected values only after documenting the difference in the evidence.
