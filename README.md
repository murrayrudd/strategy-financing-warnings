# Early warnings of financing pressure at Strategy

**[Download the working paper (PDF, 38 pages)](https://raw.githubusercontent.com/murrayrudd/strategy-financing-warnings/main/manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf)** · [Read on GitHub](manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf)

**Murray A. Rudd** · Futures Insight Research Ltd. · January 1, 2027

Submitted to SSRN on January 1, 2027. DOI pending.

How early could an outside analyst identify a payment that Strategy might have difficulty meeting? Would the analyst have time to act before Strategy began selling Bitcoin to raise the money?

This repository contains the corporate record, simulation code, fitted warning rules, independent tests, and exhibits for the paper. The information cutoff is **December 16, 2026 at 4 p.m. New York time**. The reports preserved in the development folders document earlier stages of the research.

## Main findings

In the baseline simulations, an analyst pooling cash balances identified 64.8% of payment shortfalls 7–90 days in advance. Distinguishing the permitted uses of cash and projecting the pace of financing needed to settle by each deadline raised coverage to 88.6%. The two rules usually gave notice on the same day when both succeeded. Only 39.0% of reviews under the dated cash rule gave timely notice of a shortfall. In both the exploratory comparison and the independent follow-up, pooled cash with comparable projections incurred less loss than dated cash at the same expected number of payment reviews.

The dated cash rule gave timely notice in 71.3% of episodes in which gross sales reached 1% of reported Bitcoin holdings within 90 days. A timely review preceded the first contributing sale in 23.0% of all episodes. Much of that advance notice depended on how long management tried to place common shares before selling Bitcoin.

The original independent tests cover 10,500 simulated markets. The baseline uses 12 policies in each of 3,000 markets, yielding 36,000 cases. The supplementary comparisons reuse these markets. Frequencies describe the simulated cases. They provide no estimate of Strategy’s real-world probability of default or of selling Bitcoin.

## Vulnerability and regret

The [vulnerability and regret analysis](validation/README.md) tests the same warning rules in 10,500 additional markets. How much principal noteholders present for repayment determines whether earlier investigation pays off. At half exercise, all 10,443 dated cash reviews in the 90 days before the September 2027 put prove false alarms. At full exercise, those same reviews anticipate 6,823 of 7,295 shortfalls at the put. At equal expected workloads, pooled cash costs less when noteholders present half the principal or none. Dated cash costs less at full exercise. For sales, omitting the annual financing policy that permits up to 20 trading sessions for share issuance reverses the ranking.

The [follow-up protocol](validation/PROTOCOL.md) preceded the new draws. [All ten comparisons](validation/results/tests.csv) include the one that failed its stated tolerance. The [regret calculations](validation/results/regret.csv) give the additional cost of choosing each rule relative to the best available alternative in the same market.

## Reading the evidence

| Research question | Evidence |
| --- | --- |
| What could an analyst know by the cutoff? | [Filing register](S1/data/sec.csv), [payment calendar](S1/results/payment_days.csv), [opening ledger](S1/results/ledger.csv), and [cash permissions](S1/README.md) |
| How were the rules chosen? | [Development design](S3/README.md), [candidate rules](S3/models.py), and [test protocol](S3/Strategy-Warning-Protocol-v01.md) |
| What survived independent testing? | [Results guide](S4/README.md), [performance](S4/summary/performance.csv), [paired decisions](S4/summary/decision_grid.csv), and [corrected model](S4/boundary) |
| How much notice did investors receive? | [Matched review dates](analysis/results/lead_comparison.csv), [first put](analysis/results/payment_costs.csv), [alternative budgets](analysis/results/budgets.csv), and [time allowed for issuance](analysis/results/waiting.csv) |
| Where are the exhibits? | [Figures 1–8](exhibits/images) and [Tables 1–10, A1–A2, B1–B2, and C1–C2](exhibits/table_data), including notes and captions |
| What changed after the first independent tests? | [Follow-up guide](validation/README.md), [Figure 9](validation/exhibits/figure-9.png), [Table D1](validation/exhibits/table-D1.csv), and [vulnerability tests](validation/results/vulnerability.csv) |
| How could the warnings be assessed prospectively? | [Assessment template](prospective/README.md). Only the opening information set has been reconstructed. |

The folder names S1, S3, and S4 retain the original numbering of the research stages. The intermediate checks are preserved in the development baseline. The final independent runs include two [documented computational corrections](S4/defect_log.md). Earlier attempts, their logs, and the original protocol are retained for audit. Use the results in [S4/summary](S4/summary) for the independent tests. Section 4.8 and Appendix C describe later exploratory comparisons. Section 4.9 and Appendix D report the independent follow-up.

## Methods and implementation

The study applies robust decision making across matched simulated markets. The [daily engine](S4/boundary/engine.py) records what management does. The [reporting model](S4/boundary/panel.py) establishes the information available to the analyst. An alert does not change management’s behavior.

The primary warning rules use logistic regression in scikit-learn. The separate scenario discovery exercise uses a [study-specific Python and NumPy implementation of PRIM](S4/boundary/models.py). The [earlier Strategy study](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/main/model/rdm_analyze.py) used EMA Workbench. The simulations, fitting, custom scenario discovery, vulnerability tests and regret calculations run without that package.

A separate [exploratory analysis of warning rule failures](sensitivity/README.md) compares the custom search with EMA Workbench 3.0.0. It also asks when the dated cash rule incurred more loss than pooled cash. This comparison followed inspection of the original results. The new tests use two fixed groups from that exercise for a secondary breakdown only. Neither group determines the warning rules or the primary tests.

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
```

## Replication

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

The following commands regenerate the exhibits in place from the archived results. Use a separate working copy for this step. Image metadata, fonts, and rendering libraries can change the checksums.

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

Rudd MA. 2027. *[Early warnings of financing pressure at Strategy](manuscript/Rudd-Strategy-Financing-Warnings-2027-01-01.pdf)*. Working paper, Futures Insight Research Ltd., January 1. [Replication materials](https://github.com/murrayrudd/strategy-financing-warnings). For replication, identify the commit used.

The [corporate register](S1/data/sec.csv) and [market data register](S1/data/market.csv) identify the primary sources. Earlier software and data retain their [original terms](S3/prior/combined_LICENSE_SCOPE.md) and [third-party notices](S3/prior/october_THIRD_PARTY_NOTICES.md). The historical Coin Metrics Community Data extract used for continuity checks is subject to [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/).
