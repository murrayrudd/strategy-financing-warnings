# Strategy financing under stress

## Independent simulation protocol · v01 · 2026-12-16

**Status** — Internal specification fixed after development and before generation of the independent paths. The replication archive contains the executable definitions, fitted scores, cutoffs and hashes. This is a local commitment. There is no external registration or time stamp. The development comparisons influenced this protocol and cannot confirm it.

**Decision** — Should an analyst open a 90-day review? Test two distinct objectives on unchanged financing paths. The sales test retains the original research question. The payment test has equal standing for inference. Record every result for both, including losses and insufficient support. Neither score triggers a transaction, changes the issuer's financing rule or assigns a public risk color.

### 1. Information and sampling

The corporate information cutoff is 2026-12-16 at 16:00 New York time. The ledger, contractual calendar, observed securities, estimates and reconciliations in baseline/ are fixed. No additional filings enter the opening. The last reported balance and the adjusted opening differ for the payments already bridged. The model treats the estimated opening balance as given.

Development used 2,000 new parent futures (seed 31626041) allocated by permutation (31626042) to 1,200 for fitting, 400 for threshold selection and 400 for internal comparison. Each parent carries a market history, financing capacity, shocks and four tender draws shared by all its policy variants. Each tender draw takes 0%, 50% or 100% with design weights 0.20, 0.30 and 0.50. The full market distribution and dependence assumptions are in design.py. No random row splits. Additional accounting diagnostics carry zero fitting weight. Seven policies on 1,500 previous training paths check continuity only. Previously examined holdout and challenge paths have no independent status.

Reviews occur on the opening date and each Friday through 2028-09-08, at 16:00 New York time. Market context uses the current simulated Bitcoin price and the most recent open-session security quote. A Sunday reporting period becomes observable the following New York banking morning. Sensitivities add 7 or 14 calendar days to the scheduled Monday and roll to the next banking day. The opening report remains available. A published exercise amount can affect later public budgets. Future exercise, actual placements, future market limits, branch identity, realized outcomes, internal approvals and unreleased balances are excluded. The reporting convention is an assumption. It may be more informative than subsequent real disclosures.

Allow complete 90-day follow-up to 2028-12-07. The longer horizons use only complete windows. End exposure on the first payment stop. Keep earlier observations, the stop and all transactions before it. Overlapping Fridays and financing variants are dependent.

### 2. Outcomes and notice

| Measure | Fixed definition |
|---|---|
| Weekly sale | Gross BTC sold strictly after the review through day 90 reaches 1% of BTC last publicly reported by the review. Freeze that denominator for the window. Count all modeled uses, including voluntary repurchases. |
| Weekly payment | First modeled inability to pay principal, interest or a required operating amount by its due time during the same forward window. Omitted preferred payments are tracked separately. A stop does not establish a legal default. |
| Sale episode | Independently date the first day trailing sales reach 1% of holdings reported at the start of that trailing 90-day window, using the opening for a shorter initial history. Require 90 consecutive days below threshold before rearming. One episode can span many weekly signals. |
| Payment episode | The first payment stop per case. At most one. Retain the reason and any earlier sale episode. |
| Timely alert | Open 7 through 90 calendar days before a distinct event. Record notice of 1–6 days as late and count the event as missed. Record the lead distribution, 1- and 30-day alternatives and opening before the first sale contributing to an episode. |

The weekly sale definition excludes all prior sales. An episode alert can precede the threshold while sales are already underway. The two measures have different denominators. The 1% convention is not a legal materiality rule. Lag sensitivities recompute the reported denominator as well as the features. The fixed 8,535 BTC definition isolates drift in the holdings denominator.

For each objective, open on the first eligible positive review. Hold through day 90 regardless of score. After expiry the next positive review may reopen. Charge a renewal if the first eligible post-expiry review is positive and the preceding review was positive. Limit openings to three per case per objective, including renewals. Match in chronological order at most once. Keep early events even when seven days of notice are impossible. A stop without a prior large sale is a competing outcome. Never impute sales beyond it.

### 3. Competing rules fixed for the independent test

