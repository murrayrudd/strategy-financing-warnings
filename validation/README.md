# When does an analyst regret choosing a warning rule?

**Independent follow-up for the fifth draft · December 31, 2026**

The analyst decides when to investigate a payment or a large Bitcoin sale. Strategy chooses its financing policy independently. Noteholders decide how much principal to tender. The analyst learns the final amount too late to use it in an advance warning.

The [protocol recorded before the new draws](https://github.com/murrayrudd/strategy-financing-warnings/blob/0f0ffebe9428538b67022e7a66a2ce4eb7642c58/validation/PROTOCOL.md) follows the [exploratory analysis](../sensitivity/README.md). The follow-up uses the original [daily financial model](../S4/boundary/engine.py), information cutoff of December 16, 2026, fitted rules, thresholds and review costs. The simulations, vulnerability tests and regret calculations run in Python without EMA Workbench. The earlier software comparison remains separate. Two previously identified groups enter a secondary check as fixed conditions.

## What the paired markets show

How much principal noteholders present at the September 2027 put changes the value of investigating exactly the same warning. Across 36,000 cases the dated cash rule opens 10,443 reviews during the preceding 90 days. When holders tender half the eligible principal, every one of those reviews is a false alarm. At full exercise the same reviews anticipate 6,823 of 7,295 shortfalls on that date. The original pooled rule opens no review in that period. This comparison holds other external conditions fixed and lets financing decisions respond as information arrives.

![Shortfalls and the difference in payment loss for eight fractions of principal tendered](exhibits/figure-9.png)

**Figure 9.** Each row uses the same 3,000 ordinary markets and 12 financing policies. The dashed line separates tested amounts below and above opening USD Cash. The bars on the left count shortfalls on the first put date. The points on the right measure mean payment loss over the entire study. Whiskers give paired 95% simulation intervals. Negative differences favor dated cash. The first put covers $1,010 million of principal. Opening USD Cash of $847.4 million covers 83.9%. Other claims and changes in financing can move the point at which a particular payment falls short. The experiment does not identify an exact threshold.

| Comparison in ordinary markets | Dated less pooled loss at observed workloads | Dated less pooled loss at equal expected workloads |
| --- | ---: | ---: |
| Payment, no or half exercise in conditional design proportions | −0.019 [−0.037, 0.002] | +0.130 [0.107, 0.153] |
| Payment, full exercise | −1.175 [−1.208, −1.141] | −0.923 [−0.949, −0.896] |
| Sales, all 12 policies | −0.263 [−0.277, −0.249] | −0.181 [−0.195, −0.166] |
| Sales, excluding the annual plan allowing up to 20 sessions to issue common shares | +0.105 [0.091, 0.120] | +0.199 [0.184, 0.215] |

One [planned comparison](results/tests.csv) failed its criterion. At equal expected workloads, the 95% interval for the lower exercise levels lies above the upper tolerance of 0.10 units. Pooling cash costs less in that comparison. The lower levels receive weights of 0.40 for zero and 0.60 for half exercise. I compute the workload adjustment separately at each level. In the original mix of exercise levels, pooled cash with comparable financing projections also beats dated cash at equal expected workloads by 0.150 units per case. This alternative changes the information available to the analyst.

The sales exclusion removes a whole policy. The [earlier timing comparison](../analysis/results/waiting.csv) varies only the number of sessions management allows for issuance. With all policies included in the new markets, the dated rule gives timely notice before the first contributing sale in 23.1% of large sales episodes.

## What regret measures

I assign one unit to a false alarm, five to a missed event, 0.10 to each review and 0.15 extra to a renewal. A warning counts as timely if a review opens 7–90 days before the event. The adjusted comparison equates expected review counts by mixing the more active rule with no review, independently of outcomes. Missed events in cases without reviews incur their full cost.

For each market, I average loss over the policies in scope. I then subtract the smaller of the two rule averages from each average. This gives the cost of choosing each rule relative to the better choice in hindsight. Taking the minimum first would give the benchmark advance knowledge of the financing policy. [Table D1](exhibits/table-D1.csv) reports mean and 95th percentile regret at observed workloads. The final columns give an adjusted difference in mean loss.

At the original exercise mix, payment regret averaged 0.123 units per case for dated cash and 0.724 for pooled cash. Their 95th percentiles were 0.775 and 2.767. The largest observed values were 4.51 and 3.68. The maxima describe this set of draws. They do not bound future losses. The [wider choice set](results/regret.csv) includes pooled cash with comparable projections and no review. Regret depends on which alternatives are available.

## Design and evidence

Three replications of 1,000 ordinary markets and five challenge designs of three replications of 500 markets give 10,500 new markets. I retain all 12 policies in the first five designs and evaluate the previously withheld policy alone in the sixth. The original exercise mix uses the first draw in each market. Eight additional runs on each ordinary market vary the initial share tendered, leaving subsequent fractions fixed. Those runs contribute paired comparisons. They leave the number of independent markets unchanged.

The [design file](design.json) fixes the seeds, exercise levels, delays and costs. I resample entire markets 2,000 times within replications, keeping the rules, policies and exercise levels together. The intervals describe variation across draws conditional on this model. They provide no real-world probability of exercise, payment failure or a sale.

| Files | Contents |
| --- | --- |
| [Simulation blocks](blocks) | 18 blocks with the original exercise mix and three release schedules, plus 24 matched exercise blocks. The counts array is indexed by reporting delay, policy, objective, rule, count field and market. |
| [Tests](results/tests.csv) | All ten planned comparisons, criteria, intervals and individual replications. |
| [Comparisons](results/comparisons.csv) and [counts](results/losses.csv) | Full-period loss, the first put, subsequent costs, review counts, delays, and alternative miss costs. |
| [Regret](results/regret.csv) and [rankings](results/ranking.csv) | Two- and four-choice regret, relative performance, and ties. |
| [Exercise contrasts](results/exercise_differences.csv) | Paired differences relative to zero, half and full exercise at observed workloads. |
| [Vulnerability](results/vulnerability.csv) | Frequency of higher loss under dated cash inside and outside the [fixed groups](../sensitivity/results/conditions.csv). The payment group separates 44.7% from 11.0%. For sales the difference between 23.2% and 21.7% is weak. These conditions include future information unavailable when opening a review. |
| [Figure 9 data](exhibits/figure-9.csv) and [Table D1 data](exhibits/table-D1.csv) | Source values for Section 4.9 and Appendix D. Vector copies of [Figure 9 as PDF](exhibits/figure-9.pdf) and [SVG](exhibits/figure-9.svg) are included. |

The original pooled rule is `basic`, dated cash is `uses`, and pooled cash with projections is `horizons`. In the scenario field, `draw` uses the first tender drawn, `t85` sets the first tender to 85%, and `omit_wait20` removes the annual plan with up to 20 sessions for issuance. The first-put fields apply only to payments, and the measure of notice before the first sale applies only to sales.

## Reproduce the analysis

Run with Python 3.12 and assertions enabled from the repository root. The first check verifies the archived files. The arithmetic audit reconstructs losses independently from event and review counts, using twentieths of a loss unit. It checks the 82 settings, both regret calculations, ten estimates and twenty interval bounds. The original-market check reruns all three ordinary replications and compares their totals with the earlier archive.

```sh
python -B verify.py
python -m pip install -r requirements.txt
python -B validation/audit.py
python -B validation/verify_archive.py
```

Use an unused destination for the new runs. To reproduce only the summaries, substitute `validation/blocks` for `followup/blocks` in the second and third commands and skip the first.

```sh
python -B validation/simulate.py followup/blocks --workers 2
python -B validation/summarize.py followup/blocks followup/results
python -B validation/audit.py followup/blocks followup/results
python -B validation/exhibits.py followup/results followup/exhibits
```

The summary script also checks that selecting each market’s original tender from the paired runs reproduces the direct simulation at the usual reporting dates. It checks that the number of early payment reviews in each case is unchanged across the eight tender levels.
