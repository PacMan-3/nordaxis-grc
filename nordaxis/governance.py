"""Local control catalogue. References are analyst mappings, not normative standards text."""

from .itgc import SYSTEMS, TEAMS
from .quant import SCENARIOS

# Original local review subjects in annex reference order. Validate mappings against a licensed copy for real assessments.
SUBJECTS = {
    5: "Policy refresh|Accountable owners|Payment separation|Management sign-off|Regulator directory|Industry contacts|Threat briefings|Project gates|Asset reconciliation|Usage rules|Equipment returns|Sensitivity tiers|Record markings|Approved transfers|Access rules|Identity lifecycle|Secret handling|Entitlement reviews|Vendor diligence|Security schedules|Subcontractor oversight|Provider monitoring|Cloud exit plan|Incident playbooks|Event triage|Response deadlines|Post-incident lessons|Evidence custody|Outage safeguards|Continuity targets|Obligation inventory|Software rights|Records retention|Privacy reviews|Independent challenge|Policy exceptions|Operations runbooks",
    6: "Staff screening|Hiring terms|Learning records|Disciplinary route|Exit duties|Confidentiality commitments|Home office rules|Event reporting",
    7: "Site boundaries|Visitor approvals|Restricted rooms|Physical monitoring|Environmental hazards|Secure-zone procedures|Workspace clearance|Hardware location|Offsite custody|Media register|Utility resilience|Cable routes|Service records|Disposal assurance",
    8: "Managed endpoints|Administrator grants|Data entitlements|Source permissions|MFA enrolment|Capacity alerts|Malware protection|Patch deadlines|Configuration baselines|Deletion receipts|Display masking|Export restrictions|Recovery copies|Failover capacity|Event logging|Alert coverage|Time sources|Admin utilities|Production installs|Network ownership|Service boundaries|Segment inventory|Content filters|Encryption policy|Delivery lifecycle|Application requirements|Architecture reviews|Coding standards|Release assurance|Outsourced builds|Environment isolation|Change authorization|Test data|Audit safeguards",
}
# Control family, CSF 2.0 category, CIS v8 control, 800-53 cross-reference, expected artifact
FAMILIES = {
    "govern": ("GV.PO", 17, "PL-2", "Approved policy and annual review record"),
    "people": ("PR.AT", 14, "AT-2", "Training roster and acknowledgement sample"),
    "site": ("PR.IR", None, "PE-2", "Site assurance report and access review"),
    "tech": ("PR.PS", 4, "CM-6", "Configuration export and exception log"),
    "iam": ("PR.AA", 6, "AC-2", "Entitlement export and owner approvals"),
    "vendor": ("GV.SC", 15, "SR-6", "Due diligence file and review date"),
    "data": ("PR.DS", 3, "AC-4", "Data inventory and handling record"),
    "response": ("RS.MA", 17, "IR-4", "Ticket history and escalation log"),
    "recovery": ("RC.RP", 11, "CP-9", "Restore log and reconciliation result"),
    "delivery": ("PR.PS", 16, "CM-3", "Release evidence and review ticket"),
    "monitor": ("DE.CM", 8, "AU-6", "Dated monitoring report and alert trail"),
}
GROUPS = {
    "iam": "5.3 5.15 5.16 5.17 5.18 8.2 8.3 8.4 8.5",
    "vendor": "5.19 5.20 5.21 5.22 5.23 8.30",
    "data": "5.12 5.13 5.14 5.33 5.34 8.10 8.11 8.12 8.24",
    "response": "5.24 5.25 5.26 5.27 5.28 6.8",
    "recovery": "5.29 5.30 8.13 8.14",
    "delivery": "8.25 8.26 8.27 8.28 8.29 8.31 8.32 8.33",
    "monitor": "8.15 8.16 8.17",
}


