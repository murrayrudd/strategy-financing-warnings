# When do the warning rules fail?

**Exploratory check · December 31, 2026**  
These comparisons were added after the author had seen the independent results. The analysis reuses existing markets. It leaves the manuscript’s original code, fitted rules, results, and test criteria intact. Fresh markets would be needed for confirmation.

## What an analyst can learn

The original scenario discovery exercise asks when a payment shortfall or substantial sale is relatively common. A second question is when an analyst would be worse off using the dated cash rule. Even a rule that recognizes most shortfalls can be costly to use if it triggers frequent reviews of payments that clear.

I compared the two original rules in each market, averaging the analyst’s loss across the 12 financing policies at the usual reporting dates. The loss charges for missed events, false alarms, and the time spent on reviews. The results below use the actual number of reviews each rule generated. A negative difference favors dated cash.

| Share of notes presented for repayment at the first put | Markets | Dated cash lower loss | Equal loss | Dated cash higher loss | Mean difference in loss |
| --- | ---: | ---: | ---: | ---: | ---: |
| None | 584 | 298 | 6 | 280 | +0.054 |
| Half | 887 | 491 | 18 | 378 | −0.017 |
| All | 1,529 | 1,475 | 2 | 52 | −1.228 |
| All ordinary markets | 3,000 | 2,264 | 26 | 710 | −0.620 |

The advantage of dated cash in anticipating payment shortfalls was concentrated in markets with full exercise at the first put. The loss difference for these markets ranged from −1.25 to −1.20 across the three replications. With no exercise or half exercise, the sign varied across replications. Combining the no-exercise and half-exercise groups in proportion to their simulated counts gives a difference of +0.011. These are comparisons across subsets of markets. They do not isolate a causal effect of exercise. A holder deciding whether to tender and an analyst monitoring Strategy may know very different things. The analyst lacks advance knowledge of the amount that will be tendered.

### Scenario discovery using relative performance

I used the 400 development audit markets to find combinations of market conditions associated with higher loss under dated cash. Each market contributes one comparison for payments and one for sales. The explanatory variables are the market generator inputs, including the four tender fractions. I exclude the identifier, the development split, and a duplicate of the first fraction. These are retrospective explanations. The analyst never observes future tender decisions or future shocks.

I used EMA Workbench 3.0.0 with a 5% peel, 5% paste parameter, and 5% minimum mass. I selected one group per outcome by maximizing the harmonic mean of coverage and density among groups restricting one to four variables and exceeding the initial incidence. I then applied the [fixed conditions](results/conditions.csv) to the 3,000 ordinary markets.

- For payments, the search identified less than full exercise of the first put along with restrictions on the trend and the two drawdown thresholds governing financing. Dated cash incurred higher loss in 45.7% of markets inside that group and 10.3% outside it. The simpler breakdown by first exercise above examines one component of this result. It was chosen after inspecting the group.
- For Bitcoin sales, the corresponding figures were 23.7% and 22.5%. The market conditions provided little separation. The original policy exclusions are more informative. Removing the annual plan that allows up to 20 sessions for common issuance reversed the sales ranking.

The [market-level results](results/vulnerabilities.csv) also give pairwise regret. In each market, regret is the excess loss over the better of the two rules for that market, after averaging over financing policies. The analyst cannot choose the better rule with hindsight. A difference in loss of one unit equals the assigned cost of one unmatched review.

## How much does the PRIM implementation matter?

The two primary rules are logistic regressions. They do not use PRIM scores as inputs. The secondary comparison fits PRIM to observable weekly information, using a payment shortfall or the sales volume in the subsequent 90 days as the outcome. It is a different exercise from the preceding comparison of losses across markets.

I supplied both implementations with the same 140,000 at-risk observations, public predictors, and outcomes from the 1,200 fitting markets. Threshold selection used the same 400 tuning markets, review budget, and loss function. Scores reflect the highest training event frequency of any matching group. I replayed the alternatives on the same 36,000 cases in the ordinary design under the usual reporting schedule.

