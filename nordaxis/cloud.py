"""Compare inventories, retain drift and write an OSCAL assessment-results document."""

import json
import os
import shutil
import subprocess
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / "labs" / "06-compliance"
RULES = {
    "encrypted": ("Encryption at rest", "A.8.24", "SC-28", 3),
    "audit_logging": ("Audit event collection", "A.8.15", "AU-2", 8),
    "private": ("Private network scope", "A.8.20", "SC-7", 12),
    "replicated": ("Recovery replica", "A.8.13", "CP-9", 11),
    "owner": ("Assigned asset owner", "A.5.9", "CM-8", 1),
}


def scan(items):
    if (
        not isinstance(items, list)
        or not items
        or any(not isinstance(a, dict) or not a.get("id") for a in items)
        or len({i["id"] for i in items}) != len(items)
    ):
        raise ValueError("Inventory needs distinct resource identifiers")
    return {
        a["id"] + "/" + name for a in items for name in RULES if a.get(name) is not True
    }


def snapshots():
    inventory = json.loads((ROOT / "inventory.json").read_text())
    start, current, end = (
        scan(inventory[k]) for k in ("baseline", "observed", "remediated")
    )
    rows = []
    for asset in inventory["observed"]:
        for field, (title, iso, nist, cis) in RULES.items():
            key = asset["id"] + "/" + field
            rows.append(
                {
                    "id": key,
                    "asset": asset["id"],
                    "check": title,
                    "control": iso,
                    "nist": nist,
                    "cis": cis,
                    "before": key not in start,
                    "status": "Drift"
                    if key in current - start
                    else "Fail"
                    if key in current
                    else "Pass",
                    "retest": "Fail" if key in end else "Pass",
                }
            )
    return rows


def verify_iac():
    tf, opa = shutil.which("terraform"), shutil.which("opa")
    if not (tf and opa):
        raise RuntimeError("Place terraform and opa on PATH to run the native check.")
    env = {**os.environ, "CHECKPOINT_DISABLE": "1"}

    def run(*args, stdin=None):
        return subprocess.run(
            args,
            cwd=ROOT,
            check=True,
            capture_output=True,
            input=stdin,
            text=True,
            env=env,
        ).stdout

    run(tf, "init", "-backend=false", "-input=false")
    for phase in ("baseline", "observed", "remediated"):
        run(
            tf,
            "plan",
            "-refresh=false",
            "-lock=false",
            "-input=false",
            "-var=snapshot=" + phase,
            "-out=controls.tfplan",
        )
        plan = json.loads(run(tf, "show", "-json", "controls.tfplan"))
        items = plan["planned_values"]["outputs"]["controls"]["value"]
        native = json.loads(
            run(
                opa,
                "eval",
                "-I",
                "-d",
                "rules.rego",
                "--format=raw",
                "data.nordaxis.violations",
                stdin=json.dumps(items),
            )
        )
        if set(native) != scan(items):
            raise RuntimeError("Policy implementations disagree")
        print(phase, len(native), "violations. OPA and Python agree.")


def uid(text):
    return str(
        uuid.uuid5(uuid.NAMESPACE_URL, "https://example.invalid/nordaxis/" + text)
    )


def oscal():
    when = "2026-09-30T17:00:00Z"
    observations = []
    for row in snapshots():
        observations.append(
            {
                "uuid": uid(row["id"]),
                "title": row["check"],
                "description": f"{row['id']} returned {row['status']} at baseline review. Follow-up result was {row['retest']}.",
                "methods": ["TEST"],
                "collected": when,
                "relevant-evidence": [
                    {
                        "href": "inventory.json",
                        "description": "Local inventory, observed snapshot",
                    }
                ],
            }
        )
    return {
        "assessment-results": {
            "uuid": uid("assessment"),
            "metadata": {
                "title": "NordAxis offline configuration test",
                "last-modified": when,
                "version": "1.0",
                "oscal-version": "1.1.2",
            },
            "import-ap": {"href": "assessment-plan.json"},
            "results": [
                {
                    "uuid": uid("result"),
                    "title": "Configuration exceptions",
                    "description": "One observation per rule and service.",
                    "start": "2026-09-30T16:55:00Z",
                    "end": when,
                    "reviewed-controls": {
                        "control-selections": [
                            {
                                "include-controls": [
                                    {"control-id": r[2].lower()} for r in RULES.values()
                                ]
                            }
                        ]
                    },
                    "observations": observations,
                }
            ],
        }
    }


if __name__ == "__main__":
    verify_iac()
