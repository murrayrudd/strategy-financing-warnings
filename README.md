# Early warnings of financing pressure at Strategy

**[Download the working paper (version 2, PDF, 45 pages)](https://raw.githubusercontent.com/murrayrudd/strategy-financing-warnings/main/manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf)** · [Read on GitHub](manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf) · [Version 2 replication guide](revision/README.md)

**Murray A. Rudd** · Futures Insight Research Ltd. · January 1, 2027

Version 2 submitted to SSRN on January 1, 2027. DOI pending.

Strategy could pay its creditors in full and leave common shareholders with less Bitcoin per share. How early could an investor recognize a financing gap? Would the same warning reveal how management would close it?

## What the same warning means for two investors

In [Table 11](revision/tables/Table-11.csv), a 91-day plan to issue common shares left Strategy short of the $1.01 billion due on September 15, 2027, in 390 of 3,000 simulated markets. An analyst opened 796 reviews and identified 350 of the 390 gaps at least a week in advance. The analyst saw the same financing history under three policies through the last assessment that allowed a week’s notice.

| Response to the gap | Full payments in the 390 markets | What changed at the median |
| --- | ---: | --- |
| Rely on planned issuance alone | 0 | $162.6 million of principal remained unpaid. |
| Authorize a reserve transfer | 390 | Strategy drew $162.6 million from cash set aside for interest and preferred dividends. |
| Authorize a Bitcoin sale | 390 | Strategy sold 4,682 BTC and left the reserve intact. |

A creditor could investigate whether the board could authorize another source of cash in time. A common shareholder would also want to know how much Bitcoin each share would represent after payment. Even if management avoided a sale, issuing more shares could reduce that exposure. The [paired comparisons](revision/results/paired_exposure.csv) measure gross Bitcoin per share. Shareholders also have an interest in the cash retained and the reduction in financing risk.

## What the analyst could anticipate

- **Payment shortfalls.** In the first round, separating cash by permitted use and projecting financing needs by deadline raised the share of shortfalls identified 7–90 days in advance from 64.8% to 88.6%. Only 39.0% of reviews under the second rule gave timely notice. [Table 12](revision/tables/Table-12.csv) separates the contributions of balances and projections in the third round. [Table E2](revision/tables/Table-E2.csv) shows how the results change when analysts have less time.
- **The first Bitcoin sale.** A rule fitted to the first trade anticipated 2,941 of 16,620 first sales (17.7%). One policy that allowed 20 trading sessions to place shares before selling accounted for 2,719 of those warnings. [Table 13](revision/tables/Table-13.csv) distinguishes the first trade of any size from the date cumulative sales reached 1% of holdings within 90 days.

The study uses three independent sets of 10,500 simulated markets. Each includes 3,000 ordinary markets and five groups of 1,500 markets that test more difficult conditions. Applying 12 policies to the ordinary markets gives 36,000 cases per round. The frequencies describe these simulations. They do not estimate Strategy’s probability of default or a Bitcoin sale.

The planned tests use information available by **December 16, 2026, at 4 p.m. New York time**. The [disclosure record](revision/record/README.md) separately traces two subsequent weekly filings through January 1, 2027. The reported increase in USD Cash would cover the first claim in full if the funds had settled and remained available. [Table E3](revision/tables/Table-E3.csv) examines how the source of additional cash could affect later payments.

## Vulnerability and regret

The [second round](validation/README.md) tests how the choice of warning rule depends on financing policy and market conditions. How much principal noteholders present for repayment determines whether earlier investigation pays off. At half exercise, all 10,443 dated cash reviews in the 90 days before the September 2027 put prove false alarms. At full exercise, those same reviews anticipate 6,823 of 7,295 shortfalls at the put. At equal expected workloads, pooled cash costs less when noteholders present half the principal or none. Dated cash costs less at full exercise. For sales, omitting the annual financing policy that permits up to 20 trading sessions for share issuance reverses the ranking.

The [follow-up protocol](validation/PROTOCOL.md) preceded the second round of draws. [All ten comparisons](validation/results/tests.csv) include the one that failed its stated tolerance. The [regret calculations](validation/results/regret.csv) give the additional cost of choosing each rule relative to the best available alternative in the same market.

## Reading the evidence

| Research question | Evidence |
| --- | --- |
| What could an analyst know by the cutoff? | [Filing register](S1/data/sec.csv), [payment calendar](S1/results/payment_days.csv), [opening ledger](S1/results/ledger.csv), and [cash permissions](S1/README.md) |
| How were the rules chosen? | [Development design](S3/README.md), [candidate rules](S3/models.py), and [test protocol](S3/Strategy-Warning-Protocol-v01.md) |
| What survived independent testing? | [Results guide](S4/README.md), [performance](S4/summary/performance.csv), [paired decisions](S4/summary/decision_grid.csv), and [corrected model](S4/boundary) |
| How much notice did investors receive? | [Matched review dates](analysis/results/lead_comparison.csv), [first put](analysis/results/payment_costs.csv), [alternative budgets](analysis/results/budgets.csv), and [time allowed for issuance](analysis/results/waiting.csv) |
| Where are the exhibits? | [Figures 1–8](exhibits/images) and [Tables 1–10, A1–A2, B1–B2, and C1–C2](exhibits/table_data), including notes and captions |
| What changed after the first independent tests? | [Follow-up guide](validation/README.md), [Figure 9](validation/exhibits/figure-9.png), [Table D1](validation/exhibits/table-D1.csv), and [vulnerability tests](validation/results/vulnerability.csv) |
| What does version 2 add? | [Third-round design](revision/PROTOCOL.md), [fitted rules](revision/results/fixed.json), [simulation results](revision/results), [Tables 11–13 and E1–E3](revision/tables), and [Figure 10](revision/figures/Figure-10.png) |
| What changed after December 16? | [Original assessment template](prospective/README.md), [filing sources](revision/record/sources.csv), [transactions](revision/record/transactions.csv), and [estimated satoshis per common share](revision/record/bridge.csv). The September 2027 payment outcome remains open. |

The folder names S1, S3, and S4 retain the original numbering of the research stages. The intermediate checks are preserved in the development baseline. The final independent runs include two [documented computational corrections](S4/defect_log.md). Earlier attempts, their logs, and the original protocol are retained for audit. Use the results in [S4/summary](S4/summary) for the independent tests. Section 4.8 and Appendix C describe later exploratory comparisons. Section 4.9 and Appendix D report the independent follow-up. Sections 4.10–4.12 and Appendix E cover the third round. The [version 2 guide](revision/README.md) distinguishes the planned comparisons from those made after inspecting the results.

## Methods and implementation

The study applies robust decision making across matched simulated markets. The [daily engine](S4/boundary/engine.py) records what management does. The [reporting model](S4/boundary/panel.py) establishes the information available to the analyst. An alert does not change management’s behavior.

The primary warning rules use logistic regression in scikit-learn. The separate scenario discovery exercise uses a [study-specific Python and NumPy implementation of PRIM](S4/boundary/models.py). The [earlier Strategy study](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/main/model/rdm_analyze.py) used EMA Workbench. The simulations, fitting, custom scenario discovery, vulnerability tests and regret calculations run without that package.

A separate [exploratory analysis of warning rule failures](sensitivity/README.md) compares the custom search with EMA Workbench 3.0.0. It also asks when the dated cash rule incurred more loss than pooled cash. This comparison followed inspection of the original results. The second round uses two fixed groups from that exercise for a secondary breakdown only. Neither group determines the warning rules or the primary tests.

## Verification

Use Python 3.12. The reference environment used CPython 3.12.16 on Linux. Run the commands from the repository root, with assertions enabled. The first command uses only the standard library. It verifies the supplementary files, reassembles the large development audit from 15 parts in [archive](archive), and checks the three original manifests. The restored file is ignored by Git. After installing the listed dependencies, the original calculations use local inputs. Only the optional sensitivity analysis requires EMA Workbench.

```sh
python -B verify.py
python -m pip install -r requirements.txt
(cd S1 && python -B -m unittest -q test_ledger)
(cd S3 && python -B -m unittest -q test_step3)
(cd S4 && python -B verify.py)
(cd S4/boundary && python -B -m unittest -q test_step3)
python -B exhibits/check.py
python -B analysis/verify.py
python -B validation/audit.py
python -B revision/check.py
```

The [root checksums](SHA256SUMS) cover the paper and supplementary files. The last command also checks the [version 2 manifest](revision/FILES.sha256), including the inputs shared with the earlier rounds.

## Replication

To reproduce the six new tables and Figure 10 from the stored results, use fresh output directories. The [full version 2 instructions](revision/README.md#reproduction) also cover refitting the rules, simulating the third round, rebuilding the disclosure record, and checking the numerical results.

```sh
python -B revision/tables.py revision/results ../check-tables
python -B revision/figures.py revision/results ../check-figures
```

To regenerate the development results, run `(cd S3 && python -B rerun.py)`. The script fits the candidate rules in temporary storage and checks 62 output files and three supplementary summaries. Allow several GB of temporary space and memory.

To rerun the 18 independent blocks, start with an unused output directory. The two workers in the example use the registered seeds. See the [independent testing guide](S4/README.md) for details.

```sh
(
  cd S4 || exit 1
  python -B run_final.py reproduction 2
  python -B reduce_results.py reproduction/blocks reproduction/summary
  python -B audit_comparisons.py reproduction/blocks reproduction/summary
  python -B date_check.py reproduction/blocks reproduction/summary
  python -B boundary_check.py reproduction/summary
)
```

The supplementary analysis can run separately using the archived independent tests. The first command checks the input lock, fits the alternative budgets, and replays the original rules. The final command compares the new numerical results with the archive.

```sh
python -B analysis/comparisons.py S4 new_run
python -B analysis/matched.py S4 new_run
python -B analysis/paired.py new_run
python -B analysis/verify.py new_run
```

The following commands regenerate the original exhibits in place from the archived results. Use a separate working copy for this step. Image metadata, fonts, and rendering libraries can change the checksums.

```sh
python -B exhibits/tables.py
python -B exhibits/figures.py
python -B exhibits/check.py
```

See the [follow-up instructions](validation/README.md#reproduce-the-analysis) to verify the original-market replay, regenerate the 42 additional simulation blocks and reproduce Figure 9 and Table D1.

## Interpreting the files

- `basic` denotes pooled cash, `uses` dated cash, `horizons` pooled cash with additional projections, and `transferable` the budget in which the analyst counts reserve excess toward principal.
- In the primary paired tests, negative loss differences favor dated cash. In `payment_costs.csv`, positive savings favor dated cash. In `lead_comparison.csv`, positive differences indicate earlier notice under dated cash.
- Table C1 changes the analyst’s information. Table C2 varies the wait before the first sale under the annual plan while holding the original warning rules fixed. The paired intervals resample entire markets 2,000 times. They exclude uncertainty over the choice of these exploratory comparisons.

## Citation and sources

Rudd MA. 2027. *[Early warnings of financing pressure at Strategy](manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf)*. Working paper, version 2, Futures Insight Research Ltd., January 1. [Replication materials](https://github.com/murrayrudd/strategy-financing-warnings). For replication, identify the commit used. The [first version and its replication files](https://github.com/murrayrudd/strategy-financing-warnings/tree/096a7c57beff3f1d7168447a55e468dde3a7dc14) remain available.

The [corporate register](S1/data/sec.csv) and [market data register](S1/data/market.csv) identify the primary sources. Earlier software and data retain their [original terms](S3/prior/combined_LICENSE_SCOPE.md) and [third-party notices](S3/prior/october_THIRD_PARTY_NOTICES.md). The historical Coin Metrics Community Data extract used for continuity checks is subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
