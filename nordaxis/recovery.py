"""Dependency-aware tabletop and a separate, non-destructive SQLite restore drill."""

import hashlib
import json
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from time import perf_counter

# id, process, dependencies, RTO, RPO, restore work in minutes, copy age in minutes, impact per hour, interim procedure
PLAN = [
    (
        "ID",
        "Identity",
        [],
        45,
        10,
        33,
        8,
        9000,
        "Use pre-assigned continuity roles and record all approvals.",
    ),
    (
        "DB",
        "Ledger",
        ["ID"],
        90,
        5,
        69,
        12,
        55000,
        "Queue signed batches and suspend automated posting.",
    ),
    (
        "PAY",
        "Payments",
        ["DB"],
        120,
        15,
        34,
        6,
        81000,
        "Hold outbound batches until dual reconciliation.",
    ),
    (
        "WEB",
        "Customer portal",
        ["ID", "DB"],
        150,
        30,
        28,
        17,
        16000,
        "Publish a service notice and route requests to support.",
    ),
    (
        "OPS",
        "Customer care",
        ["ID"],
        90,
        60,
        45,
        45,
        3200,
        "Use the offline call log and reconcile callbacks.",
    ),
    (
        "LOAN",
        "Credit decisions",
        ["DB", "OPS"],
        240,
        60,
        84,
        70,
        11500,
        "Collect requests and pause decisions.",
    ),
    (
        "BI",
        "Risk reporting",
        ["DB", "PAY"],
        360,
        240,
        112,
        90,
        2500,
        "Issue the prior report with a stale-data warning.",
    ),
]


def tabletop(delay=0, accelerated=False):
    rows = []
    finish = {}
    for key, name, deps, rto, rpo, work, age, hour, manual in PLAN:
        start = max((finish[d] for d in deps), default=delay)
        if accelerated and key == "DB":
            work, age = 32, 3
        end = start + work
        finish[key] = end
        rows.append(
            {
                "id": key,
                "name": name,
                "depends": ", ".join(deps) or "Incident declared",
                "rto": rto,
                "rpo": rpo,
                "start": start,
                "recovered": end,
                "copy_age": age,
                "time_gap": max(0, end - rto),
                "data_gap": max(0, age - rpo),
                "exposure": round(end * hour / 60),
                "workaround": manual,
                "status": "Miss" if end > rto or age > rpo else "Met",
            }
        )
    return rows


def drill():
    """Create an isolated ledger, back it up, restore to a fresh path and compare all rows."""

    def digest(db):
        rows = db.execute("SELECT * FROM ledger ORDER BY id").fetchall()
        return (
            hashlib.sha256(json.dumps(rows).encode()).hexdigest(),
            len(rows),
            sum(r[1] for r in rows),
        )

    with tempfile.TemporaryDirectory() as path:
        root = Path(path)
        with (
            closing(sqlite3.connect(root / "ledger.db")) as live,
            closing(sqlite3.connect(root / "backup.db")) as backup,
        ):
            live.execute("CREATE TABLE ledger(id INTEGER PRIMARY KEY, cents INTEGER)")
            live.executemany(
                "INSERT INTO ledger VALUES(?,?)",
                ((i, (i * 891) % 50003) for i in range(1, 10001)),
            )
            live.commit()
            expected = digest(live)
            live.backup(backup)
            live.execute("INSERT INTO ledger VALUES(10001,811)")
            live.commit()
            start = perf_counter()
            with closing(sqlite3.connect(root / "restored.db")) as restored:
                backup.backup(restored)
                actual = digest(restored)
                ok = (
                    restored.execute("pragma integrity_check").fetchone()[0] == "ok"
                    and actual == expected
                )
                elapsed = round((perf_counter() - start) * 1000, 2)
            return {
                "verified": ok,
                "rows": actual[1],
                "sha256": actual[0],
                "amount_cents": actual[2],
                "replay_required": digest(live)[1] - actual[1],
                "restore_ms": elapsed,
            }
