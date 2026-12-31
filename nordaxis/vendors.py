"""Synthetic supply-chain case files. An unsupported assertion earns no mitigation credit."""

from datetime import date, timedelta

from . import AS_OF

QUESTIONS = [
    (
        "Access",
        "Are privileged sessions protected by MFA?",
        "Access matrix and enrollment export",
        "Require a quarterly privileged-access review.",
    ),
    (
        "Recovery",
        "Has the contracted service passed a recovery exercise?",
        "Service-level recovery log",
        "Require annual witnessed failover testing.",
    ),
    (
        "Privacy",
        "Are deletion and return periods defined?",
        "Signed retention schedule",
        "Attach a retention schedule and exit certificate.",
    ),
    (
        "Incident",
        "Is an incident contact and notice period agreed?",
        "Incident communication addendum",
        "Name a response owner and agree notice deadlines.",
    ),
    (
        "Assurance",
        "Does the independent review cover this service?",
        "Assurance scope statement",
        "Request current service-specific assurance.",
    ),
    (
        "Partners",
        "Are subcontractors declared and subject to review?",
        "Current processor inventory",
        "Require advance notice of new processors.",
    ),
]
SERVICES = [
    "Payment processing",
    "Cloud hosting",
    "Payroll",
    "Customer support",
    "Analytics",
    "Document storage",
]
NAMES = [
    "Maplewire",
    "BorealCompute",
    "ÉrablePay",
    "LacSupport",
    "PrismIQ",
    "ArchiveNord",
    "GraniteLink",
    "KestrelHost",
    "BirchWages",
    "RivierDesk",
    "TotemData",
    "NivalDocs",
    "FinchSwitch",
    "AltitudeVM",
    "TerraStaff",
    "QuillHelp",
    "PolarisBI",
    "MossKeep",
    "OrbitClearing",
    "ArdoiseCloud",
    "IndigoHR",
    "CopperCare",
    "SonarLens",
    "VaultSpring",
    "PeakTransfer",
    "CascadeStack",
    "IrisPayroll",
    "HarbourDesk",
    "CobaltTrends",
    "GlacierFiles",
]


def assess(name, service, criticality, sensitivity, answers, ref):
    if (
        not 1 <= sensitivity <= 5
        or not 1 <= criticality <= 5
        or len(answers) != 6
        or not set(answers)
        <= {"Verified", "Expired", "Contradicted", "Missing", "Out of scope", "No"}
    ):
        raise ValueError("Invalid assessment")
    tier = (
        "Critical"
        if max(criticality, sensitivity) == 5
        else "High"
        if max(criticality, sensitivity) == 4
        else "Standard"
    )
    inherent = criticality * sensitivity
    rows = []
    for i, (topic, question, request, clause) in enumerate(QUESTIONS):
        result = answers[i]
        rows.append(
            {
                "topic": topic,
                "question": question,
                "request": request,
                "claim": "Unanswered"
                if result == "Missing"
                else "No"
                if result == "No"
                else "Yes",
                "status": result,
                "action": clause
                if result != "Verified"
                else "Retain supporting record",
            }
        )
    credit = answers.count("Verified")
    residual = max(1, round(inherent * (1 - credit * 0.11)))
    blockers = "Contradicted" in answers or (
        tier == "Critical" and any(answers[i] != "Verified" for i in (0, 2, 4))
    )
    decision = (
        "Hold"
        if blockers or residual >= 15
        else "Conditional"
        if credit < 6 or residual >= 10
        else "Approve"
    )
    days = {
        "Hold": 30,
        "Conditional": 90,
        "Approve": 180 if tier == "Critical" else 365,
    }[decision]
    return {
        "id": ref,
        "name": name,
        "service": service,
        "tier": tier,
        "criticality": criticality,
        "sensitivity": sensitivity,
        "inherent": inherent,
        "residual": residual,
        "verified": credit,
        "decision": decision,
        "review": (date.fromisoformat(AS_OF) + timedelta(days=days)).isoformat(),
        "answers": rows,
    }


def roster():
    items = []
    for i, n in enumerate(NAMES):
        flags = ["Verified"] * 6
        if i % 5 != 4:
            flags[(i + 4) % 6] = [
                "Out of scope",
                "Expired",
                "Contradicted",
                "Missing",
                "No",
            ][i % 7 % 5]
        if i % 3 == 0:
            flags[1] = "Missing"
        items.append(
            assess(
                n,
                SERVICES[i % 6],
                [5, 5, 4, 3, 2, 4][i % 6],
                [5, 4, 5, 3, 2, 4][i % 6],
                flags,
                f"V-{i + 1:03}",
            )
        )
    return items
