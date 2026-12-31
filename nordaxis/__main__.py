"""Rebuild the synthetic fieldwork bundle or reperform tests against lab CSVs."""

import csv
import json
from argparse import ArgumentParser
from pathlib import Path

from .cloud import ROOT, oscal, snapshots
from .itgc import evaluate
from .recovery import drill
from .reports import brief, workbook
from .scenario import archive, baseline, csv_bytes, fixed


def read_evidence(folder):
    original = baseline()[0]
    out = {}
    for name, template in original.items():
        if name == "assets":
            continue
        with (folder / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
            records = csv.DictReader(f)
            if records.fieldnames != list(template[0]):
                raise ValueError("Unexpected columns in " + name)
            numeric = {
                k
                for k in records.fieldnames
                if any(isinstance(row[k], int) for row in template)
            }
            out[name] = [
                {
                    k: None if v == "" else int(v) if k in numeric else v
                    for k, v in r.items()
                }
                for r in records
            ]
    return out


def main():
    parser = ArgumentParser(description="NordAxis synthetic financial services lab")
    parser.add_argument("command", choices=["export", "audit", "drill", "gate"])
    parser.add_argument(
        "--evidence", type=Path, help="Directory with extracted audit CSVs"
    )
    parser.add_argument("--out", type=Path, default=Path("out"))
    args = parser.parse_args()
    if args.command == "gate":
        gaps = [r["id"] for r in snapshots() if r["retest"] == "Fail"]
        print(json.dumps({"follow_up_exceptions": gaps}, indent=2))
        return 1 if gaps else 0
    if args.command == "drill":
        result = drill()
        print(json.dumps(result, indent=2))
        return int(not result["verified"])
    args.out.mkdir(exist_ok=True, parents=True)
    if args.command == "audit":
        data = read_evidence(args.evidence) if args.evidence else baseline()[0]
        tests = evaluate(data)
        for t in tests:
            print(t["id"], t["title"], t["failed"], "/", t["tested"])
            (args.out / (t["id"] + ".csv")).write_bytes(
                csv_bytes(t["exceptions"]) if t["failed"] else b"item,reason\n"
            )
        (args.out / "audit.json").write_text(
            json.dumps(tests, indent=2), encoding="utf-8"
        )
    else:
        s = {**fixed(), **baseline()[3]}
        for ext, render in [("pdf", brief), ("xlsx", workbook), ("zip", archive)]:
            (args.out / f"NordAxis-Q3.{ext}").write_bytes(render(s))
        (args.out / "assessment-results.json").write_text(
            json.dumps(oscal(), indent=2), encoding="utf-8"
        )
        for name in ("assessment-plan.json", "inventory.json"):
            (args.out / name).write_bytes((ROOT / name).read_bytes())
        print("Wrote fictional baseline to", args.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
