"""Downloadable decision briefs and filterable Excel workpapers for the active case."""

import io
import json

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen.canvas import Canvas

from . import AS_OF
from .scenario import baseline

NAVY = "112D3A"
TEAL = "086C63"
MUTED = "536878"


def sheets(s):
    tests = baseline()[1]
    return {
        "Risk register": s["risks"],
        "Control library": s["controls"],
        "Audit": s["tests"],
        "Exceptions": [
            dict(test=t["id"], **ex) for t in tests for ex in t["exceptions"]
        ],
        "Follow-up": [
            dict(test=t["id"], **ex) for t in tests for ex in t["retest_exceptions"]
        ],
        "Suppliers": [
            {k: v for k, v in r.items() if k != "answers"} for r in s["vendors"]
        ],
        "Due diligence": [
            dict(vendor=v["id"], **a) for v in s["vendors"] for a in v["answers"]
        ],
        "Annual losses CAD": [
            {
                "scenario": r["id"],
                "event": r["name"],
                "current": r["baseline"]["mean"],
                "treated": r["residual"]["mean"],
                "cost": r["cost"],
                "net": r["net"],
                "funded": r["id"] in s["quant"]["funded"],
            }
            for r in s["quant"]["scenarios"]
        ],
        "Configuration": s["cloud"],
        "Recovery minutes": s["services"],
        "Trend": s["trend"],
        "Decisions": [
            {k: v for k, v in r.items() if k not in ("before", "after")}
            for r in s["history"]
        ],
    }


def workbook(s):
    wb = Workbook()
    wb.remove(wb.active)
    for title, rows in sheets(s).items():
        if not rows:
            continue
        sh = wb.create_sheet(title)
        sh.sheet_view.showGridLines = False
        sh.freeze_panes = "B4"
        keys = list(dict.fromkeys(key for row in rows for key in row))
        sh.append([title + "   /   NordAxis Financial"])
        sh.append(["Simulated records    |    " + AS_OF + "    |    Values at export"])
        sh.append([k.replace("_", " ").capitalize() for k in keys])
        widths = [
            min(54, max(15, len(k) + 5, max(len(str(r.get(k, ""))) for r in rows) + 3))
            for k in keys
        ]
        for row in rows:
            sh.append(
                [
                    json.dumps(row[k], ensure_ascii=False)
                    if isinstance(row.get(k), list)
                    else row.get(k)
                    for k in keys
                ]
            )
        for j, width in enumerate(widths, 1):
            sh.column_dimensions[get_column_letter(j)].width = width
        for i, record in enumerate(sh.rows, 1):
            height = 1
            for j, c in enumerate(record):
                if c.data_type == "f":
                    c.data_type = "s"
                header = i <= 3
                alert = not header and str(c.value) in (
                    "Hold",
                    "Gap",
                    "Fail",
                    "Drift",
                    "Critical",
                    "Miss",
                    "Contradicted",
                )
                if i >= 4:
                    height = max(height, 1 + int(len(str(c.value)) * 1.22 / widths[j]))
                color = (
                    NAVY
                    if i == 1
                    else TEAL
                    if i == 3
                    else "E6F2F1"
                    if i == 2
                    else "FCE6DF"
                    if alert
                    else "F1F5F8"
                    if i % 2 == 0
                    else "FFFFFF"
                )
                c.fill = PatternFill("solid", fgColor=color)
                c.font = Font(
                    name="Calibri",
                    bold=header or alert,
                    size=15 if i == 1 else 10,
                    color="FFFFFF" if i in (1, 3) else "922F16" if alert else NAVY,
                )
                c.alignment = Alignment(
                    vertical="center",
                    horizontal="right"
                    if c.data_type == "n" and c.value is not None
                    else "left",
                    wrap_text=True,
                )
                if not header and title == "Annual losses CAD" and j in (2, 3, 4, 5):
                    c.number_format = "#,##0;[Red](#,##0);0"
            sh.row_dimensions[i].height = (
                32 if i == 1 else 26 if header else min(400, 18 * height + 5)
            )
        for i in (1, 2):
            sh.merge_cells(start_row=i, end_row=i, start_column=1, end_column=len(keys))
        sh.auto_filter.ref = f"A3:{get_column_letter(len(keys))}{len(rows) + 3}"
        sh.print_title_rows = "1:3"
        sh.sheet_properties.pageSetUpPr.fitToPage = True
        sh.page_setup.orientation = "landscape"
        sh.page_setup.fitToWidth = 1
        sh.page_setup.fitToHeight = 0
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()