| Rule in the files | Search and selection | Shortfalls warned | Sales episodes warned |
| --- | --- | ---: | ---: |
| `prim` | Original custom search with roughly 10% cuts, 2.5% minimum mass, F1 selection | 70.5% | 40.6% |
| `ema10` | Workbench, 10% peel and paste parameters, 2.5% minimum mass, F1 selection | No eligible group | 40.6% |
| `ema05` | Workbench, 5% peel and paste parameters, 5% minimum mass, F1 selection | No eligible group | 40.9% |
| `earlier` | Workbench, 5% parameters and [the earlier study’s density and coverage criteria](https://github.com/murrayrudd/strategy-financing-rdm-v2/blob/main/model/rdm_analyze.py) | No eligible group | 42.4% |

The original procedure uses a 40-quantile grid, excludes undersized groups before ranking cuts, and permits a maximum of four dimensions while searching. It expands a selected group by adding neighboring bins that improve F1. Workbench searches the numeric predictors with its own quantile and expansion procedures. I restricted the selected point on its trajectory to at most four dimensions. Both approaches fit up to three successive groups. The earlier selection rule requires density at least 2.5 percentage points above the sample event rate. It favors coverage among candidates at or above 90% density and otherwise favors density.

For payments, the highest-ranked initial Workbench cut retained [2,367 of 140,000 observations](results/initial_peel.csv), or 1.69%. It selected a financing gap even with no exercise of the put. The retained group fell below both minimum sizes. Workbench stopped at the unrestricted sample. With no eligible group, the tuning procedure selected no reviews. This outcome applies to these inputs, encodings, and settings. It gives no general ranking of PRIM implementations. For sales, the similar episode coverage conceals differences in reviews opened. See the [comparison](results/comparisons.csv) and [replications](results/by_replication.csv).

There is a separate sensitivity to keeping the original score cutoff after refitting. In [one of five grouped refits](../S3/results/deployed_prim_stability.csv), the highest payment group frequency was 46.95%, below the original 52.02% cutoff. It produced no positive weekly assessments in the development audit. Overlap in [membership of all groups](../S3/results/audit_prim_stability.csv) alone would have concealed this. The primary comparison uses neither of these PRIM cutoffs.

## Replicate the checks

Use Python 3.12 in a separate environment. From the repository root, run these commands with a new output directory. The first line restores and checks the original archive. The vulnerability analysis uses the original market summaries and can run without the weekly panel. The second exercise regenerates the weekly panel and needs several GB of temporary storage. The script checks the selected custom rules and cutoffs against the development archive and the replay against the archived simulation totals.

```sh
python -B verify.py
python -m pip install -r requirements.txt ema-workbench==3.0.0
python -B sensitivity/vulnerabilities.py new_checks
python -B S3/generate.py new_panel --report new_checks/panel_reports
python -B sensitivity/fit.py new_panel new_checks pay
python -B sensitivity/fit.py new_panel new_checks sale
python -B sensitivity/evaluate_rules.py new_checks
```

The full development generator includes four diagnostic policies. The fitting code loads only the twelve original policies. The fitting script can also use a panel restricted to these twelve. The audit of the initial cut uses version-specific Workbench functions. The exercise retains the original release schedule, the cost of a missed event at five false alarms, the three-review limit, and the training, tuning, and audit allocations. No new information after the study cutoff enters the simulation.

## Methodological sources

- Lempert RJ. 2019. [Robust decision making (RDM)](https://doi.org/10.1007/978-3-030-05252-2_2).
- Bryant BP, Lempert RJ. 2010. [Thinking inside the box](https://doi.org/10.1016/j.techfore.2009.08.002).
- Kwakkel JH, Jaxa-Rozen M. 2016. [Improving scenario discovery for handling heterogeneous uncertainties and multinomial classified outcomes](https://doi.org/10.1016/j.envsoft.2015.11.020).
- Kwakkel JH. 2017. [The Exploratory Modeling Workbench](https://doi.org/10.1016/j.envsoft.2017.06.054).
