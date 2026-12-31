"""Versioned case records and append-only decision history. One transaction per action."""

import json
import sqlite3
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from . import AS_OF
from .governance import band
from .vendors import assess


class Conflict(Exception):
    pass


class Denied(Exception):
    pass


class Store:
    def __init__(self, path):
        self.path = str(path)
        self.pg = self.path.startswith(("postgresql://", "postgres://"))
        if not self.pg:
            Path(path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def transaction(self, write=False):
        if self.pg:
            import psycopg

            db = psycopg.connect(self.path)
        else:
            db = sqlite3.connect(self.path, timeout=10)
        try:
            if write and not self.pg:
                db.execute("BEGIN IMMEDIATE")
            if not write and self.pg:
                db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")

            def run(q, args=()):
                return db.execute(q.replace("?", "%s") if self.pg else q, args)

            yield run
            db.commit()
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()

    def seed(self, groups):
        with self.transaction(True) as run:
            run(
                "CREATE TABLE IF NOT EXISTS records (kind TEXT, id TEXT, version INTEGER NOT NULL, data TEXT NOT NULL, PRIMARY KEY(kind,id))"
            )
            run(
                "CREATE TABLE IF NOT EXISTS events (stamp TEXT, id TEXT, item TEXT, actor TEXT, operation TEXT, note TEXT, previous TEXT, updated TEXT, PRIMARY KEY(id))"
            )
            if run("SELECT COUNT(*) FROM records").fetchone()[0]:
                return
            for kind, items in groups.items():
                for row in items:
                    run(
                        "INSERT INTO records VALUES (?,?,0,?)",
                        (kind, row["id"], json.dumps(dict(row, version=0))),
                    )

    def state(self):
        result = {}
        with self.transaction() as run:
            for kind, data in run("SELECT kind,data FROM records ORDER BY kind,id"):
                result.setdefault(kind, []).append(json.loads(data))
            result["history"] = [
                dict(
                    zip(
                        (
                            "when",
                            "id",
                            "item",
                            "actor",
                            "operation",
                            "note",
                            "before",
                            "after",
                        ),
                        r,
                    )
                )
                for r in run("SELECT * FROM events ORDER BY stamp DESC")
            ]
        return result

    def change(self, actor, kind, key, cmd):
        action = cmd.operation
        allowed = {
            "risks": {"Submit", "Accept", "Return", "Treat", "Verify"},
            "controls": {"Record evidence", "Request evidence"},
            "vendors": {"Reassess", "Onboard"},
            "tests": {"Assign", "Validate"},
            "drills": {"Restore"},
        }
        if action not in allowed.get(kind, set()):
            raise ValueError("Unsupported decision")
        needed = (
            "reviewer"
            if action in ("Accept", "Return", "Verify", "Validate")
            else "analyst"
        )
        if actor != needed:
            raise Denied(f"Sign in as {needed} for this action.")
        note = cmd.note.strip()
        if len(note) < 5:
            raise ValueError("Explain this decision in at least five characters.")
        with self.transaction(True) as run:
            adding = action in ("Onboard", "Restore")
            if adding:
                key = ("V-" if action == "Onboard" else "DR-") + uuid4().hex[:8]
                old = "{}"
                version = 0
                row = {"id": key}
            else:
                found = run(
                    "SELECT version,data FROM records WHERE kind=? AND id=?"
                    + (" FOR UPDATE" if self.pg else ""),
                    (kind, key),
                ).fetchone()
                if not found:
                    raise ValueError("Unknown case")
                version, old = found
                if cmd.version != version:
                    raise Conflict("Case changed. Refresh and retry.")
                row = json.loads(old)
            if action in ("Submit", "Treat"):
                if row["status"] not in ("Open", "Returned", "Treating"):
                    raise Conflict("Case not open")
                if not cmd.due or cmd.due.isoformat() <= AS_OF:
                    raise ValueError("Pick a date after the exercise cutoff.")
                row.update(
                    status="Pending" if action == "Submit" else "Treating",
                    due=cmd.due.isoformat(),
                    action=note,
                )
            elif action in ("Accept", "Return"):
                if row["status"] != "Pending":
                    raise Conflict("No proposal awaiting review")
                row.update(
                    status="Accepted" if action == "Accept" else "Returned",
                    decision=note,
                )
            elif action == "Verify":
                if row["status"] != "Treating" or cmd.revised is None:
                    raise ValueError("Treatment and reassessed likelihood required.")
                score = cmd.revised * row["impact"]
                row.update(
                    residual=score,
                    residual_likelihood=cmd.revised,
                    rating=band(score),
                    status="Verified" if score < 12 else "Returned",
                    decision=note,
                )
            elif kind == "controls":
                if not row["applicable"]:
                    raise ValueError("Outside scope")
                row.update(
                    evidence="Recorded" if action == "Record evidence" else "Requested",
                    reference=note,
                )
            elif kind == "tests":
                if action == "Validate" and row.get("stage") != "Assigned":
                    raise Conflict("Assign the action first.")
                row.update(
                    stage="Assigned"
                    if action == "Assign"
                    else ("Open exceptions" if row["remaining"] else "Validated"),
                    comment=note,
                )
            elif kind == "vendors":
                name = cmd.name.strip() if adding else row["name"]
                service = cmd.service.strip() if adding else row["service"]
                if not name or not service:
                    raise ValueError("Name and service are required.")
                row = assess(
                    name, service, cmd.criticality, cmd.sensitivity, cmd.answers, key
                )
                row["memo"] = note
            elif kind == "drills":
                from .recovery import drill

                row.update(drill())
            row["version"] = version + 1
            new = json.dumps(row)
            if adding:
                run("INSERT INTO records VALUES (?,?,?,?)", (kind, key, 1, new))
            else:
                run(
                    "UPDATE records SET version=?,data=? WHERE kind=? AND id=?",
                    (version + 1, new, kind, key),
                )
            run(
                "INSERT INTO events VALUES (?,?,?,?,?,?,?,?)",
                (
                    datetime.now(UTC).isoformat(),
                    str(uuid4()),
                    key,
                    actor,
                    action,
                    note,
                    old,
                    new,
                ),
            )
            return row