The primary contrast is **dated cash minus pooled cash** (uses minus basic) for each endpoint. A negative difference favors the dated rule. Both use L2 logistic regression with C = 0.10, the same standardization method, one fit per endpoint, all at-risk fitting rows and the frozen parameters in results/models.json. Scores rank simulation cases. They are not calibrated probabilities of company behavior. Fit transformations and variable lists are in models.py. Compare the unrounded float32 score to the stored cutoff using greater than or equal.

| Candidate | Sale cutoff | Payment cutoff |
|---|---:|---:|
| Pooled benchmark · basic | 0.2737148702144623 | 0.2864711880683899 |
| Dated cash · uses | 0.23509635031223297 | 0.3356224000453949 |
| Extended public · access | 0.24057729542255402 | 0.40001919865608215 |

The pooled benchmark combines price history, duration below $35,000, scheduled puts, upcoming face value, the annual planning calendar, 7- and 28-day sales, pooled cash, financing proceeds, runway and the pooled deficit. It won the simple-model tuning comparison. Dated cash adds the separate accounts, the reserve floor and spendable excess, first deficit date, required net issuance per settling session, debt and service gaps under different exercise assumptions, longer-horizon gaps and a coin equivalent.

The budget gives a principal claim no access to the reserve under existing permissions. It counts each eligible dollar once. For cumulative principal P, eligible service S, reserve excess E and general cash A, the pre-financing shortfall at date t is max(0, P(t) + max(0, S(t) − E) − A). Use the maximum across due dates. Test 0%, 50% and full exercise, fixing observed past tenders. Service uses the public STRC share proxy and a 12% annual continuation assumption. Public projections omit private pending amounts and later permissions. The analyst's budget approximates service and the calendar. The transaction engine revalues the floor and processes actual scheduled receipts and payments separately.

The extended public model adds placement pace scenarios, late settlement risk, MSTR and STRC quotes, recent share flows, repurchases and report age. It won the original development tuning comparison. Its performance deteriorated with delayed releases. We designated dated cash for independent testing after that check. Preserve the original selection in results/operating.json. The primary.py comparisons govern the decision. Tables labeled selected in evaluate.py retain the original tuning contest.

Fixed secondary comparisons include the 30-day consecutive and 270-day cumulative low-price proxies, a put within 90 days, any reported sale in 28 days, a positive hard gap, separate price and calendar scores, PRIM, never opening, opening at each opportunity up to the cap, and continuous review without the three-opening cap. These rules apply to new rolling outcomes. They do not evaluate the operating website.

Patient Rule Induction Method (PRIM) discovery uses only public fields, up to 140,000 fitting rows, a 40-quantile grid, roughly 10% peels, up to four dimensions, pasting, minimum 2.5% initial mass and up to three successive boxes. F1 guides box selection. The score is the highest training density of any matching box. Use the frozen calibration cutoffs. Report each box, concentration, coverage, member parents and membership stability across five grouped refits. Do not replace a failing rule with a more attractive box.

Test additional information separately by adding just one observed-at-release field to the extended public benchmark. The fields are settled funds earmarked for principal, permission to sell BTC for principal, the active dollar target and contracted pending share proceeds. Compare with an internal-information score that also sees the current state. Keep these results secondary. A lower bound on classification errors among identical measured histories is distinct from the realized benefit of any fitted rule.

### 4. Loss, workload and uncertainty

For each policy path and objective, use

**Loss = unmatched openings + 5 × missed events + 0.10 × all openings + 0.15 × renewals.**

A late match costs a miss and review time, without a second unmatched-opening penalty. Charge an unmatched sales opening in the main convention even if a payment stop intervenes. Subtract these ambiguous penalties for a lower convention, and report the contrast with the two conventions assigned in opposite directions. Preserve counts of each outcome. These are analyst preference weights, not monetary estimates.

The tuning ceiling was 1.50 mean openings per case and objective. The cap of three remains binding. Thresholds minimize tuning loss over the saved score grid subject to that ceiling, breaking ties by fewer openings, model name and higher threshold. Do not reselect after seeing test outcomes. Report actual workload and all ceiling breaches. Vary missed-event costs over 1, 2, 3, 4, 5, 7.5, 10, 15 and 20. Distinguish fixed thresholds from the secondary tuning-only frontier.

