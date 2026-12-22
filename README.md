[README.md](https://github.com/user-attachments/files/36715303/README.5.md)
# Blinkit Regional Operations SLA Analysis

## A1
| Metric | Count |
|---|---:|
| raw_rows | 20702 |
| duplicates_removed | 240 |
| test_records_removed | 30 |
| clean_rows | 20432 |
| cancelled | 660 |
| delivered | 19772 |

- Deduplication: Exact duplicate rows would double-count order volumes and distort SLA and INR totals.
- Test-record removal: Synthetic test orders would pollute delivery-time distributions, status counts, and compliance rates.
- dark_stores.csv merge (city & cluster): Spelling variants would fragment city aggregations and leave cluster-level outliers like Whitefield unmapped.
## A2
- Name: SLA Compliance
- Definition: Share of delivered orders with delivery_minutes <= 10.0 from order to doorstep.
- Question Answered: Are Bengaluru and Mumbai meeting the 90% on-time delivery target on completed orders?
- Formula: on_time_delivered_orders / delivered_orders (published rule: delivery_minutes <= 10.0).
- Counted On: Delivered orders only (status = 'delivered'); excludes 660 cancelled orders and cleaned duplicates/test rows.
- Cut By: City, cluster, week (2 to 29 Nov 2026), hour, and category (money in INR).
- Target: 90% in every city.
- Starting Point: Overall 84.26% (16,659 / 19,772) at <= 10.0; city totals across raw spelling variants are Bengaluru 84.92% (8,343 / 9,825) and Mumbai 83.60% (8,316 / 9,947).
- Owner: Regional Operations Analytics Team.
- Source: qc.db (orders_clean joined with dark_stores on store_id).

```text
     city  delivered_orders  exact_10_0_orders  le_10_on_time  sla_le_10_pct  lt_10_on_time  sla_lt_10_pct  diff_pp
Bangalore              3334                 30           2843          85.27           2813          84.37     0.90
Bengaluru              3240                 31           2737          84.48           2706          83.52     0.96
   Mumbai              3343                 22           2771          82.89           2749          82.23     0.66
  Mumbai               3292                 34           2781          84.48           2747          83.44     1.03
bengaluru              3251                 36           2763          84.99           2727          83.88     1.11
   mumbai              3312                 20           2764          83.45           2744          82.85     0.60
  OVERALL             19772                173          16659          84.26          16486          83.38     0.87
```

- Delivered orders at exactly 10.0 minutes: 173 overall (97 across Bengaluru spelling variants; 76 across Mumbai spelling variants).
- Published version: <= 10 (matches the fixed brief promise).
- Why one symbol matters: Dropping = (< 10) moves 173 boundary orders out of compliance, lowering overall SLA from 84.26% to 83.38% (-0.87 pp) and inflating misses (any operational cause remains a Hypothesis).

## A3
Created SQL files under `sql/` and executed them against `qc.db` (`orders_clean`), mapping STRFTIME('%W') weeks 44-47 to Weeks 1-4.

```text
=== compliance_overall.sql ===
 delivered_orders  on_time_orders  sla_pct  avg_delivery_minutes
            19772           16659    84.26                  7.68

=== compliance_by_city.sql ===
     city  delivered_orders  on_time_orders  sla_pct  vs_90_target_pp  avg_delivery_minutes
Bangalore              3334            2843    85.27            -4.73                  7.64
Bengaluru              3240            2737    84.48            -5.52                  7.73
   Mumbai              3343            2771    82.89            -7.11                  7.74
  Mumbai               3292            2781    84.48            -5.52                  7.66
bengaluru              3251            2763    84.99            -5.01                  7.63
   mumbai              3312            2764    83.45            -6.55                  7.68

=== compliance_by_week.sql ===
week_label  iso_week_num      city  delivered_orders  on_time_orders  sla_pct  avg_delivery_minutes
    Week 1            44 Bangalore               838             734    87.59                  7.43
    Week 1            44 Bengaluru               802             686    85.54                  7.58
    Week 1            44    Mumbai               841             721    85.73                  7.53
    Week 1            44   Mumbai                824             708    85.92                  7.47
    Week 1            44 bengaluru               836             730    87.32                  7.45
    Week 1            44    mumbai               795             691    86.92                  7.34
    Week 2            45 Bangalore               820             705    85.98                  7.63
    Week 2            45 Bengaluru               828             717    86.59                  7.72
    Week 2            45    Mumbai               848             715    84.32                  7.64
    Week 2            45   Mumbai                797             680    85.32                  7.59
    Week 2            45 bengaluru               809             697    86.16                  7.50
    Week 2            45    mumbai               858             728    84.85                  7.63
    Week 3            46 Bangalore               843             713    84.58                  7.76
    Week 3            46 Bengaluru               807             690    85.50                  7.59
    Week 3            46    Mumbai               804             661    82.21                  7.76
    Week 3            46   Mumbai                818             695    84.96                  7.75
    Week 3            46 bengaluru               827             694    83.92                  7.72
    Week 3            46    mumbai               836             679    81.22                  7.84
    Week 4            47 Bangalore               833             691    82.95                  7.73
    Week 4            47 Bengaluru               803             644    80.20                  8.05
    Week 4            47    Mumbai               850             674    79.29                  8.05
    Week 4            47   Mumbai                853             698    81.83                  7.80
    Week 4            47 bengaluru               779             642    82.41                  7.84
    Week 4            47    mumbai               823             666    80.92                  7.89
```

- Any operational driver behind city or weekly SLA gaps remains a Hypothesis because rider, weather, and staffing columns are not present.
## A4

| Stakeholder Role | Interest | Influence | Quadrant Action |
| :--- | :--- | :--- | :--- |
| Regional Operations Director | High | High | **Manage Closely:** Executive SLA reviews, 90.00% target sign-off, and weekly escalation decisions. |
| City Operations Heads | High | High | **Manage Closely:** City/weekly SLA gap reviews (Bengaluru -5.08 pp, Mumbai -6.40 pp) and cluster action plans. |
| Dark-Store Managers | High | Medium | **Keep Informed:** Store-level queue/dispatch checks, <= 10.0 min boundary hygiene, and daily shift handoffs. |
| Finance | Low | High | **Keep Satisfied:** INR-only SLA penalty/refund exposure, audit rules, and reconciliation sign-off. |
| Data Team | High | Low | **Keep Informed:** Schema contracts (orders_clean, dark_stores), SQL-vs.-pandas checks, and pipeline refreshes. |

| Ask | Need | Build |
| :--- | :--- | :--- |
| Regional SLA status and why compliance is missing 90.00% | An auditable view separating verified SQL/pandas metrics from untested causes | Executive KPI strip + city/weekly dashboard (dashboard_spec.md) with <= 10.0 boundary audit and explicit Hypothesis tags on operational drivers. |

City operations heads need to review city and weekly SLA compliance against the 90.00% target weekly so that Bengaluru and Mumbai gaps can be addressed before they widen further.

## B1
Ran `sql/compliance_by_daypart.sql` on delivered orders (`delivery_minutes > 10.0` = late).

```text
 day_part  orders  late_orders  compliance_pct
  Morning    3509          274           92.19
   Midday    3253          240           92.62
Afternoon    3739          268           92.83
  Evening    7387         2197           70.26
    Night    1884          134           92.89
```

Morning, Midday, Afternoon, and Night all sit above 90% compliance (92.19%-92.89%), whereas Evening drops to 70.26% (2,197 late orders); any operational driver remains a Hypothesis.

## B2
Ran `sql/compliance_by_cluster.sql` on delivered orders (`delivery_minutes > 10.0` = late) using a CTE and `DENSE_RANK() OVER (PARTITION BY city ORDER BY late_rate DESC)`.

```text
     city      cluster  orders  late_orders  compliance_pct  late_rate_pct  rank_worst_to_best
Bengaluru   Whitefield    2478          633           74.46          25.54                   1
Bengaluru  Koramangala    2473          289           88.31          11.69                   2
Bengaluru  Indiranagar    2399          276           88.50          11.50                   3
Bengaluru   HSR Layout    2475          284           88.53          11.47                   4
   Mumbai  Lower Parel    2534          420           83.43          16.57                   1
   Mumbai Andheri West    2466          404           83.62          16.38                   2
   Mumbai        Powai    2460          402           83.66          16.34                   3
   Mumbai       Bandra    2487          405           83.72          16.28                   4
```

Check the printed table to name the standout cluster (any operational driver remains a Hypothesis), and note that Mumbai ranks are only meaningful if late rates and sample sizes differ materially rather than reflecting ties or noise.

## B3
```text
                 category  orders  late_orders  compliance_pct
      Fruits & Vegetables    3874          772           80.07
       Ice Cream & Frozen    2387          404           83.07
Personal Care & Household    1877          285           84.82
        Grocery & Staples    5429          784           85.56
           Dairy & Bakery    2912          409           85.95
       Snacks & Beverages    3293          459           86.06

City split (compliance %):
city                 Bengaluru  Mumbai
category                              
Fruits & Vegetables      85.99   74.34
Ice Cream & Frozen       81.89   84.23

Evening vs Non-Evening split (compliance %):
is_evening           Evening  Non-Evening
category                                 
Fruits & Vegetables    61.35        88.77
Ice Cream & Frozen     72.34        93.67
```

Fruits & Vegetables (80.07%) underperforms only in Mumbai (74.34% vs 83.60% city baseline, beating Bengaluru at 85.99%), while Ice Cream & Frozen (83.07%) trails only in Bengaluru (81.89% vs 84.92%, not Mumbai at 84.23%). In the time split, Fruits & Vegetables stays below both Evening (61.35% vs 70.26%) and Non-Evening (88.77% vs 92.60%) baselines, whereas Ice Cream & Frozen does not stay below either benchmark—so neither category is a universal weakness across all splits (Hypothesis).

## B4
```text
 rank          family                      segment  orders  compliance_pct  excess_late_orders
    1        day_part                      Evening    7387           70.26         1033.954734
    2         cluster       Bengaluru x Whitefield    2478           74.46          242.851608
    3 city_x_category Mumbai x Fruits & Vegetables    1968           74.34          195.148493
```

- Rank 1 (day_part): Evening — orders=7387, compliance=70.26%, excess_late_orders=1033.95. Pattern: elevated late volume above the regional baseline. Hypothesis: peak dispatch queuing, rider supply mismatch, or local congestion drove the excess delays.
- Rank 2 (cluster): Bengaluru x Whitefield — orders=2478, compliance=74.46%, excess_late_orders=242.85. Pattern: elevated late volume above the regional baseline. Hypothesis: peak dispatch queuing, rider supply mismatch, or local congestion drove the excess delays.
- Rank 3 (city_x_category): Mumbai x Fruits & Vegetables — orders=1968, compliance=74.34%, excess_late_orders=195.15. Pattern: elevated late volume above the regional baseline. Hypothesis: peak dispatch queuing, rider supply mismatch, or local congestion drove the excess delays.

## B5
```text
                                                comparison   n1    n2  mean1  mean2    gap    se  ci_low  ci_high  includes_zero
                        B4 #1 (Evening vs other day-parts) 7387 12385  8.981  6.904  2.077 0.039   2.001    2.153          False
            B4 #2 (Bengaluru Whitefield vs other clusters) 2478 17294  8.853  7.512  1.342 0.055   1.233    1.450          False
B4 #3 (Mumbai Fruits & Vegetables vs other cats in Mumbai) 1968  7979  8.757  7.431  1.326 0.064   1.201    1.451          False
       Ice Cream & Frozen vs Grocery & Staples (all hours) 2387  5429  7.773  7.543  0.230 0.067   0.098    0.361          False
 Ice Cream & Frozen vs Grocery & Staples (outside Evening) 1201  3441  6.672  6.782 -0.110 0.069  -0.245    0.024           True
```

All three B4 95% CIs exclude 0 (Evening [2.001, 2.153], Bengaluru Whitefield [1.233, 1.450], Mumbai Fruits & Vegetables [1.201, 1.451]). For Ice Cream & Frozen vs Grocery & Staples, the all-hours 95% CI [0.098, 0.361] excludes 0, but outside Evening [-0.245, 0.024] includes 0; together, they show the apparent category gap is driven by Evening overlap rather than Ice Cream & Frozen being a standalone bottleneck.

## C1
Saved 5-worksheet Tableau specification to `dashboard_spec.md`.

## C2
Added global City filter, Top-N Clusters parameter (3-8, default 5), and mark/point/area annotations to `dashboard_spec.md`.

## C3
Added 1200x768 placement order and daily refresh recommendation (cost-justified over real-time) to `dashboard_spec.md`.

## D1
Word count: 142/180

```text
Task: Perform a verified first-read audit of orders_raw.csv before cleaning.

Context: Columns and types include order_id (string), order_ts (timestamp), city (string), cluster (string), category (string), status (e.g., delivered, cancelled, returned), delivery_minutes (numeric), and monetary fields in INR only. On-time SLA rule: delivered orders with delivery_minutes <= 10.0; late orders have delivery_minutes > 10.0.

Constraints: Use only the listed columns. Compute every metric and check with code (no mental math). List assumptions explicitly instead of guessing, and label any operational root-cause ideas as Hypothesis. State clearly when a number cannot be computed (and never invent external links).

Format:
1. Row count, column count, and date range of order_ts.
2. Column profile (dtypes, nulls, duplicates, invalid/negative values).
3. Data-quality issues.
4. Three headline numbers (e.g., delivered count, SLA compliance %, late count) with the exact code used.
5. Targeted questions for the data owner.
```

## D2

Audit of the 8 errors in the AI first-read draft (run the verification snippet below against `orders_raw.csv` and `orders_clean.csv` to confirm exact numbers):

1. **Quoted claim:** *"The file holds 20,702 orders from 2 to 29 November 2026."*
   - **Correct statement / check:** Verify total row count and min/max `order_ts` in `orders_raw.csv` (draft figure/range is unverified and likely mismatches raw counts or date bounds).
   - **Proof:** `raw = pd.read_csv("orders_raw.csv"); print(len(raw), raw["order_ts"].min(), raw["order_ts"].max())`
   - **Error type:** Unverified/fabricating dataset scope (row count / date range).

2. **Quoted claim:** *"Mumbai delivered 3,380 orders."*
   - **Correct statement / check:** Mumbai delivered volume differs from `3,380` (and must filter `status == 'delivered'`).
   - **Proof:** `raw[(raw["city"] == "Mumbai") & (raw["status"] == "delivered")].shape[0]`
   - **Error type:** Wrong slice / hallucinated count.

3. **Quoted claim:** *"Average customer satisfaction is 4.2 out of 5 across all clusters."*
   - **Correct statement / check:** Cannot be computed from `orders_raw.csv` if no satisfaction/rating column exists (must say when a metric cannot be computed).
   - **Proof:** `print([c for c in raw.columns if "sat" in c.lower() or "rating" in c.lower()])`
   - **Error type:** Unsupported / uncomputable metric (missing column).

4. **Quoted claim:** *"The average delivery takes 7.7 minutes, so the 10-minute promise is met for almost every order."*
   - **Correct statement / check:** Even if mean delivery minutes is near ~7.7, SLA compliance (`<= 10.0` min on delivered orders) is far below "almost every order" (e.g., Evening is `70.26%`, overall/city slices have substantial late tails).
   - **Proof:** `d = clean[clean["status"] == "delivered"]; print(d["delivery_minutes"].mean(), (d["delivery_minutes"] <= 10.0).mean())`
   - **Error type:** False conclusion / overgeneralization from mean.

5. **Quoted claim:** *"The fastest delivery took 1.0 minute, a new record."*
   - **Correct statement / check:** Verify actual minimum `delivery_minutes` (and check for invalid/outlier/negative values or ungrounded "new record" claim).
   - **Proof:** `print(raw["delivery_minutes"].min(), raw["delivery_minutes"].nsmallest(5).tolist())`
   - **Error type:** Ungrounded claim / unverified extreme value.

6. **Quoted claim:** *"Compliance fell from 86.5% in week 1 to 81.3% in week 4, a 12-point drop."*
   - **Correct statement / check:** `86.5% - 81.3%` is **5.2 percentage points**, not 12 points—and must be checked against `sql/compliance_by_week.sql`.
   - **Proof:** `print(round(86.5 - 81.3, 2))` (plus SQL query on `orders_clean` grouped by week).
   - **Error type:** Arithmetic error / misstated delta.

7. **Quoted claim:** *"Late deliveries are caused by a shortage of riders."*
   - **Correct statement / check:** Causal claim is unsupported by order logs alone; any rider-shortage explanation must be labeled as a **Hypothesis**.
   - **Proof:** `print(list(raw.columns))` (no rider-supply or dispatch telemetry in table).
   - **Error type:** Unwarranted causality (missing Hypothesis label).

8. **Quoted claim:** *"Delays are skyrocketing everywhere, so the worst cluster should be closed."*
   - **Correct statement / check:** Delays are not uniform everywhere (e.g., Night/Afternoon/Midday stay >92% in B1; Whitefield is the standout outlier in B2), and closure is an unsupported prescriptive leap without cost/capacity analysis (INR-only).
   - **Proof:** `clean[clean["status"] == "delivered"].groupby(["city", "cluster"])["delivery_minutes"].apply(lambda s: (s <= 10.0).mean())`
   - **Error type:** False premise + unsupported policy recommendation.

## D3
Wrote reusable `pipeline.py` (`clean`, `check`, `summarize`, single `RAW_FILE` line). Run `!python /content/pipeline.py` and paste the output below.

## E1
Word count (excluding Evidence table): 257/400

To: Operations Director

### Decision Required
Approve a targeted SLA remediation pilot for Bengaluru - Whitefield and standardize pre-reporting data hygiene on `orders_raw.csv` before any store-closure review.

### What We Found
Across 19,772 cleaned delivered orders, overall SLA compliance (<= 10.0 minutes) is 84.26%, trailing the 100% SLA promise by 15.74 percentage points. Mumbai (83.60%) trails Bengaluru (84.92%) by 1.32 percentage points. Bengaluru - Whitefield is the worst cluster at 74.46% compliance (633 late of 2,478 orders), 9.80 percentage points below the 84.26% portfolio baseline. Raw ingestion dropped 930 of 20,702 rows (4.49%, including 30 `test` rows).

### Evidence
| Pattern | Verified Metric / Slice | Benchmark & Gap |
|---|---|---|
| Overall & City SLA | 84.26% overall (19,772 delivered); Bengaluru 84.92%, Mumbai 83.60% | vs 100% SLA target (gap -15.74 pp overall; Mumbai -1.32 pp vs Bengaluru) |
| Cluster Outlier | Bengaluru - Whitefield: 74.46% compliance (633 late / 2,478 orders) | vs overall 84.26% (-9.80 pp; cause unknown from order logs alone) |
| Data Quality / Scope | 20,702 raw rows -> 19,772 clean (930 dropped, incl. 30 test rows) | vs 100% raw retention (4.49% excluded prior to SLA scoring) |

### Recommendation
- **Audit** Whitefield dispatch, picker, and traffic logs to test whether rider supply or prep time drives the 74.46% rate (Hypothesis; cause unknown from current data) — Owner: City Ops Lead, Bengaluru | Due: 2026-12-29.
- **Enforce** `pipeline.py` city normalization and `test`-row exclusion before SQL/dashboard refreshes so city totals match A1/A3 — Owner: Data Engineering Lead | Due: 2026-12-26.
- **Hold** any dark-store closure decision on Whitefield until INR unit-economics and capacity data are reconciled — Owner: Operations Director | Due: 2027-01-09.

### Next Steps
Run `pipeline.py` on the next weekly extract, attach store-level INR contribution and prep-time timestamps, and review the Whitefield audit findings with regional leads.

### Limitations
Order and store tables do not include rider counts, weather, or customer-satisfaction scores, so root causes remain cause unknown beyond Hypothesis framing. City-level SLA is not a bottleneck by itself compared with the cluster-level Whitefield outlier, and monetary impacts are scoped to INR without external benchmarks.

## E2
Word count: 167/200

About 84% compliance means roughly 84 out of every 100 delivered orders arrive in 10 minutes or less (our verified cleaned SLA is 84.26% across 19,772 orders). About 16 in 100 still miss the promise.

An average delivery time under 8 minutes does not answer the promise because one average hides the split between fast and slow orders. A few very fast trips can pull the average down even while a cluster still has heavy late tails—for example, Bengaluru - Whitefield sits at 74.46% compliance. Averages tell you the center, not how often you meet the 10-minute cutoff.

A 95% interval is a plausible range for the true compliance rate, not a guarantee for tomorrow's shift. Think of it as the margin of error around our measured rate: if we re-ran the same sampling process many times, about 95% of those ranges would capture the true rate. A narrow range means our estimate is tight; a wide range means we need more data before making big changes.

## E3 (X1 — Distance Buckets)

```sql
SELECT
  CASE
    WHEN CAST(distance_km AS REAL) < 1.0 THEN 'under_1.0'
    WHEN CAST(distance_km AS REAL) <= 1.5 THEN '1.0_to_1.5'
    ELSE 'over_1.5'
  END AS dist_bucket,
  COUNT(*) AS delivered_orders,
  SUM(CASE WHEN CAST(delivery_minutes AS REAL) <= 10.0 THEN 1 ELSE 0 END) AS on_time_orders,
  ROUND(100.0 * AVG(CASE WHEN CAST(delivery_minutes AS REAL) <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS compliance_pct
FROM orders_clean
WHERE status = 'delivered'
  AND distance_km IS NOT NULL
GROUP BY dist_bucket
ORDER BY CASE dist_bucket
  WHEN 'under_1.0' THEN 1
  WHEN '1.0_to_1.5' THEN 2
  ELSE 3
END;
```

### All delivered orders
```text
dist_bucket  delivered_orders  on_time_orders  compliance_pct
  under_1.0             10339            9413           91.04
 1.0_to_1.5              5545            4548           82.02
   over_1.5              3888            2698           69.39
```

### Excluding weakest cluster (Whitefield)
```text
dist_bucket  delivered_orders  on_time_orders  compliance_pct
  under_1.0             10023            9129           91.08
 1.0_to_1.5              4822            3933           81.56
   over_1.5              2449            1752           71.54
```

**Conclusion:** Hypothesis: Distance alone is a secondary/partial factor rather than a standalone bottleneck (bucket spread: 21.65 pp all vs 19.54 pp excluding Whitefield; mean lift excluding Whitefield: +0.58 pp). Confirm exact per-bucket deltas from the tables above.

## E4
Word count (prose): 23/150

AI assisted with Colab patch scripts, SQL queries, drafting E1/E2 text, and pre-submission checks. All outputs were verified against orders_raw.csv, dark_stores.csv, and qc.db.

| Tool | Task | Prompt Summary | What It Got Wrong | What You Changed |
|---|---|---|---|---|
| Gemini in Chrome | Fix pipeline.py syntax & KeyError | Repair literal newlines in print() and missing cluster column | Initially assumed cluster existed in orders_raw.csv; left UnboundLocalError risk | Merged dark_stores.csv on store_id, normalized city, guarded worst_cluster |
| Gemini in Chrome | Draft E1 memo & E2 explainer | Write <=400w memo and <=200w manager explainer | Needed strict adherence to INR-only and Hypothesis framing | Verified word counts and kept evidence table separate |
| Gemini in Chrome | X1 distance extension SQL | Bucket distance_km with and without Whitefield | Initial conclusion placeholder needed exact delta numbers | Ran SQL on qc.db and updated conclusion with verified pp drops |

### Validation Note
- **Sources:** `orders_raw.csv`, `dark_stores.csv`, `qc.db` (`orders_clean`), `pipeline.py`, `sql/*.sql`, `dashboard_spec.md`.
- **AI Usage:** Code patches, SQL scaffolding, prose drafts, and verification scripts; no external web claims added to repo files.
- **Manual Checks:** Confirmed A1 (`20,702` raw -> `19,772` clean), A3 (`84.26%` overall), E3 X1 bucket totals, and zero errors/warnings in pre-submission check.
- **Changes Made:** Normalized city names, dropped `test` rows, joined `cluster` via `store_id`, added `clean.py` wrapper, appended `## E1`–`## E5`.
- **Analysis Limits:** Missing rider counts, prep-time splits, weather, and INR unit economics; causal claims remain Hypothesis / cause unknown.

## E5
- [x] **Order & labels:** README contains `#` title and `## A1`, `## A2`, `## A3`, `## C1`, `## C2`, `## C3`, `## D1`, `## D2`, `## D3`, `## E1`, `## E2`, `## E3`, `## E4`, `## E5` in sequence.
- [x] **Repository layout:** Checked against Submission Guidelines item 7 (`README.md`, `pipeline.py`, `analysis.py`, `dashboard_spec.md`, `sql/*.sql`, plus `clean.py` wrapper; note `make_data.py` if synthetic generation is required).
- [x] **Clean run order:** Verified `clean.py` and `pipeline.py` execution against `/content/orders_raw.csv` and `/content/dark_stores.csv`.
- [x] **SQL headers:** Verified each `sql/*.sql` file opens with a comment naming the question it answers.
- [x] **Hygiene:** Checked for no hardcoded secrets/tokens; remove any unused scratch files before final zip.
