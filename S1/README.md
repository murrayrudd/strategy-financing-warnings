# Strategy financing and spending permissions

Paper 1 • Step 1 • v01 • Information cutoff 2026-12-16 at 16:00 New York time (21:00 UTC)

## Start here

Extract this folder. Open **Review.html** in a browser for the first holder put. All 54 case results are included locally. The page needs no server, network connection or software installation. Follow the links at the bottom for the source register and CSV tables. The accompanying PDF has the research schedule on page 1 and the main assumptions on pages 2–8.

This package closes the corporate financing information set used for Step 1. It contains an independent, dated ledger for eligible cash uses. No previous repository, manuscript or public monitor has been changed. Future price paths, operating policies, management responses, the choice of warning rules and independent tests belong to later stages. No live warning is issued.

## Information and timing

- data/sec.csv records 19 source documents, their EDGAR acceptance times, direct URLs and index URLs. The source ID is a string. For example, 0928 identifies the 2026-09-28 release even though the issuer used an earlier date in its filename. The October 13 and October 29 entries use exhibits and the parent filing times. D15 is the board action on December 15 accepted on December 16. Use the precise timestamps in the index. All times are New York local unless specified.
- Acceptance is the reproducible public-information convention for these SEC records. An earlier announcement through another channel may exist. Results use the information available by the specified cutoff. The model can separately display earlier snapshots from the scoped source set. Reconciliations using later filings are retrospective. Do not backfill these into an earlier warning date.
- data/initial.csv gives the prior weekly balances. data/weekly.csv contains the October 1–4 stub and ten complete weekly periods ending December 13. Sunday period boundaries and settlement footnotes differ across filings. A blank is unassigned or unreported. A zero in a funding allocation means no amount allocated in the stated breakdown. Neither implies a daily sequence. Gross BTC sales are not inferred from rounded holdings.
- The December 13 USD Reserve and USD Cash are management designations. Never add them a second time to the underlying cash and investments. The weekly disclosures can include unsettled trades. December 14–16 activity is unobserved except for scheduled claims. Illustrative balances are conditional on settled access to each designated pool and no other flows. Reported and calculated amounts are distinct.
- data/authority.csv records changes to the framework. Observation dates indicate balances to which the issuer applied a change. The source time controls access by the analyst. The November authorization is already reflected in closing balances. The model assumes no residual authority for a new transfer. It also provides no automatic credit for BTC reserve building after the last explicit statement of unused capacity.
- data/rules.csv summarizes the permitted uses in this reading of the policy. The company can revise its policies. General-purpose access for debt principal and operating payments is an assumption. The model does not establish a legal opinion or verify bank balances. Corporate authority, market access, legal distribution capacity, actual settlement and payment priority are separate.
- data/market.csv gives the closing context and ECB conversion factor. The BTC observation uses the close of the 20:00 UTC hourly bar as a boundary proxy for 21:00 UTC. It is not a tick or an official fixing. The dynamic URL changes over time. The model does not use that observation to value holdings, predict a price or simulate sales. Market closes are timestamps of observation. Publication lags and historical quotes for the full warning panel are a separate data task. meta/external_checks.csv records company dashboard cross-checks and reference calendars. Undated dashboard numbers have no effect on the frozen amounts.

## What the inputs support

The model preserves corporate source amounts to their reported precision. All fields ending in _m in the financing files are in millions of US dollars. Fields ending in _usd are dollars. Percentages expressed as rates in terms.csv and preferred.csv are fractions. Share and coin quantities are units. The code uses decimal arithmetic. Payment estimates are rounded at the class and record-date level, so they cannot reproduce holder-specific rounding.

