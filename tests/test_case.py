import io
import json
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from fastapi.testclient import TestClient
from openpyxl import load_workbook

from nordaxis.__main__ import read_evidence
from nordaxis.api import create_app
from nordaxis.cloud import oscal, scan, snapshots
from nordaxis.governance import band
from nordaxis.itgc import evaluate
from nordaxis.quant import simulate
from nordaxis.recovery import drill, tabletop
from nordaxis.scenario import archive, baseline, csv_bytes, fixed
from nordaxis.vendors import assess


class Evidence(TestCase):
    def test_population(self):
        data, tests, _, groups = baseline()
        self.assertEqual(
            [len(data[k]) for k in ["employees", "assets", "access", "changes"]],
            [1000, 2500, 10000, 5000],
        )
        self.assertEqual(
            [len(groups[k]) for k in ["risks", "vendors", "controls"]], [150, 30, 100]
        )
        self.assertEqual(len(fixed()["trend"]), 12)
        cid = {c["id"] for c in groups["controls"]}
        self.assertEqual(len(cid), 100)
        self.assertTrue(
            all(
                r["control"] in cid and r["residual"] <= r["inherent"]
                for r in groups["risks"]
            )
        )
        self.assertTrue(all(x["control"] in cid for x in tests + snapshots()))
        self.assertEqual(
            [band(v) for v in (5, 6, 12, 20)], ["Low", "Moderate", "High", "Critical"]
        )

    def test_sql_reconciliation(self):
        data, tests, follow, _ = baseline()
        self.assertEqual(
            [r["failed"] for r in tests], [24, 47, 16, 258, 174, 38, 9, 115]
        )
        self.assertEqual([r["remaining"] for r in tests], [0, 0, 0, 0, 174, 38, 9, 26])
        self.assertNotEqual(data["access"], follow)
        self.assertEqual(
            sum(r["unapproved"] for r in fixed()["trend"]), tests[4]["failed"]
        )
        with self.assertRaises(ValueError):
            evaluate({**data, "access": []})
        with self.assertRaises(ValueError):
            evaluate({**data, "employees": data["employees"][1:]})

    def test_round_trip(self):
        with TemporaryDirectory() as temp:
            with zipfile.ZipFile(
                io.BytesIO(archive({**fixed(), **baseline()[3]}))
            ) as z:
                for n in baseline()[0]:
                    (Path(temp) / (n + ".csv")).write_bytes(
                        z.read("evidence/" + n + ".csv")
                    )
            data = read_evidence(Path(temp))
            self.assertEqual(evaluate(data)[0]["failed"], 24)
            data["access"][0]["mfa"] = 0
            self.assertEqual(evaluate(data)[7]["failed"], 116)
        self.assertIn(b"'=1+1", csv_bytes([{"example": "=1+1"}]))

    def test_model(self):
        q = simulate(4000)
        self.assertEqual(q, simulate(4000))
        self.assertLessEqual(q["spend"], q["budget"])
        self.assertGreater(q["current"]["mean"], q["proposed"]["mean"])
        self.assertTrue(
            all(
                a["current"] >= b["current"] for a, b in zip(q["curve"], q["curve"][1:])
            )
        )
        self.assertEqual(simulate(2000, budget=0)["funded"], [])
        self.assertEqual(simulate(2000, effect=0)["net"], 0)
        with self.assertRaises(ValueError):
            simulate(1)

    def test_suppliers(self):
        good = ["Verified"] * 6
        vendor = lambda a: assess("Sample", "Service", 5, 5, a, "V-demo")
        self.assertEqual(vendor(good)["decision"], "Approve")
        for result in ("Expired", "Out of scope", "Missing", "Contradicted"):
            self.assertEqual(vendor([result] + good[1:])["decision"], "Hold")
        with self.assertRaises(ValueError):
            vendor([])

    def test_cloud(self):
        self.assertEqual(len(scan([{"id": "x"}])), 5)
        with self.assertRaises(ValueError):
            scan([])
        with self.assertRaises(ValueError):
            scan([{"id": "x"}, {"id": "x"}])
        self.assertEqual(
            [r["id"] for r in snapshots() if r["retest"] == "Fail"],
            ["archive/replicated"],
        )
        observations = oscal()["assessment-results"]["results"][0]["observations"]
        self.assertEqual(len({x["uuid"] for x in observations}), 30)

    def test_restore(self):
        d = drill()
        self.assertTrue(d["verified"])
        self.assertEqual((d["rows"], d["replay_required"]), (10000, 1))
        self.assertEqual(
            [s["id"] for s in tabletop() if s["status"] == "Miss"],
            ["DB", "PAY", "LOAN"],
        )
        self.assertEqual(
            [s["id"] for s in tabletop(accelerated=True) if s["status"] == "Miss"],
            ["LOAN"],
        )


