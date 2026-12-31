# Step 4 implementation record

## First run · 2026-12-16 Vancouver time · before correction

Frozen SHA-256 92764083bb55b514854b8c8662af0cc98eec8671bc6d88e715f10439904e21a3. The executable from Step 3 was checked against the lock and the Step 3 archive and passed all 28 preflight checks. The original registered experiment ran as an 18-block batch with isolated files per block.

The first cascade replicate raised the sold inventory assertion at frozen/engine.py line 415 while simulating the gradual prefunding rule with Bitcoin sale authority. The market and rule must be retained. The suspected cause is reverse conversion from net cents to gross cents at an exact inventory limit. Diagnose on the same registered block. Preserve the original lock, source, logs and first-run outputs. Do not change the seed registry, the schedule, tested outcomes, warning rules, loss, sample sizes, cutoffs or decision criteria. Any corrected computation must be labeled and checked against the original. No fitted model or score is to be changed.

The original sample is a single test. A repeat with an implementation correction supplies no additional independent observations.

## Diagnosis and correction specified before the repeat

Seventeen registered blocks completed. Only cascade_1 stopped. The original stack inspection in diagnose.py located parent 452 on simulated 2028-06-02 under the paced policy. Bitcoin was $1,382.794887 per coin. Rounding the gross proceeds to cents then dividing by the exact price produced 50,465.2403800878 BTC. That exceeded the available balance by 0.000002404675 BTC, corresponding to 0.332517 cents. The assertion caught the discrepancy. No replacement paths will be drawn.

For every order, cap the delivered Bitcoin quantity at the lesser of 100,000 BTC and remaining holdings after converting rounded gross cents. Check that the capped delivery gives the same gross proceeds at cent precision. Keep the original receipt, fee, settlement and inventory checks. Log every clipped delivery. Apply this single change in a separate copy of the engine and register its own hash. Run all 18 original blocks using the original seeds, including every originally completed block. Compare every available prior table with the corrected output. Any repeatable changes will be identified. The corrected results must retain their corrected status even if no comparison changes.

## Boundary at zero holdings · logged after the first correction and before the next repeat

The inventory-only patch d3940a99bcc3a10fee3ada2e23a3034135065b7687aadcfe68ff3b9c4d0cb0ce made the quantity physically feasible. The same parent in cascade_1 exhausted the entire inventory. The original ratios of sales and funding gaps to holdings then failed the finite-feature check in generate.py. The balance is genuinely zero. The path remains alive. A zero threshold would also spuriously classify zero sales as a hit.

For the final run, retain the actual disclosed quantity, including zero. Use one satoshi as the denominator for the three public ratios only when reported holdings are zero. Preserve all positive denominators and all observation dates. A percentage sales event requires a positive base. If the base is zero there is no inventory for a new sale and the issuer cannot acquire coins in this experiment. Retain the review, all prior valid episodes and all payment outcomes. Count and report affected reviews and check the frozen scores on the affected market under alternative finite encodings. Keep the first two attempts. Use the identical registry and compare every completed file again. No outcome criterion, timing, weight, fitted value or operating threshold is selected anew.

## Final audit · original draws only

Final SHA-256 b154dc15eb0445d9c92123178441f5ddf6559253c7df29d06dc6ffbabfaa842f. The original lock still validates independently. Only engine.py and panel.py changed in the final lock. All 18 blocks completed. All 28 development checks passed on the corrected code.

The two delivery limits together clipped 344 orders by less than half a cent each. The largest adjustment equaled 0.45616 cents. Reporting-delay copies of the same order are counted once. Exactly one policy and market had zero reported holdings at a scheduled review. The affected record counts were 14, 13 and 12 at the three reporting schedules. One BTC as the ratio divisor changed no flags. Substituting the last positive reported balance changed one raw dated-sales flag and 15 extended-model sales flags across all schedules. No alternative changed an opening or the loss. See summary/zero_sensitivity.csv.

Of 577 outputs available from the first run, 545 match final bytes. All 577 from the inventory-only repeat match final bytes. In the 17 comparable blocks, all primary losses, alert counts, distinct events, paired estimates and their intervals agree across attempts. At usual reporting the final calculation removed one positive weekly window apiece from ordinary_2 and cascade_3. Some scores, auxiliary labels and secondary statistics changed. The payment threshold-mixture comparison in ordinary_2 changed by about 0.0000054 loss units. The complete changes appear in summary/changed_fields.csv. The original logs are retained. Contents identical across attempts share a single copy in the archive and have separate digest records. No block was replaced or excluded. These results are a corrected repeat of one registered test, with 10,500 independent markets in total.
