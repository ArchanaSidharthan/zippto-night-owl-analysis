# Night is a product. Free delivery is a cost.

**Zippto / Night Owl · Decision memo · 28 September–22 November 2026**

## Decision

Keep the midnight-to-4 AM service open. End the blanket free-delivery offer at the next review and test a paid delivery fee or a minimum basket by city. The experiment bought more night orders, but not enough contribution to pay for that demand. Protect Bengaluru while fixing the economics; put Hyderabad and Gurugram behind a density or pricing gate.

### Three numbers behind the call

1. Night orders are **16.9%** of delivered orders since launch. Night order value is **₹475**, versus **₹575** by day.
2. Night contribution is **–₹21.52 per order** after the full **₹20.61 lakh** launch-window store-night bill. Day contribution is **₹97.17**. Before fixed store cost, nights contribute ₹1,429,287; the 16 enabled stores cost ₹2,060,800 over 56 nights.
3. Free delivery lifted night frequency **14.9%** (0.747 vs 0.650 orders per assigned user), but lowered contribution by **₹19.17 per assigned user** (95% CI **–₹20.50 to –₹17.84**). Night conversion barely moved: +0.35 percentage points (95% CI **–0.43 to +1.14 pp**). The frequency lift faded from **36.6% in week 1** to **approximately zero in week 8**.

## The readout

### Night demand is durable enough to keep testing

Of customers with at least one night order, **85.7%** placed two or more. The randomized offer increased order frequency, with a user-level difference of **+0.0966 night orders per assigned user** (95% CI **+0.0670 to +0.1262**). This is stronger evidence for more trips from night users than for conversion of new assigned users. Night AOV was effectively unchanged: treatment minus control **–₹0.45 per night buyer** (95% CI **–₹6.45 to +₹5.56**). Across all orders, frequency was 4.201 vs 4.071 per assigned user (+0.129; 95% CI +0.064 to +0.195).

The treatment and control groups look comparable before launch. Pre-launch orders per assigned user were **3.408 vs 3.414**; their difference was –0.0065 (95% CI –0.0648 to +0.0517). Pre-launch GMV per assigned user was ₹1,962 vs ₹1,973. Group sizes were 21,098 and 20,902. This supports the randomized comparison, though it does not rule out interference between nearby users or stores.

### The store bill changes the conclusion

Net revenue per order is `22% × (GMV − discount) + delivery fee`. From that, I subtract the rider rate for the order's IST hour, ₹7 packaging, and the night store cost. Every enabled store-night is counted; occupied store-night cost is allocated across that night's orders. No enabled store-night in the measured window was empty. The cost is fixed, so the correct night decision uses the full store bill, not only variable margin.

| City | Night orders | Contribution / night order |
|---|---:|---:|
| Bengaluru | 10,070 | –₹1.77 |
| Mumbai | 8,973 | –₹9.41 |
| Gurugram | 5,239 | –₹50.65 |
| Hyderabad | 5,061 | –₹52.14 |

Bengaluru is close to break-even and is the cleanest place to test a modest fee or basket threshold. Hyderabad has the worst unit economics. This city spread argues for local operating decisions, rather than one national night subsidy.

### Experiment: useful demand, expensive mechanism

| Intent-to-treat outcome | Free delivery (n=21,098) | Control (n=20,902) | Treatment effect |
|---|---:|---:|---:|
| Night conversion | 21.53% | 21.18% | +0.35 pp (95% CI –0.43, +1.14) |
| Night orders / assigned user | 0.747 | 0.650 | +14.9% relative lift; +0.0966 (95% CI +0.0670, +0.1262) |
| All orders / assigned user | 4.201 | 4.071 | +0.129 (95% CI +0.064, +0.195) |
| Night AOV | ₹475.54 | ₹474.54 | –₹0.45 per night buyer (95% CI –₹6.45, +₹5.56) |
| Night contribution / assigned user | –₹24.58 | –₹5.41 | –₹19.17 (95% CI –₹20.50, –₹17.84) |

Intervals use user-level outcomes and a normal 1.96 × standard-error interval for the difference in means. The conversion interval crosses zero; frequency and margin intervals do not. AOV is conditional on being a night buyer, so it is descriptive rather than a clean causal effect: treatment may change who becomes a buyer.

| Launch week | Free night orders / assigned user | Control | Relative lift |
|---|---:|---:|---:|
| 1 | 0.1084 | 0.0794 | 36.6% |
| 2 | 0.1003 | 0.0789 | 27.2% |
| 3 | 0.0954 | 0.0851 | 12.0% |
| 4 | 0.0904 | 0.0790 | 14.4% |
| 5 | 0.0883 | 0.0801 | 10.2% |
| 6 | 0.0917 | 0.0815 | 12.5% |
| 7 | 0.0880 | 0.0819 | 7.5% |
| 8 | 0.0842 | 0.0843 | –0.03% |

