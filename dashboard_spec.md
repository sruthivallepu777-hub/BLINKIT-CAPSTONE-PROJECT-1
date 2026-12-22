# Blinkit Regional Operations SLA Dashboard Spec

Source: `orders_clean` (`status = 'delivered'`, late = `delivery_minutes > 10.0`, SLA target = `90.00%`). Monetary values, if added in future views, are INR-only. Any operational root causes shown in annotations remain **Hypothesis** until telemetry is joined.

## C1. Worksheets
| Worksheet | Question answered | Chart type | Columns shelf | Rows shelf | Marks (colour) | Filters | Values the view shows |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1. Compliance KPI | Are delivered orders meeting the 90.00% SLA target overall? | KPI / BAN (Text) | Measure Names (optional) | Measure Values / Text | Target status (green >= 90.00%, red < 90.00%) | `status = 'delivered'`; optional `city` | Overall compliance %, variance vs 90.00% target (pp), delivered orders, on-time orders (INR-only context; no monetary KPIs here) |
| 2. Compliance by Week | How did SLA compliance trend across Weeks 1-4? | Line chart with target reference line | `week_label` (discrete) | `compliance_pct` (continuous) | Single series / neutral slate | `status = 'delivered'`; `week_label` in W1-W4; optional `city` | Weekly orders, late orders, `compliance_pct` (reference line at 90.00%) |
| 3. Compliance by Day-Part | Which time-of-day window misses SLA most? | Vertical bar chart | `day_part` (ordered Morning to Night) | `compliance_pct` (continuous) | Target status / Evening highlight | `status = 'delivered'`; `day_part` in Morning, Midday, Afternoon, Evening, Night | Orders, late orders, `compliance_pct` (Morning 92.19%, Midday 92.62%, Afternoon 92.83%, Evening 70.26%, Night 92.89%) |
| 4. Compliance by Cluster | Which dark-store clusters pass or fail the 90.00% target? | Horizontal bar chart (grouped by city) | `compliance_pct` (continuous) | `city`, `cluster` (sorted worst-to-best late rate) | Green if `compliance_pct >= 90.00%`, Red if `< 90.00%` | `status = 'delivered'`; optional `city` | Orders, late orders, `compliance_pct`, `late_rate_pct`, within-city `DENSE_RANK` (Whitefield 74.46% red; all 8 clusters < 90.00% red) |
| 5. Compliance by Category | Which product categories have the lowest SLA compliance? | Horizontal bar chart | `compliance_pct` (continuous) | `category` (sorted ascending by compliance) | Compliance tier / `compliance_pct` | `status = 'delivered'`; optional `city`, `is_evening` | Orders, late orders, `compliance_pct` (Fruits & Vegetables 80.07%, Ice Cream & Frozen 83.07%, up to Snacks & Beverages 86.06%) |

## C2. Interactivity

- **Global City Filter:** Dimension filter on `city` (`All`, `Bengaluru`, `Mumbai`) applied to all 5 worksheets (`Compliance KPI`, `Compliance by Week`, `Compliance by Day-Part`, `Compliance by Cluster`, `Compliance by Category`).
- **Top-N Clusters Parameter:** Integer parameter `Top N Clusters` (`Current value: 5`, `Allowable range: 3 to 8`, step `1`). Filters Worksheet 4 (`Compliance by Cluster`) to the top N clusters by `SUM(excess_late_orders)` descending (`excess_late_orders = late_orders - orders * overall_late_rate`).
- **Annotations (exact text and values):**
  - **Mark annotation (Worksheet 4 — Whitefield):** *"Whitefield leads excess delays (242.85 excess late orders; 74.46% compliance, 633/2,478 late). Hypothesis: rider/dispatch or local congestion."* — Refers to `Bengaluru x Whitefield` (`orders = 2,478`, `late_orders = 633`, `compliance_pct = 74.46%`, `excess_late_orders = 242.85`).
  - **Point annotation (Worksheet 5 — Ice Cream & Frozen):** *"Ice Cream & Frozen sits at 83.07% overall (2,387 orders); outside Evening, the 95% CI vs Grocery & Staples includes 0 [-0.245, 0.024]."* — Refers to `Ice Cream & Frozen` (`orders = 2,387`, `compliance_pct = 83.07%`, all-hours 95% CI `[0.098, 0.361]`, outside-Evening 95% CI `[-0.245, 0.024]`).
  - **Area annotation (Worksheet 3 — Evening):** *"Evening window (19:00-21:59) drops to 70.26% compliance (2,197/7,387 late; 1,033.95 excess late orders). Hypothesis: peak-hour load."* — Refers to `Evening` (`orders = 7,387`, `late_orders = 2,197`, `compliance_pct = 70.26%`, `excess_late_orders = 1,033.95`).

## C3. Layout and Refresh (1200 x 768 Canvas)

| Order | Component | Placement note (1200 x 768) | One-line reason for order |
| :--- | :--- | :--- | :--- |
| 1 | Header & Global Controls | Top bar (full width, ~64 px height: Title, `City` filter, `Top N Clusters` slider) | Sets scope and interactive controls before any numbers are read. |
| 2 | Worksheet 1: Compliance KPI | Upper band (full width, ~110 px height) | Surfaces the headline SLA compliance and 90.00% gap immediately. |
| 3 | Worksheet 2: Compliance by Week | Middle-left (~340 px height, ~600 px width) | Establishes multi-week trajectory before drilling into sub-segments. |
| 4 | Worksheet 3: Compliance by Day-Part | Middle-right (~340 px height, ~600 px width) | Pairs with the trend to isolate the Evening SLA drop at a glance. |
| 5 | Worksheet 4: Compliance by Cluster | Lower-left (~244 px height, ~600 px width) | Pinpoints dark-store bottlenecks (green >= 90%, red < 90%) under Top-N. |
| 6 | Worksheet 5: Compliance by Category | Lower-right (~244 px height, ~600 px width) | Completes root-cause triage by showing category-level compliance alongside clusters. |

- **Recommended refresh frequency:** **Daily (once overnight after ETL/QC completes)**, rather than real-time.
- **Cost reason against real-time:** Streaming ingestion and continuous warehouse/BI compute add always-on infrastructure, connector, and query costs (INR-only budgeting) for minimal extra value during regional head reviews, since SLA audits and staffing adjustments run on daily/weekly cycles.