def brief(s):
    buf = io.BytesIO()
    pdf = Canvas(buf, pagesize=(612, 792), invariant=1)
    pdf.setTitle("NordAxis | Risk committee / Comité des risques")
    pdf.setAuthor("NordAxis Financial | Fictional case")
    q = s["quant"]
    tests = s["tests"]
    high = sum(r["residual"] >= 12 for r in s["risks"])
    hold = sum(v["decision"] == "Hold" for v in s["vendors"])
    missed = sum(a["status"] == "Miss" for a in s["services"])

    def text(x, y, t, size=11, color=NAVY, bold=False):
        pdf.setFillColor(HexColor("#" + color))
        pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
        pdf.drawString(x, y, str(t))

    def block(x, y, t):
        for line in simpleSplit(t, "Helvetica", 11, 506):
            text(x, y, line, 11, MUTED)
            y -= 15
        return y

    def rect(x, y, w, h, color):
        pdf.setFillColor(HexColor("#" + color))
        pdf.rect(x, y, w, h, fill=1, stroke=0)

    for fr in (False, True):

        def tr(a, b, fr=fr):
            return b if fr else a

        rect(0, 665, 612, 127, NAVY)
        text(44, 752, "NORDAXIS    /    FINANCIAL", 11, "A7EAD8", True)
        text(455, 752, "30 SEP 2026      " + tr("EN", "FR"), 10, "A7EAD8")
        text(
            44,
            695,
            tr("Risk committee brief", "Comité des risques"),
            29,
            "FFFFFF",
            True,
        )
        metrics = [
            (high, tr("High or critical risks", "Risques élevés ou critiques")),
            (hold, tr("Suppliers on hold", "Fournisseurs en attente")),
            (missed, tr("Recovery gaps", "Services hors cible")),
        ]
        for i, (n, t) in enumerate(metrics):
            x = 44 + 177 * i
            text(x, 609, n, 26, TEAL, True)
            text(x, 588, t, 10, MUTED)
        rect(44, 567, 524, 1, "C6D9DC")
        content = [
            (
                tr("Access and change approvals", "Accès et autorisations"),
                tr(
                    f"Follow-up cleared the {tests[0]['failed']} leaver grants. {tests[7]['remaining']} MFA gaps remain. Retain all {tests[4]['failed']} historical change exceptions and test a new period before closing the finding.",
                    f"Le suivi a réglé les {tests[0]['failed']} accès après départ. Il reste {tests[7]['remaining']} écarts liés au deuxième facteur. Conserver les {tests[4]['failed']} anomalies de changement et vérifier une nouvelle période avant la clôture.",
                ),
            ),
            (
                tr("Investment decision", "Décision budgétaire"),
                tr(
                    f"The base model selects recovery copies and data minimization for CAD {q['spend']:,}. Across 100,000 simulated years, annual loss averages CAD {q['current']['mean']:,} before treatment and CAD {q['proposed']['mean']:,} after. Challenge the severity assumptions before approving funding.",
                    f"Le modèle retient les copies de reprise et la minimisation des données pour {q['spend']:,} $ CA. Sur 100 000 années simulées, la perte moyenne passe de {q['current']['mean']:,} à {q['proposed']['mean']:,} $ CA. Valider les hypothèses de gravité avant de décider.",
                ),
            ),
            (
                tr("Supplier and service dependencies", "Fournisseurs et continuité"),
                tr(
                    "At intake, Maplewire supplied assurance outside the processing scope. Require coverage of the contracted service. Ledger recovery takes 102 minutes against a 90-minute objective. Rehearse the accelerated option and verify the age of the restored data.",
                    "Au départ, le rapport de Maplewire excluait le service de traitement. Exiger une preuve couvrant ce service. La reprise du grand livre prend 102 minutes pour une cible de 90 minutes. Tester la procédure accélérée et vérifier la fraîcheur des données.",
                ),
            ),
            (
                tr("Next review", "Prochaine revue"),
                tr(
                    "Security owns the remaining MFA exceptions. IT must demonstrate a successful archive replica test. Risk will sample fresh approvals and review evidence before closing any action.",
                    "La sécurité suit les écarts liés au deuxième facteur. Les TI doivent démontrer la réplication des archives. Les risques examineront de nouvelles approbations et les preuves de correction.",
                ),
            ),
        ]
        y = 535
        for i, (head, body) in enumerate(content):
            text(44, y, f"0{i + 1}   /   " + head, 14, NAVY, True)
            y = block(44, y - 21, body) - 26
        rect(44, 58, 524, 1, "C6D9DC")
        text(
            44,
            38,
            tr(
                "Fictional exercise   /   Baseline model and current case register",
                "Exercice fictif   /   Modèle de référence et registre actuel",
            ),
            9,
            MUTED,
        )
        text(530, 38, "02 / 02" if fr else "01 / 02", 9, TEAL, True)
        pdf.showPage()
    pdf.save()
    return buf.getvalue()