The novelty pattern is visible in the treatment-control gap. Week-by-week intervals are not shown, so the final-week convergence is a descriptive signal rather than a standalone significance claim.

## Answer table

All question values use cleaned delivered orders; questions 2–9 and 12 are launch-window only. The query number links to the corresponding statement in [`queries.sql`](queries.sql). Currency is INR.

| # | Answer | Query |
|---:|---|---|
| 1 | **316,981** delivered orders, all 16 weeks | Q1 |
| 2 | **Bengaluru ₹32,123,772; Mumbai ₹29,164,027; Gurugram ₹17,017,373; Hyderabad ₹16,815,853** net GMV, ranked | Q2 |
| 3 | **16.89%** of launch-window delivered orders were night | Q3 |
| 4 | Night AOV **₹475.08**; day AOV **₹575.30** | Q4 |
| 5 | Night on-time **80.31%**; day **66.58%** | Q5 |
| 6 | Night contribution **–₹21.52/order**; day **₹97.17/order** | Q6 |
| 7 | **Hyderabad**, **–₹52.14 per night order** | Q7 |
| 8 | **85.72%** of customers with a night order placed 2+ | Q8 |
| 9 | Night refund rate **2.72%**; day **1.81%** of GMV | Q9 |
| 10 | **3,702** duplicate rows removed | Q10 |
| 11 | **102,224** raw timestamps were UTC-stamped | Q11 |
| 12 | Free delivery **0.747** vs control **0.650** night orders per assigned user; **+14.85%** lift | Q12 |

## Cleaning ledger

| Issue | Before | Fix | After / retained |
|---|---:|---|---:|
| Duplicate order rows | 340,249 raw rows; 3,702 extra `(order_id, status)` rows | Normalize timestamp to IST, then keep one row per order identity and status | 336,547 rows; 3,702 removed |
| City variants | 102,359 rows use a non-canonical spelling | Trim and map Bengaluru/Bangalore/BLR, Mumbai/Bombay, Gurugram/Gurgaon, Hyderabad/Hyd | Four canonical city labels; all 340,249 raw rows mapped |
| UTC and IST mixed | 102,224 `Z` timestamps (legacy POS); 238,025 without `Z` (app) | Treat `Z` as UTC and add 5h30; treat unstamped app timestamps as IST | 340,249 timestamps on IST clock before the 00:00–04:00 split |
| Refunds as negative rows | 10,128 negative `REFUNDED` rows, identified by `-R` suffix | Keep refunds out of delivered-order count; strip `-R`, link absolute refund GMV to base order | 10,005 refund rows retained after duplicate removal; rates use the delivered order's city and time band |
| Test orders | 917 raw test rows | Exclude `is_test=True` after deduplication | 900 excluded; 17 were already removed as duplicate rows |
| Other non-delivered rows | 8,793 cancelled raw rows | Exclude cancellations from delivered analysis | 8,691 retained after dedupe, then excluded |
| Delivered rows | 321,328 raw delivered rows | Deduplicate, remove test orders | 316,981 clean delivered orders |

## Risks and next move

- The 22% goods margin and cost sheet are treated as complete. Unlisted payment, support, spoilage, acquisition, and capacity costs would make the margin less favorable.
- Refunds are linked by the provided `-R` suffix. Reversal timing or partial refunds are not represented separately in this file.
- The experiment window is eight weeks. A promo response that fades by week eight may behave differently after pricing, seasonality, or supply changes.
- Store-level allocation is sensitive to order density. Empty enabled store-nights were zero in this observed window; low-volume nights still carry full fixed cost.

Next: run a city-level pricing test with a persistent control, retain the night service, and require positive fully loaded contribution before extending night-enabled store coverage. Track contribution per assigned user alongside repeat and on-time service; demand alone is not the success metric.

## AI judgment

AI helped draft the cleaning and metric scaffolding and highlighted the timezone join as a decision-critical step. I checked the output against raw row counts, source-system timestamp counts, duplicate keys, negative refund rows, and the cost-sheet arithmetic. One wrong first-pass assumption was that refund `order_id` values matched delivered IDs exactly. They carry an `-R` suffix; the first join returned zero refunds. Checking raw examples exposed the mismatch, and I changed the link to the base order ID before calculating rates and net GMV. The answers above use the corrected join.

## Reproducibility and dashboard

- Open the self-contained [filterable dashboard](dashboard.html) for city, hour band, week, experiment group, and weekly drill-down.
- [`analyze.py`](analyze.py) cleans and calculates the analysis using Python's standard library. Run `python analyze.py` after placing the supplied files in `data/`.
- [`queries.sql`](queries.sql) contains the numbered DuckDB query logic. [`answers.csv`](answers.csv) is the machine-readable answer table. The dashboard is self-contained; rerunning `analyze.py` regenerates its JSON source under `outputs/`.
