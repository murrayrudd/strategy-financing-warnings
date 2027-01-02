# Early warnings of financing pressure at Strategy

Murray A. Rudd · Futures Insight Research Ltd. · January 1, 2027

## How to interpret the comparison

The same company faces the same noteholders in the same market. In 390 of 3,000 ordinary markets a 91-day issuance plan leaves a financing gap on September 15, 2027. In each of those 390 markets, either of two additional permissions allows the firm to pay in full. A reserve transfer leaves less cash for dividends and interest. A Bitcoin sale leaves less Bitcoin behind each share. Each alternative requires separate authority under the assumptions of the study.

Under all three policies the analyst sees the same 29 inputs at 39 assessment dates through September 3. Of 796 reviews in the warning window, 350 precede a gap under the issuance plan and 446 concern payments covered under that plan. Neither intervention depends on the analyst's review. This is a comparison of possible policies, with no causal effect attributed to an analyst or a real-world frequency assigned to a decision by Strategy.

The conditional comparison in Section 4.10 followed inspection of the results. The plan for the third set of market draws is in [PROTOCOL.md](PROTOCOL.md). The plan was fixed internally after the earlier tests. Its digest and the stored model hashes document file identity. They do not constitute independent registration. The two earlier designs and the correction to the original engine remain distinct. Their [source archive](https://github.com/murrayrudd/strategy-financing-warnings/tree/096a7c57beff3f1d7168447a55e468dde3a7dc14) contains the full development record and the replication materials for Sections 4.1–4.9.

## Results by question

| Manuscript | Primary files | Interpretation |
| --- | --- | --- |
| 4.1 and E.4 | [Reporting weeks](record/bridge.csv), [transaction log](record/transactions.csv), [SEC sources](record/sources.csv) | Retrospective reconstruction through January 1. The full claim is a scenario. Settlement and commitments remain unknown. |
| 4.10 | [Table 11](tables/Table-11.csv), [matched transactions](results/reserve_or_sale.csv), [information check](results/same_history.csv) | The 350 reviews are timely inquiries in the same 390 markets. The analyst does not know which response management will adopt. |
| 4.10 and E.4 | [Paired exposures](results/paired_exposure.csv) and [case snapshots](results/exposure.csv.gz) | Filter on day 273, 439771111 opening shares, near and year. Pairs require both policies to meet payments. The unit is gross BTC per common share. |
| 4.11 | [Table 12](tables/Table-12.csv), [Figure 10](figures/Figure-10.png), [performance](results/performance.csv) | The four information sets vary separate balances and projections. The cash grid combines three allocations with six tender fractions. |
| 4.12 and E.3 | [Table 13](tables/Table-13.csv), [first trades](results/first_sales.csv), [delayed programs](results/delayed.csv) | First trades occur once per path with any sale. A path can have zero, one, or several episodes crossing 1%. |
| E.1 and E.2 | [Table E1](tables/Table-E1.csv), [Table E2](tables/Table-E2.csv), [loss differences](results/comparisons.csv), [regret](results/regret.csv), [priority comparisons](results/frontier.csv), [thresholds](results/thresholds.csv) | Pointwise paired intervals refer to simulated markets. Priority weights proxy the amount or timing of a claim. |
| Additional cash sensitivity | [Table E3](tables/Table-E3.csv), [totals](results/cushion.csv) and [policy breakdown](results/cushion_by_policy.csv) | Separate post hoc illustration at full exercise. The larger cash amounts are hypothetical opening conditions. No transactions after the cutoff enter estimation, threshold selection, or the planned market comparisons. |

## Reproduction

Run from the directory containing S4, prospective, analysis, and revision. Python 3.12 on Linux with the versions in requirements.txt was used. The supplied snapshot includes all inputs required for the extension. The original engine emits CLIP messages when correcting a sub-cent residual in a sale against almost exhausted holdings. The original numerical checks remain active. Keep Python assertions enabled.

To check the stored results and create the new tables and figure without generating the market paths, use a fresh directory for the output.

```sh
python3 -m pip install -r requirements.txt
python3 -B revision/check.py
python3 -B revision/tables.py revision/results ../check-tables
python3 -B revision/figures.py revision/results ../check-figures
```

A complete rerun needs new output and cache paths. Use a working copy on a Linux machine with fork support. The final command rebuilds the retrospective record from the opening template and the transcribed filing entries. It intentionally leaves all prospectively unobserved outcomes empty.

```sh
set -e
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1
python3 -B revision/prepare.py ../development-cache ../rerun
python3 -B revision/study.py ../rerun 6
for name in assess diagnostics frontier exposure matches histories cushion
do
    python3 -B revision/"$name".py ../rerun
done
python3 -B revision/tables.py ../rerun ../rerun-tables
python3 -B revision/figures.py ../rerun ../rerun-figures
python3 -B revision/disclosures.py ../rerun-record
python3 -B revision/check.py ../rerun
```

The last check compares outputs byte by byte with the stored numerical results. Different math libraries or serialization versions may require numerical comparison. The program diagnostics.py additionally checks 10,800 case and outcome combinations with an independent count of review openings, events, and timely matches. histories.py checks the identity of each predictor at each eligible date within each market.

## Reading the data

- The three independent test rounds each use 10,500 simulated markets. Only the third round is generated here. The 3,000 ordinary markets in that round generate 36,000 policy and market pairs. The five challenge designs add separate comparisons. Interventions reuse existing markets.
- The main rows have family ordinary, sample draw, delay 0, opening base, and budget free. A zero tender entry on rows with sample draw denotes the original mixture. Sample cash denotes an imposed tender fraction in percent. Extra reporting delays apply to the ordinary design in the third round. The challenges in this round use the usual releases.
- A and B omit financing projections. C and D include projections. A and C pool cash. B and D separate the balances. Pay denotes a required payment, first denotes the first trade, and cross denotes the 1% crossing. Volume denotes the forward volume regression with a cutoff selected separately for each task.
- The columns opens and loss use cases as the denominator. Multiply opens by 100 for Table E2. Coverage and precision are percentages. A positive contrast means the first named alternative costs more. The prefix equal indicates an additional random adjustment to the smaller expected workload within each replication.
- The 75 compressed NumPy blocks store outcomes by policy, delay, rule, market, and measure. The arrays policies, lags, names, and fields give the keys. Labels store the first sale date, its use (0 none, 1 principal, 2 reserve, 3 STRC repurchase), number of crossings, and stopping day. The exposure snapshots are at days 273 and 722. Day 0 refers to December 16, 2026.
- The initial share count is an estimate using the September Form 10-Q cover and subsequent issuance. Different proxy denominators appear in paired_exposure.csv. All observations in record are separate from the planned tests. Keep any new observations in a versioned copy.

The [original terms](../S4/boundary/prior/combined_LICENSE_SCOPE.md) and [third-party notices](../S4/boundary/prior/october_THIRD_PARTY_NOTICES.md) accompany the retained engine. The historical Coin Metrics Community Data extract used for continuity checks is subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
