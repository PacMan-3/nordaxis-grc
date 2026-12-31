"""Illustrative compound annual losses in CAD. All assumptions are synthetic."""

import numpy as np

SCENARIOS = [
    (
        "R-001",
        "Ransomware outage",
        "Isolated recovery copies",
        0.38,
        1200000,
        0.95,
        0.20,
        0.58,
        115000,
    ),
    (
        "R-002",
        "Customer data disclosure",
        "Data minimization",
        0.21,
        2400000,
        1.1,
        0.28,
        0.47,
        178000,
    ),
    (
        "R-003",
        "Processor interruption",
        "Secondary processor",
        1.4,
        220000,
        0.72,
        0.05,
        0.62,
        145000,
    ),
    (
        "R-004",
        "Insider exposure",
        "Access recertification",
        0.65,
        290000,
        0.88,
        0.55,
        0.12,
        82000,
    ),
    (
        "R-005",
        "Cloud configuration error",
        "Policy gate",
        2.1,
        97000,
        0.81,
        0.66,
        0.05,
        61000,
    ),
]


def summary(x):
    return {
        "mean": round(float(x.mean())),
        "p50": int(np.percentile(x, 50)),
        "p95": int(np.percentile(x, 95)),
        "p99": int(np.percentile(x, 99)),
        "over1m": round(float((x > 1e6).mean()) * 100, 2),
    }


def simulate(
    trials=100000, seed=730, frequency=1.0, severity=1.0, effect=1.0, budget=350000
):
    if not (
        100 <= trials <= 200000
        and 0.25 <= frequency <= 2
        and 0.25 <= severity <= 2
        and 0 <= effect <= 1.4
        and 0 <= budget <= 2000000
    ):
        raise ValueError("Assumption outside lab range")
    rng = np.random.default_rng(seed)
    base = []
    treated = []
    rows = []
    for key, name, control, rate, median, sigma, cut, cap, cost in SCENARIOS:
        count = rng.poisson(rate * frequency, trials)
        year = np.repeat(np.arange(trials), count)
        loss = rng.lognormal(np.log(median * severity), sigma, year.size)
        keep = rng.random(year.size) >= cut * effect
        before = np.bincount(year, weights=loss, minlength=trials)
        after = np.bincount(
            year, weights=loss * keep * (1 - cap * effect), minlength=trials
        )
        x, y = summary(before), summary(after)
        base.append(before)
        treated.append(after)
        delta = x["mean"] - y["mean"]
        rows.append(
            {
                "id": key,
                "name": name,
                "control": control,
                "rate": rate,
                "median": median,
                "sigma": sigma,
                "frequency_cut": cut,
                "magnitude_cut": cap,
                "cost": cost,
                "baseline": x,
                "residual": y,
                "avoided": delta,
                "net": delta - cost,
            }
        )
    # Exhaustive search is cheap for five independent investments. Include the option to do nothing.
    options = []
    for mask in range(32):
        pick = [i for i in range(5) if mask & 1 << i]
        cost = sum(rows[i]["cost"] for i in pick)
        if cost <= budget:
            options.append((sum(rows[i]["net"] for i in pick), -cost, pick))
    net, negative, choice = max(options)
    x = np.sum(base, axis=0)
    y = np.sum([treated[i] if i in choice else b for i, b in enumerate(base)], axis=0)
    curve = [
        {
            "cad": t,
            "current": round(float((x > t).mean()) * 100, 3),
            "proposed": round(float((y > t).mean()) * 100, 3),
        }
        for t in range(0, 10000001, 250000)
    ]
    return {
        "trials": trials,
        "seed": seed,
        "frequency": frequency,
        "severity": severity,
        "effect": effect,
        "budget": budget,
        "scenarios": rows,
        "current": summary(x),
        "proposed": summary(y),
        "net": net,
        "spend": -negative,
        "funded": [rows[i]["id"] for i in choice],
        "curve": curve,
        "sensitivity": [
            {"factor": f, "net": round((net - negative) * f + negative)}
            for f in [0.6, 0.8, 1, 1.2, 1.4]
        ],
    }