| File | Interpretation |
|---|---|
| results/summary.csv | Main observations, conditional estimates and selected assumptions. |
| results/review_asof.csv | Public record at Friday reviews, the fixed Wednesday cutoff and boundary checks one second before selected filings. |
| results/weekly_checks.csv | Difference equals reported less reconstructed. Uses the prior reported balance each time. Blank reserve changes are left open. Cash use on October 11 and the full November transfer are stated sensitivities. |
| results/quarter_boundary.csv | September 28 through October 4 checked as one interval, outside the October flows total. The $142.5 million weekly draw spans two quarters. |
| results/strc_bridge.csv | Reconciliation of the September issued share count and October 25 issuer totals. The settlement explanation for 370,317 shares is inferred. |
| results/november_transfer.csv | Two ways of estimating the internal transfer. The cash calculation assumes no omitted flows and nearest $0.1 million rounding of five figures. The reserve calculation allows two $10 million endpoint precisions and two $0.1 million flows. The overlap is conditional on these assumptions. |
| results/annual_claims.csv | Five preferred classes and six convertible series. The annual proxy follows the company’s preferred and convertible comparison. Other debt interest is additional. |
| results/scheduled_claims.csv | All 159 declared class and record-date rows, including dates before the last treasury update. Historical rows are scaled at the latest trade-based counts for comparison only. No historical amount is deducted twice. |
| results/december_check.csv | Compare the reported December 7–13 draw with $0.23 per STRC share applied to the endpoints of the surrounding trade-count range. Assumes monotonic retirement. |
| results/payment_days.csv and results/ledger.csv | Payment-day totals and event-level balances, from the December 13 opening through February 1. Noon is a bookkeeping convention. No intraday execution is inferred. |
| results/coupon_dates.csv and results/put_clock.csv | Coupons in the forward window at constant principal and the first put deadlines under the indenture and New York Fed calendar. |
| results/funding_cases.csv | Three alternative amounts reserved for other debt × two availability assumptions × three exercise fractions × three authority timings. Results are case comparisons without probabilistic weights. |
| results/example_put_ledger.csv | Complete illustration of a timely transfer for full exercise. It includes the assumptions after the declared period. |

## Accounting and scenario limits

The opening funding cases use the reported pool values. The amount set aside for other loans reduces eligible cash. It does not assert a new loan payment. The $31.1 million Q4 facility limit and the $39.894 million September secured debt total are alternative assumptions, never added. The additional $33.9 million option illustrates the scale of the latest allocation to USD Cash. It is neither an estimate nor an upper bound on transactions awaiting settlement. All cases omit other net cash flows, conversions and discretionary transactions.

The reserve pays current preferred distributions and note interest above a fixed minimum proxy. Below that margin, the engine tries eligible cash. It treats individual BTC sale receipts as restricted by purpose and verifies gross capacity, fees, net proceeds and settlement. A sale for principal requires explicit authority. Covered replenishment is limited to past covered draws still outstanding. The implementation assumes a committed restoration reduces the available credit when ordered. Any direct sale for an upcoming payment requires the caller to provide the amount already established as eligible. Separate issuance limits and placement limits both bind.

After January record dates, daily preferred payments are approximated by dividing one-twelfth of the annual amount by the calendar days in each month and settling the next New York Fed business day. STRE uses quarterly euro dividends translated at unchanged FX. March 31 and June 30 are used for the exercise. The reserve minimum is fixed until the put. The loan and funding cases do not purport to reconstruct future operating accounts or corporate action dates.

The put example assumes no previous retirement and a $1.01 billion maximum. The earlier post-January cash events use 09:00 as a bookkeeping order. The timely example assumes specific board authority at 10:00 and execution at 10:30. The 11:00 deposit cutoff is contractual. The late case stops at the deadline before authority arrives. No recovery is imputed. The ledger records the amount uncovered even when partial funds exist. Preferred interruptions are distinct. The class order for simultaneous claims is an accounting convention. Future work must recompute holdings, dividends, reserve floors, distribution constraints and exercise outcomes dynamically.

## Reproduction

Python 3.12 standard library only. Run from the extracted directory. The first command verifies the untouched archive on systems with sha256sum. The remaining commands rebuild the CSV tables and offline viewer and exercise the accounting tests.

```sh
sha256sum --check SHA256SUMS
python run.py
python -m unittest -v
```

The original inputs have a separate manifest in meta/input_hashes.txt. Later observations belong in a new vintage. Recomputing this release never requests new web data, uses the earlier evaluation paths or starts a warning search. The accompanying PDF describes the research plan. The source documents retain their respective rights.