class Workflow(TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "test.db"
        self.codes = {"analyst": "fixture-a", "reviewer": "fixture-b"}
        self.start()

    def start(self):
        self.client = TestClient(
            create_app(self.path, self.codes), headers={"X-NordAxis": "case"}
        )

    def sign(self, role):
        self.assertEqual(
            self.client.post(
                "/api/login", json={"role": role, "code": self.codes[role]}
            ).status_code,
            200,
        )

    def post(self, key, op, version=0, **kw):
        return self.client.post(
            "/api/record/" + key,
            json=dict(operation=op, note="Evidence reviewed", version=version, **kw),
        )

    def test_separation_and_persistence(self):
        key = "risks/R-001"
        self.assertEqual(self.post(key, "Submit").status_code, 403)
        self.sign("analyst")
        self.assertEqual(self.post(key, "Submit", due="2026-01-05").status_code, 422)
        self.assertEqual(self.post(key, "Submit", due="2026-11-05").status_code, 200)
        self.assertEqual(self.post(key, "Submit", due="2026-12-01").status_code, 409)
        self.assertEqual(self.post(key, "Accept", 1).status_code, 403)
        self.sign("reviewer")
        self.assertEqual(self.post(key, "Accept", 1).json()["status"], "Accepted")
        self.start()
        data = self.client.get("/api/case").json()
        self.assertEqual(data["role"], "viewer")
        self.assertEqual(data["risks"][0]["status"], "Accepted")
        self.assertEqual(len(data["history"]), 2)
        self.assertEqual(json.loads(data["history"][0]["before"])["status"], "Pending")

    def test_treatment(self):
        self.sign("analyst")
        self.assertEqual(
            self.post("risks/R-002", "Treat", due="2026-12-01").status_code, 200
        )
        self.sign("reviewer")
        self.assertEqual(
            self.post("risks/R-002", "Verify", 1, revised=4).json()["status"],
            "Returned",
        )
        self.assertEqual(self.post("tests/IT-01", "Validate").status_code, 409)

    def test_integrations(self):
        self.sign("analyst")
        self.assertEqual(self.post("tests/IT-01", "Assign").status_code, 200)
        self.assertEqual(
            self.post("controls/A.8.13", "Record evidence").status_code, 200
        )
        self.assertEqual(
            self.post(
                "vendors/new",
                "Onboard",
                name="Case Co",
                service="Mail",
                answers=["Verified"] * 6,
            ).json()["decision"],
            "Approve",
        )
        self.assertEqual(
            self.post("vendors/V-001", "Reassess", answers=["Expired"] * 6).status_code,
            200,
        )
        self.assertTrue(self.post("drills/new", "Restore").json()["verified"])
        self.sign("reviewer")
        self.assertEqual(
            self.post("tests/IT-01", "Validate", 1).json()["stage"], "Validated"
        )

    def test_export(self):
        r = self.client.get("/api/export/xlsx")
        wb = load_workbook(io.BytesIO(r.content), read_only=True)
        self.assertEqual(wb["Control library"].max_row, 103)
        self.assertEqual(wb["Risk register"].max_row, 153)
        self.assertTrue(self.client.get("/api/export/pdf").content.startswith(b"%PDF"))
        self.assertEqual(len(self.client.get("/api/exceptions/IT-01").json()), 24)
        self.assertEqual(self.client.get("/api/quant?frequency=3").status_code, 422)
        self.assertEqual(self.client.get("/api/continuity?delay=500").status_code, 422)

    def test_origin(self):
        self.assertEqual(
            self.client.post(
                "/api/logout", headers={"Sec-Fetch-Site": "cross-site"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/case", headers={"host": "lab.example.invalid"}
            ).status_code,
            400,
        )
        self.assertEqual(
            self.client.post(
                "/api/login", json={"role": "reviewer", "code": "wrong"}
            ).status_code,
            401,
        )
