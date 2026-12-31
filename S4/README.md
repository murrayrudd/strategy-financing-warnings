# Independent tests of Strategy financing warnings

Paper 1 · Step 4 · Corporate information cutoff 2026-12-16 at 16:00 New York time

## Entry points

Read Strategy-Independent-Tests-v01.pdf for the evidence and the limits on interpretation. Open Strategy-Test-Explorer-v01.html in a browser for all 36 paired comparisons and a cost sensitivity selector. Both work offline. The results concern simulated markets and do not assign a live credit or trading signal.

**Report the results as a corrected repeat on the original 10,500 markets.** The first run completed 17 of the 18 prespecified blocks. An order rounded past a physical limit and a subsequent zero denominator required documented corrections. See defect_log.md, inventory.patch and zero.patch. The corrections changed no fitted model, seed, threshold, objective, observation calendar or review cost. They preserved all original inputs and paths. The original source remains in frozen/. The signed effect in the primary comparison is dated cash minus pooled cash. A negative value favors the dated rule.

## Read the evidence

All summary tables are CSV files under summary/. Column names match the code, with basic for pooled, uses for dated cash and access for the extended public score. Pay means an uncovered required payment. Sale covers all modeled gross BTC sales, including voluntary uses. Each row labeled with delay 0 uses the ordinary reporting schedule. The two other delays are additional calendar days. The three independent replications use equal weights.

| File | Interpretation |
|---|---|
| decision_grid.csv | Loss differences, upper and lower paired intervals, support, workload and exclusion checks for all 36 cells. Status records the paired test. Apply the separate policy exclusion and naive-rule checks before making a general claim. |
| performance.csv, lead_times.csv | Episode recall, alert precision, review workloads, weekly signal metrics and lead distributions. Opening leads use the usual reporting schedule. Median and quartiles pool individual timely openings within each family. |
| replicates.csv, comparisons.csv | Separate estimates and uncertainty for registered replications, alternative workload conventions, minimum notice, and bounds on sales loss where a stop interrupts the sales window. Read cash_vs_basic first. |
| financial.csv, stop_dates.csv, payment_causes.csv | Shares issued, BTC sold, distributions omitted and reasons for stopped payments. Financial outcomes are cumulative through the earlier of a stop and the stated date. Stop codes 0, 1, 2 and 3 denote no stop, interest, required outflow and principal. |
| policies.csv, omissions.csv, exclusion_intervals.csv | Outcomes by policy and results after omitting one policy. The extra bootstrap intervals for selected omissions are descriptive. |
| costs.csv, tuned_frontier.csv | Fixed thresholds under alternative cost assumptions and the separate cost-specific thresholds chosen during development. |
| benchmarks.csv, secondary_contrasts.csv | Additional-information comparisons and fixed rules. The added disclosures use the extended public model as their common starting point. No secondary rule replaced either primary score. |
| prim_boxes.csv, prim_stability.csv | Box membership and precision after removing cases already covered by earlier boxes. Stability measures the whole box union across the five existing refits. A tuned score may include fewer boxes. |
| robustness.csv, subsets.csv | Weekly forward labels and completeness by horizon, and subsets based on reported sales and the payment calendar. Thresholds stay fixed. |
| first_put_pairs.csv, matched_issuance.csv | Supplementary matched cases across financing policies. The two settlement branches differ by a banking day except under the governance challenge, which imposes three days on both. Share differences condition on payment under both policies. |
| timing_by_date.csv, first_deadline.csv, payment_timing_replicates.csv, budget_by_date.csv | Supplementary timing diagnostics. Allocate the original charged reviews to the first-put window and the remainder, with no extra slots or changes to the rules. No renewal opened in that first window. Prior cap use cannot establish that an extra review would have succeeded. |
| attempts.csv, attempt_files.csv, changed_fields.csv | Execution history and content digests covering all three attempts. The complete 612 block tables are in final/blocks/ alongside decisions.csv. Earlier identical outputs share those bytes. Earlier differing files are under originals/trial/. Each attempt retains its own logs, exit codes and names. |
| bootstrap_check.csv, quantity_checks.csv, empty_balances.csv, zero_sensitivity.csv | Independent arithmetic audit, capped orders counted once across three release schedules, empty balances and alternative denominators. |

The source definitions, decision criteria, candidate transforms, test sizes and complete registry are in frozen/Strategy-Warning-Protocol-v01.md, frozen/models.py, frozen/decision.py and frozen/seeds.json. The corporate ledger and sources are under frozen/baseline/. Earlier model components and notices are under frozen/prior/. The historical series retained for provenance is attributed there to Coin Metrics under CC BY-NC 4.0. The full development reproduction materials remain in the Step 3 archive.

## Reproduction

The archive includes the original frozen inputs and supporting test fixtures, the inventory-only copy in corrected/ and the final computation in boundary/. All numerical work used Linux and CPython 3.12.16 with the packages in boundary/requirements.txt. No external data calls are required. Run verification from the extracted root. Commands below are for replication.

```sh
python -m pip install -r boundary/requirements.txt
python -B verify.py
(cd boundary && python -B -m unittest -q test_step3)
```

To reproduce the corrected 18 blocks in a new directory, use the commands below. Two workers are the default resource-conscious option. The original batch used five processes. Draws depend on the block registry alone. Each launcher refuses to overwrite an existing run.

```sh
python -B run_final.py reproduction 2
python -B reduce_results.py reproduction/blocks reproduction/summary
python -B audit_comparisons.py reproduction/blocks reproduction/summary
python -B date_check.py reproduction/blocks reproduction/summary
python -B boundary_check.py reproduction/summary
```

The last command reconstructs only the affected market for the additional divisor comparisons. The final two digest tables for the registered test may be compared with final/blocks/decisions.csv and summary/bootstrap_check.csv. Differences in numerical libraries can affect the last decimals. The independent audit uses bootstrap frequency weights and reconstructs the ordinary-schedule contrasts from policy-level losses. It matches all 72 means and interval endpoints to within 0.000001.

For forensic reproduction only, run_blocks.py executes the unmodified frozen source and run_corrected.py uses the first correction. Both are expected to stop at cascade_1 after recording all 18 block statuses. diagnose.py 3 identifies the original assertion. The two prepare scripts document the code transformations and refuse to replace the supplied copies. compare_runs.py checks the retained attempts and writes audit summaries. The optional command node check_viewer.cjs tests 324 selector states in the offline viewer. The viewer itself needs no installation or network connection.

Keep the three attempts distinct. An execution repeat adds no independent markets. Report all challenges separately. A policy that stops earlier also spends less time exposed to further issuance or sales. This test evaluates an analyst's information and does not measure the causal effect of changing company behavior in response to an alert.
