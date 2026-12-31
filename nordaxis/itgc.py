"""Seed complete populations, run SQL working papers and preserve the original evidence."""

import random
import sqlite3
from contextlib import closing
from datetime import date, timedelta
from pathlib import Path

from . import AS_OF

TEAMS = [
    "Payments",
    "Treasury",
    "Digital banking",
    "Lending",
    "Operations",
    "Customer care",
    "Finance",
    "People",
    "Legal",
    "Security",
    "IT",
    "Risk",
]
SYSTEMS = [
    "Payments",
    "Ledger",
    "Portal",
    "Identity",
    "Credit",
    "Treasury",
    "Analytics",
    "Support",
    "Payroll",
    "Vault",
]
MONTHS = [
    f"{y}-{m:02}"
    for y in (2025, 2026)
    for m in range(1, 13)
    if "2025-10" <= f"{y}-{m:02}" <= "2026-09"
]
REMEDY = [
    "Connect exit events to the identity queue. Reconcile disabled accounts every day.",
    "Require independent authorization and a ticket before elevation.",
    "Separate payment creation from release. Revoke conflicting entitlements.",
    "Assign quarterly owner attestations and escalate on day 85.",
    "Require a distinct reviewer and record approval before deployment.",
    "Page the secondary on-call analyst before the response deadline.",
    "Repeat failed jobs and retain signed restore logs for each service.",
    "Require a second factor before granting interactive access.",
]
TEST_MAP = ["5.18", "8.2", "5.3", "5.18", "8.32", "5.26", "8.13", "8.5"]


def person(n):
    return f"E{n:04}"


def populations():
    rng = random.Random(27001)
    pick = rng.choice
    cutoff = date.fromisoformat(AS_OF)
    employees = [
        {
            "id": person(i),
            "department": TEAMS[(i - 1) % 12],
            "departed": (cutoff - timedelta(days=rng.randrange(2, 91))).isoformat()
            if i % 23 == 0
            else None,
        }
        for i in range(1, 1001)
    ]
    assets = [
        {
            "id": f"A{i:04}",
            "system": SYSTEMS[(i - 1) % 10],
            "owner": person(rng.randint(1, 1000)),
            "classification": pick(["Internal", "Restricted", "Confidential"]),
            "kind": pick(["Endpoint", "VM", "Store", "Application"]),
        }
        for i in range(1, 2501)
    ]
    access = []
    for i, e in enumerate(employees):
        create = i % 3 == 0
        for j, system in enumerate(SYSTEMS):
            n = i * 10 + j + 1
            payments = j == 0
            # One secondary entitlement may replace a read-only ledger grant.
            if j == 1 and i % 59 == 0:
                system = "Payments"
                role = "Release" if create else "Create"
            elif payments:
                role = "Create" if create else "Release"
            else:
                role = "Read"
            admin = not payments and n % 11 == 0 and role == "Read"
            access.append(
                {
                    "id": f"G{n:05}",
                    "person": e["id"],
                    "system": system,
                    "role": role,
                    "enabled": int(not e["departed"] or n % 19 == 0),
                    "privileged": int(admin),
                    "approved_by": person(1 + n % 999) if admin else None,
                    "ticket": f"REQ-{n}" if admin and n % 17 else None,
                    "days_since_review": rng.randrange(91)
                    if n % 37
                    else rng.randrange(91, 151),
                    "mfa": int(n % 83 != 0),
                }
            )
    changes = [
        {
            "id": f"CH{i:05}",
            "system": pick(SYSTEMS),
            "month": MONTHS[i % 12],
            "author": person(1 + i % 900),
            "reviewer": None
            if i % 71 == 0
            else person(1 + i % 900)
            if i % 103 == 0
            else person(901 + i % 100),
            "hours_before": -1 if i % 89 == 0 else rng.randint(1, 96),
        }
        for i in range(1, 5001)
    ]
    incidents = []
    for i in range(1, 1201):
        severity = pick([1, 2, 3, 3, 3])
        target = [0, 15, 60, 240][severity]
        incidents.append(
            {
                "id": f"INC{i:04}",
                "month": MONTHS[i % 12],
                "system": pick(SYSTEMS),
                "severity": severity,
                "response_minutes": rng.randint(1, target)
                + (target if i % 31 == 0 else 0),
                "target": target,
            }
        )
    backups = [
        {
            "id": f"BK{i:03}",
            "month": m,
            "service": s,
            "copy_ok": int(i % 43 != 0),
            "restore_log": f"DR-{i}" if i % 17 else None,
        }
        for i, (m, s) in enumerate(((m, s) for m in MONTHS for s in SYSTEMS), 1)
    ]
    return {
        "employees": employees,
        "assets": assets,
        "access": access,
        "changes": changes,
        "incidents": incidents,
        "backups": backups,
    }


