# Early warnings of financing pressure · Step 3

**Research cutoff** — 2026-12-16 at 16:00 New York time. Internal v01 for Paper 1. The development simulations are complete. No independent block has been generated. The report and protocol can be read without installing any software.

## Starting points

- Strategy-Early-Warnings-v01.pdf presents the decision, evidence and limitations.
- Strategy-Warning-Protocol-v01.md fixes the two objectives and the next-stage comparisons.
- results/main_performance.csv, main_contrasts.csv and main_policy.csv are the primary exhibits. Read **uses** as dated cash and **basic** as the fitted pooled-cash benchmark. Lower loss is better. The main difference is uses minus basic.
- results/main_drop.csv omits each financing rule in turn. main_weights.csv changes its weight with the remaining weights equal. main_cost.csv changes the cost of a miss at fixed cutoffs. main7 and main14 repeat the comparison with delayed releases.
- results/secondary_results.csv includes the partial account split, the extended model without report age and shallow decision trees. results/audit_performance.csv compares all initial candidates. The tuning winner **access** remains in the archive. The final primary pair was chosen after examining delays in development.
- results/paired_settlement.csv records 400 paired simulations at the 2027-09-03 review. history_bounds.csv and history_totals.csv give lower bounds based on identical recorded histories within the same market. These use equal policy weights and float32 features. The counts are conditional on the fields and the reporting convention.
- results/audit_prim_boxes.csv and deployed_prim_stability.csv give box descriptions and the sensitivity of the tuned rule. audit_prim_stability.csv evaluates the entire box union. These answer different questions.
- addenda/ contains the final pair's alternative outcome definitions, weekly subsets and gross volume quantiles. Longer windows apply the same score to a different label. The 90-day threshold was never tuned for those horizons.

## What makes a record

The independent unit is the parent market. The audit has 400 parents crossed with 12 policy variants and 92 possible review dates. A review after the first stop is excluded. The resulting 378,914 at-risk observations are correlated. results/parents.csv supplies allocation and generator inputs. rules.csv lists all financing rules. The last four are diagnostic and were excluded from training and the main contrasts. dates.csv maps an integer day to a review date, reported period, release, security price date and end of follow-up.

The two compressed audit files ending in public and labels join on parent, rule and review_day. Each key is unique. Neither parent nor rule enters a classifier. The public file excludes hypothetical and internal fields. The labels file includes forward hits, first forward crossing lead, lead to an independently measured episode, first contributing sale relative to the review and actual BTC volume through the stop or day 90. The openings file gives one row per initiated review for selected rules. Episode matches and weekly forward labels need not agree. The path-loss file contains one row per endpoint, rule, market and policy for selected models. main_parents.csv averages the primary outcomes across policies within parent.

The term **pay** means an uncovered required payment. Codes 0, 1, 2 and 3 indicate no stop, interest, a required outflow including the dated other-debt proxy, and principal. The **sale** label covers all gross BTC sold, including sales for discretionary repurchases. No netting, price impact or endogenous reaction between markets and the company's financing is assumed. Future conversion, taxes, operating inflows and legal capacity for distributions are outside this experiment. Execution is capped at 100,000 BTC per order subject to available coins. The benchmark price histories begin at the study opening.

Public budget fields use USD millions. Market quotes are dollars per unit. Sales and gap coin ratios are percentages, with 1 meaning 1%. The ledger records amounts in cents and full shares. A placement order creates pending proceeds. Available cash changes on settlement. Reported financing flows measure orders. The internal variable settled_pref_net retains a historical label and stores gross preferred order value. It enters preferred28 as an issuance measure only. This distinction matters when settlements lag.

## Reproduce the development results

Run in the extracted directory. The development environment was CPython 3.12.16 on Linux. Reserve several GB of temporary disk and memory. The package is self-contained apart from the Python runtime and libraries. The commands use no network data and never start the independent experiments.

```sh
python -m pip install -r requirements.txt
python -m unittest -v test_step3
python rerun.py
```

The test suite checks dates, settlement, payment rights, information availability, event washout, alert accounting, paired uncertainty and exports. The rerun verifies packaged hashes, reconstructs the development data in a temporary directory, replays the seven prior cases, fits and evaluates every candidate, then compares 62 result files and three additional summaries. Compressed CSV files are compared after decompression. Small numerical discrepancies can arise with different math libraries. Do not overwrite the frozen files to mask a difference.

## Code and records

- baseline/ holds the Step 1 extracts, source links, calendar references and the Step 2 comparison counts. Refer to baseline/data/sec.csv for the company sources and baseline/data/market.csv for market provenance. The ledger is a reconstruction from the frozen sources.
- prior/ contains the components used from the earlier research, notices, and Coin Metrics historical data used solely in the old training-path continuity check. See prior/october_THIRD_PARTY_NOTICES.md and prior/data/historical/provenance.json for attribution and CC BY-NC 4.0 terms. Earlier research is available at [Strategy financing pathways](https://github.com/murrayrudd/strategy-financing-pathways) and the [October pinned model](https://github.com/murrayrudd/strategy-financing-rdm-v2/tree/c1f6438221e216480d1e9639e8efc92cdddd13f6).
- markets.py, design.py, engine.py and panel.py define time, parent shocks, policy, account movements, report vintages, the public budget and event clocks. generate.py keeps predictors separate from labels.
- models.py, scoring.py, evaluate.py, challenges.py, information.py, primary.py and addenda.py cover fitting, loss, contrasts, diagnostics, paired examples and the final comparison. Results are recorded to nine significant digits in CSV and unrounded in model JSON.
- LOCK.sha256 fixes the protocol, executable definitions, source files, coefficients and thresholds. SHA256SUMS covers the delivered archive contents other than the checksum file itself. verification.txt records the checks.
- independent_design.py contains an explicit next-stage entry point for each block in seeds.json. It verifies the lock and refuses to overwrite an earlier block. decision.py reads the completed blocks to implement the paired decision criteria. It does not generate paths. Neither is an independent result.

When interpreting the warning, distinguish **selection of cases** from **improved financing outcomes**. The study holds behavior fixed when scoring. It does not determine the effect of changing behavior in response to an alert.
