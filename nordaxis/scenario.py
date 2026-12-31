"""The seven labs share a single dated case and stable identifiers."""

import csv
import io
import json
import zipfile
from functools import lru_cache

from . import AS_OF
from .cloud import ROOT, oscal, snapshots
from .governance import catalogue, risks
from .itgc import audit, populations, trends
from .quant import simulate
from .recovery import tabletop
from .vendors import roster


@lru_cache(maxsize=1)
def baseline():
    data = populations()
    tests, follow = audit(data)
    controls = catalogue(tests)
    groups = {
        "controls": controls,
        "risks": risks(controls),
        "vendors": roster(),
        "tests": [
            {**{k: v for k, v in t.items() if "exceptions" not in k}, "stage": "New"}
            for t in tests
        ],
    }
    return data, tests, follow, groups


@lru_cache(maxsize=1)
def fixed():
    data, _, _, _ = baseline()
    return {
        "cutoff": AS_OF,
        "history": [],
        "drills": [],
        "populations": {k: len(v) for k, v in data.items()},
        "trend": trends(data),
        "cloud": snapshots(),
        "quant": simulate(),
        "services": tabletop(),
    }


def state(db):
    return {**fixed(), **db.state()}


def csv_bytes(rows):
    text = io.StringIO(newline="")
    rows = list(rows)
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(text, fieldnames=fields)
    if fields:
        w.writeheader()
    for r in rows:

        def cell(v):
            if isinstance(v, (dict, list)):
                return json.dumps(v, ensure_ascii=False)
            if isinstance(v, str) and (
                v.lstrip().startswith(("=", "+", "-", "@"))
                or v.startswith(("\r", "\n", "\t"))
            ):
                return "'" + v
            return v

        w.writerow({k: cell(v) for k, v in r.items()})
    return text.getvalue().encode("utf-8-sig")


def archive(state):
    data, tests, follow, _ = baseline()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in {**data, "followup_access": follow}.items():
            z.writestr("evidence/" + k + ".csv", csv_bytes(v))
        for k, v in state.items():
            if isinstance(v, list):
                z.writestr("registers/" + k + ".csv", csv_bytes(v))
        for row in tests:
            for field in ("exceptions", "retest_exceptions"):
                z.writestr(
                    f"itgc/{row['id']}-{field}.csv",
                    csv_bytes(row[field]) if row[field] else b"item,reason\n",
                )
        z.writestr("quantification.json", json.dumps(state["quant"], indent=2))
        z.writestr("assessment-results.json", json.dumps(oscal(), indent=2))
        for name in ("inventory.json", "assessment-plan.json"):
            z.write(ROOT / name, name)
    return buf.getvalue()