For an equal-workload comparison, thin the more active strategy at the whole-case level with outcome-independent probability so its expected openings equal the smaller mean. The alternative is never opening in that case. Evaluate the mixture algebraically and recompute the share within each resample. This comparison standardizes workload in expectation. It is not an operating instruction. Also report the separately frozen two-threshold mixture selected on tuning data.

Within a replicate, weight policies equally within parent and parents equally. Use paired differences, keeping all dates, policies and lag versions together. Resample parents 2,000 times with replacement. Across the three independent replicates, average the three estimates with equal weights and average the corresponding independent bootstrap draws. Report the 2.5th and 97.5th percentiles, the three individual estimates, counts and leave-one-policy-out estimates. Intervals quantify simulation variation conditional on a design and the fitted rules. They exclude model uncertainty and selection uncertainty.

### 5. Frozen test blocks

| Family index and name | Parents per replicate | Intervention |
|---|---:|---|
| 0 · ordinary | 1,000 | Fresh draws from the development generator and all 12 financing rules. |
| 1 · cascade | 500 | Additional 50–80% drop over 2–10 days, slow recovery and 150 days without placements after the drop. |
| 2 · dislocated | 500 | A rapid decline reverses within 28 days. The common channel stays closed 150 days and the preferred channel is separately impaired. |
| 3 · governance | 500 | Decouple capacity from drawdown, add two banking days to conditional approvals, impose at least three days to settlement, and raise STRC service to 16% from February 2027 while the public projection stays at 12%. |
| 4 · regime | 500 | Held-out switching price process with jumps, different equity response and changed financing dependence. |
| 5 · contingent | 500 | Held-out financing policy alone. Begin within 180 days after at least five weak sessions in the last 20 or when 42 days remain. Use both issuance channels and delayed sale authority. |

Run three separate replicates per family. This gives **10,500 new parents in 18 blocks**. The first five families cross all 12 policies. The last family uses one held-out policy. Additional reporting delays reuse each case. Only 10,500 parents count as independent draws. For family index i and replicate j = 1, 2, 3, use 82341000 + 100i + j for market generation, 91321000 + 100i + j for ancillary draws and 62481000 + 100i + j for resampling. seeds.json lists every block. Do not generate replacements, increase sample sizes, exclude difficult draws or pool families after inspection.

### 6. Rules for interpretation

1. Require at least 100 distinct parents with events and 100 distinct parents alerted by each main rule in every replicate. Otherwise classify the family and endpoint as insufficient. Report denominators, intervals and failure reasons.
2. For an ordinary-design advantage, require negative mean loss differences in all three ordinary replicates under both actual and equal workloads. Require both pooled upper 97.5th percentiles below zero. This uses a one-sided 2.5% cutoff for each of two prespecified endpoints. The additional conditions must all hold. The bootstrap is an approximate simulation diagnostic.
3. A practical recommendation additionally requires improvement over never opening and both continuous-review comparisons in every ordinary replicate. Report breaches of the tuning ceiling separately. Do not claim a fixed workload when it is exceeded.
4. For a broad claim require the same advantage and support in every challenge family, under both additional reporting delays, and no reversal after removing any single policy wherever multiple policies apply. Verify ordinary and challenge comparisons against naive rules at the usual reporting schedule. Report family-specific failures without compensating for them by pooling. The executable decision table records the paired tests, workload, naive comparisons and exclusion checks separately.
5. Report the fraction of sale episodes warned before any contributing sale, the fraction of target volume still to sell, the true and false openings, late matches, weekly warning precision and recall, competing stops and lead distributions. Test 0.5%, 2%, 5%, a fixed 8,535 BTC and 180- and 365-day windows without fitting new rules. Report financial outcomes by branch, including common shares issued, gross BTC sold, preferred omissions and reasons for uncovered payments. A comparison of warnings alone cannot establish the benefit of intervention.
6. Preserve all outputs, including unfavorable findings. Log defects before any correction, retain v01, and distinguish a corrected rerun from untouched evidence. Any fitted replacement requires new independent blocks. Subsequent company observations remain a separate prospective test. No current forecast, legal conclusion or trading signal follows from the simulation.

The replication archive contains LOCK.sha256 for the frozen specification, code, inputs, coefficients and cutoffs, plus SHA256SUMS for the complete package. The signed direction is always dated minus pooled in the principal comparison.