def catalogue(tests):
    items = []
    for prefix, subjects in SUBJECTS.items():
        for j, title in enumerate(subjects.split("|"), 1):
            ref = f"{prefix}.{j}"
            family = next(
                (k for k, v in GROUPS.items() if ref in v.split()),
                {5: "govern", 6: "people", 7: "site", 8: "tech"}[prefix],
            )
            csf, cis, nist, artifact = FAMILIES[family]
            if family == "govern":
                cis = None
            linked = [t for t in tests if t["control"] == "A." + ref]
            i = len(items)
            owner = {
                "people": "People",
                "site": "Operations",
                "vendor": "Risk",
                "data": "Legal",
                "govern": "Risk",
                "delivery": "IT",
            }.get(family, "Security")
            status = (
                "Gap"
                if linked
                else "Excluded"
                if ref in {"7.6", "8.30"}
                else "Partial"
                if i % 4 == 0 or ref == "5.19"
                else "Implemented"
            )
            reason = {
                "7.6": "No dedicated secure work zones in the scope. Revisit if a restricted room opens.",
                "8.30": "All software is developed in-house. Revisit before contracting development.",
            }.get(
                ref,
                f"Protect {family} processes across the hosted banking service. Request {artifact.lower()}.",
            )
            items.append(
                {
                    "id": "A." + ref,
                    "title": title,
                    "owner": owner,
                    "status": status,
                    "applicable": status != "Excluded",
                    "reason": reason,
                    "csf": csf,
                    "cis": cis,
                    "nist": nist,
                    "artifact": artifact,
                    "tests": [t["id"] for t in linked],
                    "evidence": "Working paper"
                    if linked
                    else "Outside scope"
                    if status == "Excluded"
                    else "Requested"
                    if i % 3 == 0 or status == "Partial"
                    else "Owner attestation",
                }
            )
    for ref, title in enumerate(
        [
            "Exception expiry",
            "Quarterly board pack",
            "Review independence",
            "Model calibration",
            "Concentration limits",
            "Cloud cost limits",
            "Incident exercise",
        ],
        1,
    ):
        items.append(
            {
                "id": f"NX-{ref:02}",
                "title": title,
                "owner": "Risk",
                "status": "Planned",
                "applicable": True,
                "reason": "Additional company requirement in the operating charter.",
                "csf": "GV.OV",
                "cis": None,
                "nist": None,
                "artifact": "Dated committee minutes",
                "tests": [],
                "evidence": "Requested",
            }
        )
    return items


TYPES = [
    *(s[1] for s in SCENARIOS),
    "Unapproved deployment",
    "Payment conflict",
    "Dormant access",
    "Late escalation",
    "Missing backup",
    "Unreviewed access",
    "Missing MFA",
    "Retention overrun",
    "Excess administration",
    "Unmonitored change",
]
REFS = [
    "8.13",
    "5.34",
    "5.19",
    "5.18",
    "8.9",
    "8.32",
    "5.3",
    "5.18",
    "5.26",
    "8.13",
    "5.18",
    "8.5",
    "5.33",
    "8.2",
    "8.15",
]


def band(score):
    return (
        "Critical"
        if score >= 20
        else "High"
        if score >= 12
        else "Moderate"
        if score >= 6
        else "Low"
    )


def risks(controls):
    result = []
    for j, service in enumerate(SYSTEMS):
        for i, topic in enumerate(TYPES):
            n = 15 * j + i
            control = next(c for c in controls if c["id"] == "A." + REFS[i])
            likelihood = 2 + (i * 7 + j * 3) % 4
            impact = 5 if j == 0 else 2 + (i * 3 + j // 2) % 4
            reduction = 1 if control["status"] == "Implemented" else 0
            if (
                control["status"] == "Implemented"
                and control["evidence"] == "Owner attestation"
                and likelihood >= 4
            ):
                reduction += 1
            after = max(1, likelihood - reduction)
            score = after * impact
            result.append(
                {
                    "id": f"R-{n + 1:03}",
                    "title": topic,
                    "service": service,
                    "control": control["id"],
                    "vendor": f"V-{1 + j * 3:03}" if i == 2 else "",
                    "owner": TEAMS[(j + i) % 12],
                    "likelihood": likelihood,
                    "impact": impact,
                    "inherent": likelihood * impact,
                    "residual_likelihood": after,
                    "residual": score,
                    "rating": band(score),
                    "status": "Open",
                    "due": f"2026-{8 + n % 5:02}-{n % 27 + 1:02}",
                    "action": control["artifact"],
                    "version": 0,
                }
            )
    return result
