# 03 • Cyber loss modelling

**Investment memo.** With a fictional annual ceiling of CAD 350,000, fund recovery isolation and data minimization for CAD 293,000. The simulation estimates CAD 750,037 of net annual benefit. Ask for independent estimates before relying on this ranking.

**Résumé.** Le scénario de référence retient les copies de reprise isolées et la minimisation des données. Le budget proposé s'élève à 293 000 $ CA. Les hypothèses de pertes et d'efficacité restent à confirmer.

| Scenario | Frequency / year | Median cost per event | Log sigma | Frequency cut | Severity cut | Annual cost |
|---|---:|---:|---:|---:|---:|---:|
| R-001 • Outage | 0.38 | $1,200,000 | 0.95 | 20% | 58% | $115,000 |
| R-002 • Disclosure | 0.21 | $2,400,000 | 1.10 | 28% | 47% | $178,000 |
| R-003 • Processor | 1.40 | $220,000 | 0.72 | 5% | 62% | $145,000 |
| R-004 • Insider | 0.65 | $290,000 | 0.88 | 55% | 12% | $82,000 |
| R-005 • Configuration | 2.10 | $97,000 | 0.81 | 66% | 5% | $61,000 |

## Method and challenge

The [engine](../../nordaxis/quant.py) uses a simplified FAIR-inspired frequency and magnitude model. Each scenario draws Poisson annual event counts and independent lognormal event losses. Treatment removes some events and scales the survivors. Paired comparisons use the same simulated events. Portfolio results sum each year's losses before calculating percentiles. Seed 730 and 100,000 trials make the baseline repeatable within a fixed NumPy version.

Enumerate the 32 possible investment subsets, reject those exceeding budget and maximize the sum of mean losses avoided less annual cost. The empty set is feasible. The sensitivity table scales estimated benefits with the funded controls fixed. The chart shows the probability of exceeding each annual loss amount.

Set effectiveness to zero. Funding should disappear. Then raise severity and record the change in the 95th percentile. Save both runs as JSON. A reviewer should challenge independence, common suppliers, extreme tails, double counting of outages and the assumed benefit of each intervention. The estimates are invented and the model is not a full FAIR analysis.

[The Open Group risk analysis overview](https://help.opengroup.org/hc/en-us/articles/32130483875986-Role-Based-Benefits-Matrix-Open-FAIR-2-Foundation-Certification)