def test_sql():
    return [
        part.strip().split("\n", 1)
        for part in Path(__file__)
        .with_name("audit.sql")
        .read_text()
        .split("-- name: ")[1:]
    ]


def evaluate(data):
    with closing(sqlite3.connect(":memory:")) as db:
        db.row_factory = sqlite3.Row
        for name, rows in data.items():
            if name not in {"employees", "access", "changes", "incidents", "backups"}:
                continue
            if not rows:
                raise ValueError(f"Empty evidence set: {name}")
            # Fixture schemas are internal. Values are always bound parameters.
            cols = list(rows[0])
            if not all(k.isidentifier() and k.isascii() for k in cols):
                raise ValueError("Invalid column")
            db.execute(f"CREATE TABLE {name} ({','.join(cols)}, PRIMARY KEY(id))")
            db.executemany(
                f"INSERT INTO {name} VALUES ({','.join('?' for _ in cols)})",
                ([r[k] for k in cols] for r in rows),
            )
        if db.execute(
            "select count(*) from access a left join employees e on e.id=a.person where e.id is null"
        ).fetchone()[0]:
            raise ValueError("Unmatched employee")
        results = []
        for i, (title, sql) in enumerate(test_sql()):
            rows = [dict(r) for r in db.execute(sql)]
            exceptions = [r for r in rows if r["reason"]]
            results.append(
                {
                    "id": f"IT-{i + 1:02}",
                    "title": title,
                    "control": "A." + TEST_MAP[i],
                    "tested": len(rows),
                    "failed": len(exceptions),
                    "exceptions": exceptions,
                    "action": REMEDY[i],
                    "owner": [
                        "People",
                        "Security",
                        "Payments",
                        "IT",
                        "IT",
                        "Security",
                        "IT",
                        "Security",
                    ][i],
                }
            )
        return results


def audit(data):
    tests = evaluate(data)
    # Separate follow-up snapshot. Never backdate a missed deadline or invent missing historical evidence.
    follow = data.copy()
    follow["access"] = [r.copy() for r in data["access"]]
    exited = {r["id"] for r in data["employees"] if r["departed"]}
    clashes = {r["item"] for r in tests[2]["exceptions"]}
    for r in follow["access"]:
        if r["person"] in exited or (r["person"] in clashes and r["role"] == "Release"):
            r["enabled"] = 0
        if (
            r["enabled"]
            and r["privileged"]
            and (not r["ticket"] or r["approved_by"] == r["person"])
        ):
            r["enabled"] = 0
        if r["enabled"] and r["days_since_review"] > 90:
            r["days_since_review"] = 0
        if r["enabled"] and not r["mfa"] and int(r["id"][1:]) % 4:
            r["mfa"] = 1
    for t, retest in zip(tests, evaluate(follow)):
        t.update(
            retested=retest["tested"],
            remaining=retest["failed"],
            retest_exceptions=retest["exceptions"],
        )
    return tests, follow["access"]


def trends(data):
    out = []
    for m in MONTHS:
        ch = [r for r in data["changes"] if r["month"] == m]
        inc = [r for r in data["incidents"] if r["month"] == m]
        bk = [r for r in data["backups"] if r["month"] == m]
        failed = sum(
            not r["reviewer"] or r["reviewer"] == r["author"] or r["hours_before"] <= 0
            for r in ch
        )
        late = sum(r["response_minutes"] > r["target"] for r in inc)
        lost = sum(not r["copy_ok"] or not r["restore_log"] for r in bk)
        total = len(ch) + len(inc) + len(bk)
        out.append(
            {
                "month": m,
                "changes": len(ch),
                "unapproved": failed,
                "late": late,
                "backup_gaps": lost,
                "tested": total,
                "pass_rate": round(100 * (1 - (failed + late + lost) / total), 2),
            }
        )
    return out
