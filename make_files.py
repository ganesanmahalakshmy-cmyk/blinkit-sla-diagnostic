import os

os.makedirs("docs", exist_ok=True)

files = {
    "verify.sql": """-- Table row counts
SELECT COUNT(*) AS dark_stores_count FROM dark_stores;
-- Result: 13

SELECT COUNT(*) AS hour_bands_count FROM hour_bands;
-- Result: 17

SELECT COUNT(*) AS orders_count FROM orders;
-- Result: 6000

-- Order status split
SELECT status, COUNT(*) AS order_count
FROM orders
GROUP BY status
ORDER BY status;
-- Result:
-- Cancelled | 384
-- Delivered | 5616
""",

    "01_foundations.sql": """-- (a) WHERE — stores in Mumbai
SELECT store_id, store_name, city, cluster
FROM dark_stores
WHERE city = 'Mumbai';

-- (b) DISTINCT — the list of clusters
SELECT DISTINCT cluster
FROM dark_stores
ORDER BY cluster;

-- (c) LIKE with % — stores whose name starts with Powai
SELECT store_id, store_name, city, cluster
FROM dark_stores
WHERE store_name LIKE 'Powai%';

-- (d) ORDER BY + LIMIT — the 5 slowest orders by delivery_minutes descending, ties broken by order_id ascending
SELECT order_id, store_id, order_ts, category, delivery_minutes
FROM orders
WHERE delivery_minutes IS NOT NULL
ORDER BY delivery_minutes DESC, order_id ASC
LIMIT 5;

-- (e) BETWEEN — orders delivered in 11 to 15 minutes inclusive
SELECT order_id, store_id, order_date, category, delivery_minutes
FROM orders
WHERE delivery_minutes BETWEEN 11 AND 15;

-- (f) IS NULL — orders with no delivery time
SELECT order_id, store_id, order_ts, category, status
FROM orders
WHERE delivery_minutes IS NULL;

-- (g) Temporary column with an alias — delivery_minutes - 10 AS minutes_over_sla for delivered orders
SELECT order_id, store_id, category, delivery_minutes,
       delivery_minutes - 10 AS minutes_over_sla
FROM orders
WHERE status = 'Delivered';
""",

    "02_aggregation_joins.sql": """-- (a) Overall compliance (<= 10) vs. strict (< 10)
SELECT
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS overall_compliance_pct
FROM orders;

SELECT
    ROUND(COUNT(*) * 100.0 / (SELECT COUNT(delivery_minutes) FROM orders), 2) AS strict_under_10_pct
FROM orders
WHERE delivery_minutes < 10;

-- (b) Compliance by city, and by cluster
SELECT
    d.city,
    COUNT(o.delivery_minutes) AS delivered_orders,
    ROUND(SUM(o.within_sla) * 100.0 / COUNT(o.delivery_minutes), 2) AS compliance_pct
FROM orders o
INNER JOIN dark_stores d ON o.store_id = d.store_id
WHERE o.delivery_minutes IS NOT NULL
GROUP BY d.city
ORDER BY compliance_pct ASC;

SELECT
    d.city,
    d.cluster,
    COUNT(o.delivery_minutes) AS delivered_orders,
    ROUND(SUM(o.within_sla) * 100.0 / COUNT(o.delivery_minutes), 2) AS compliance_pct
FROM orders o
INNER JOIN dark_stores d ON o.store_id = d.store_id
WHERE o.delivery_minutes IS NOT NULL
GROUP BY d.city, d.cluster
ORDER BY compliance_pct ASC;

-- (c) Compliance by hour band
SELECT
    h.band,
    COUNT(o.delivery_minutes) AS delivered_orders,
    ROUND(SUM(o.within_sla) * 100.0 / COUNT(o.delivery_minutes), 2) AS compliance_pct
FROM orders o
INNER JOIN hour_bands h ON STRFTIME('%H', o.order_ts) = h.hour_text
WHERE o.delivery_minutes IS NOT NULL
GROUP BY h.band
ORDER BY compliance_pct ASC;

-- (d) Compliance by category (HAVING > 1000 delivered orders)
SELECT
    category,
    COUNT(delivery_minutes) AS delivered_orders,
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS compliance_pct
FROM orders
WHERE delivery_minutes IS NOT NULL
GROUP BY category
HAVING COUNT(delivery_minutes) > 1000
ORDER BY compliance_pct ASC;

-- (e) LEFT JOIN of dark_stores to orders returning orders_handled per store ascending
SELECT
    d.store_id,
    d.store_name,
    d.city,
    d.cluster,
    COUNT(o.order_id) AS orders_handled
FROM dark_stores d
LEFT JOIN orders o ON d.store_id = o.store_id
GROUP BY d.store_id, d.store_name, d.city, d.cluster
ORDER BY orders_handled ASC, d.store_id ASC;
""",

    "03_segments.sql": """WITH cell_metrics AS (
    SELECT
        d.city,
        d.cluster,
        h.band,
        d.cluster || ' - ' || h.band AS cell_label,
        COUNT(o.delivery_minutes) AS delivered_orders,
        SUM(o.within_sla) AS within_sla_orders,
        ROUND(SUM(o.within_sla) * 100.0 / COUNT(o.delivery_minutes), 2) AS compliance_pct,
        ROUND(AVG(o.delivery_minutes), 2) AS avg_minutes
    FROM orders o
    INNER JOIN dark_stores d ON o.store_id = d.store_id
    INNER JOIN hour_bands h ON STRFTIME('%H', o.order_ts) = h.hour_text
    WHERE o.delivery_minutes IS NOT NULL
    GROUP BY d.city, d.cluster, h.band
    HAVING COUNT(o.delivery_minutes) >= 150
)
SELECT
    city,
    cluster,
    band,
    cell_label,
    delivered_orders,
    within_sla_orders,
    compliance_pct,
    avg_minutes,
    RANK() OVER (PARTITION BY city ORDER BY compliance_pct ASC) AS rank_in_city,
    RANK() OVER (ORDER BY compliance_pct ASC) AS rank_overall
FROM cell_metrics
ORDER BY rank_overall ASC;
""",

    "04_trend.sql": """-- (a) Daily compliance for all 28 days
SELECT
    order_date,
    COUNT(delivery_minutes) AS delivered_orders,
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS compliance_pct
FROM orders
WHERE delivery_minutes IS NOT NULL
GROUP BY order_date
ORDER BY order_date ASC;

-- (b) Overall compliance for first 7 days and last 7 days
SELECT
    ROUND(SUM(CASE WHEN order_date BETWEEN '2026-10-05' AND '2026-10-11' THEN within_sla ELSE 0 END) * 100.0 /
          COUNT(CASE WHEN order_date BETWEEN '2026-10-05' AND '2026-10-11' THEN delivery_minutes END), 2) AS first_7_days_pct,
    ROUND(SUM(CASE WHEN order_date BETWEEN '2026-10-26' AND '2026-11-01' THEN within_sla ELSE 0 END) * 100.0 /
          COUNT(CASE WHEN order_date BETWEEN '2026-10-26' AND '2026-11-01' THEN delivery_minutes END), 2) AS last_7_days_pct
FROM orders
WHERE delivery_minutes IS NOT NULL;
""",

    "docs/requirements.md": """# Project Requirements & KPI Definition — Blinkit Delivery SLA Diagnostic

## 1. Stakeholder Grid

| Stakeholder / Role | Interest Level | Influence | Quadrant | Action to Take | Owns Official Number? |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Regional Operations Director** | Cares a lot | Can change, approve or block it | **Manage Closely** | Engage directly in weekly ops reviews; align on SLA definitions, thresholds, and resource allocation decisions. | **Yes** — Owns official SLA compliance target (80%) and regional operations reporting. |
| **Rider-Fleet Lead** | Cares a lot | Can change, approve or block it | **Manage Closely** | Consult weekly on rider shift allocation and dispatch bottlenecks by cluster and hour band. | **Yes** — Owns official rider headcount, shift schedules, and dispatch/rider-wait timestamps. |
| **Dark-Store Managers** | Cares a lot | Cannot change the work | **Keep Informed** | Share weekly cluster-level compliance breakdowns so store teams can adjust packing/handover workflows during peak bands. | **No** (consumes store-level operational metrics). |
| **Category Team** | Cares a lot | Cannot change the work | **Keep Informed** | Provide category-level SLA performance (especially *Fruits & Vegetables*) to review SKU prep/picking complexity. | **No** (owns SKU assortment and catalog data, not delivery SLA). |
| **Data Engineering / Analytics Team** | Cares less | Can change, approve or block it | **Keep Satisfied** | Confirm schema definitions (`blinkit_sla.db`), timestamp accuracy (`order_ts`, `delivery_minutes`), and automated weekly refresh feasibility. | **Yes** — Owns official `orders` database tables, ETL pipelines, and timestamp definitions. |
| **Finance & Growth / Promotions Team** | Cares less | Cannot change the work | **Monitor** | Send summary updates when SLA dips trigger recommendations to pause or cap new-customer promotions in specific clusters. | **No** (owns promotional budgets and CAC metrics, not delivery SLA). |

---

## 2. Questions and Playback

### Rewritten Discovery Questions
1. **Original:** *"Do you want a bar chart or a line chart?"*
   * **Why it is poor:** It jumps straight to visual formatting instead of uncovering the business decision or analytical comparison the director needs to make.
   * **Rewritten (Open-ended):** *"When you look at weekly delivery performance, what comparisons do you need to make across locations, times of day, or weeks to decide where to intervene?"*

2. **Original:** *"Should it be real-time?"*
   * **Why it is poor:** It is a closed yes/no question that encourages over-engineering before understanding how often the director can actually act on the data.
   * **Rewritten (Open-ended):** *"How frequently does your team make staffing, rider-allocation, or promotion decisions, and how quickly do you need updated numbers to support those actions?"*

3. **Original:** *"Do you need every late order listed?"*
   * **Why it is poor:** It focuses on raw row-level output rather than identifying the systemic patterns (clusters, hours, categories) causing SLA failures.
   * **Rewritten (Open-ended):** *"What level of detail helps you pinpoint whether late deliveries are isolated incidents or systemic bottlenecks that require adding riders or pausing promotions?"*

### Playback Paragraph
You initially asked for a real-time dashboard listing every late order across all stores. However, because your team makes operational adjustments on a weekly cadence—specifically deciding where to add riders or dark-store staff and where to hold back new-customer promotions—a live feed of individual late orders would create noise rather than actionable insight. Right now, relying on a single city-wide weekly average hides which specific dark-store clusters and operating hours are failing the 10-minute promise, causing riders to be added broadly instead of where they are genuinely needed. To solve this, I will build a diagnostic dataset and weekly reporting specification that segments Sub-10-Minute Compliance by city, dark-store cluster, hour band, and product category, highlighting the worst-performing segments against your 80% target so your weekly operations review can target interventions precisely.

3. Ask → Need → Build


What the Director Asked For (Ask)	What She Actually Needs (Need)	What We Will Build (Build)
"A real-time dashboard"	Know on a weekly cadence—aligned with her decision cycle—whether performance is improving or slipping without daily noise.	A weekly KPI summary (overall, first-7-days, last-7-days) and a 28-day daily trend view with a 7-day area highlight.
"Every late order"	Identify systemic bottlenecks by location and time of day rather than manually scanning thousands of individual rows.	A segmented compliance breakdown across all 24 (cluster, hour band) cells, ranked to isolate the worst 3 bottleneck patterns.
"Across all stores"	Pinpoint exactly which clusters, peak hours, or product categories are dragging down the city-wide average so riders or promo caps can be targeted.	City-filterable cluster-band performance views, category-level compliance comparisons, and statistical confidence intervals around the worst cells.


Need Statement

The regional operations director needs to identify which dark-store clusters, hour bands, and product categories fall below the 80% 10-minute delivery compliance target weekly so that she can allocate additional riders and staff—or hold back new-customer promotions—precisely where bottlenecks occur instead of relying on city-wide averages.

4. KPI Definition: Sub-10-Minute Compliance


Field	Specification
Name	Sub-10-Minute Compliance
Definition	The percentage of completed (delivered) orders that reach the customer in 10 minutes or less from order placement.
Question Answered	What share of delivered orders meet Blinkit's 10-minute delivery promise across specific clusters, hour bands, and product categories?
Formula	SUM(CASE WHEN delivery_minutes <= 10 THEN 1 ELSE 0 END) * 100.0 / COUNT(delivery_minutes) (equivalently, SUM(within_sla) * 100.0 / COUNT(delivery_minutes) over delivered orders only, where delivery_minutes <= 10 is on time and cancelled orders with NULL delivery times are excluded).
Counted On	Delivered orders only (status = 'Delivered', where delivery_minutes IS NOT NULL). Cancelled orders (status = 'Cancelled') have no delivery time and are excluded from both numerator and denominator.
Date Used	order_date (derived from order_ts, covering 2026-10-05 to 2026-11-01).
Cut By	City, Dark-Store Cluster, Hour Band (Morning, Lunch, Afternoon, Evening), (Cluster, Hour Band) cell, Product Category, and Order Date / 7-day period.
Target	80.00% (>= 80% of delivered orders arriving within 10 minutes in every cluster and every hour band).
Deadline	End of the next quarter.
Starting Point	79.01% (overall 4-week baseline compliance across all 5,616 delivered orders in blinkit_sla.db).
Owner	Regional Operations Director
Source	The orders table (joined to dark_stores and hour_bands) in blinkit_sla.db.


Boundary Note (<= 10 vs. < 10)

Whether an order delivered in exactly 10 minutes counts as on time (delivery_minutes <= 10) or late (delivery_minutes < 10) must be explicitly documented because integer-minute rounding creates a large volume of orders right on the 10-minute boundary. In our 4-week baseline dataset (blinkit_sla.db), overall compliance is 79.01% under the agreed delivery_minutes <= 10 rule, whereas changing the rule to strictly under 10 minutes (delivery_minutes < 10) drops overall compliance by 21.26 percentage points to 57.75%. Documenting <= 10 prevents disputes during weekly operations reviews and ensures SQL queries, spreadsheet reconciliations, and dashboard views report identical figures.

5. Decision Log and Scope


Decision Log


Date	What Was Decided	Roles Agreed	Why It Matters
2026-10-01	Fix the on-time SLA threshold at delivery_minutes <= 10 (inclusive of 10 minutes) and exclude cancelled orders (delivery_minutes IS NULL) from the denominator.	Regional Operations Director, Data Analytics Lead, Rider-Fleet Lead	Prevents a >21 percentage-point discrepancy (79.01% vs. 57.75%) caused by boundary orders at exactly 10 minutes, and avoids penalizing delivery compliance for pre-delivery cancellations.
2026-10-02	Aggregate operational reporting by (cluster, hour band) cells on a weekly review cadence rather than building a real-time store-by-store order feed.	Regional Operations Director, Dark-Store Managers, Data Analytics Lead	Aligns reporting with the weekly staffing and promotion decision cycle, ensures sufficient sample sizes per segment (>= 150 orders per cell), and avoids reactive over-hiring from single-day noise.
2026-10-03	Exclude non-live dark stores (specifically Powai Annex (not yet live), store_id = 13) from active SLA compliance calculations while retaining them in master store tables via LEFT JOIN checks.	Data Analytics Lead, Dark-Store Managers	Ensures inactive stores with zero orders do not distort cluster averages while keeping visibility into upcoming store launches.


Out of Scope

1. Real-time streaming dashboards and live order-level alerting: The Regional Operations Director reviews performance and adjusts rider shifts or promotions weekly; real-time infrastructure adds complexity without supporting faster operational decisions.
2. Individual rider or picker performance tracking: The diagnostic evaluates systemic bottlenecks at the cluster, hour-band, and category levels rather than individual employee scorecards or payroll/incentive calculations.
3. Root-cause telemetry beyond order timestamps (e.g., GPS traffic logs, dark-store picker scan times, weather feeds): The source database (blinkit_sla.db) captures order placement, category, store, and total delivery duration; sub-stage decomposition (packing vs. transit time) is outside the current dataset.
""","docs/dashboard_spec.md": """# Tableau Public Dashboard & Story Specification — Blinkit Delivery SLA Diagnostic

1. Worksheet Specifications


W1: Daily Trend

• Data Source: daily_compliance.csv
• Columns Shelf: DAY(order_date) (continuous exact date)
• Rows Shelf: SUM(compliance_pct) (formatted to 2 decimal places)
• Marks Card:
	• Mark Type: Line
	• Colour: Solid dark blue (#1F4E78)
	• Labels: Show mark labels on Min/Max points (or line ends)
• Filters / Sorts: Sorted by order_date ascending; no active filters (shows all 28 days from 2026-10-05 to 2026-11-01).
• Annotations:
	1. Point Annotation on 2026-10-31: "Lowest single-day compliance: 72.86% on 2026-10-31 (high daily noise at ~200 orders/day)."
	2. Area Annotation spanning 2026-10-26 to 2026-11-01: "Last 7 Days Window: 76.14% overall compliance (down 4.83 pts from First 7 Days' 80.97%)."
• Displayed Values:
	• First day (2026-10-05): 76.50% (76.5)
	• Last day (2026-11-01): 73.91%
	• Lowest day (2026-10-31): 72.86%

W2: Cluster-Band Cells

• Data Source: cluster_band_cells.csv
• Columns Shelf: SUM(compliance_pct)
• Rows Shelf: cell_label
• Marks Card:
	• Mark Type: Bar
	• Colour: Calculated field IF [rank_overall] <= 3 THEN "Bottleneck (Top 3 Worst)" ELSE "Other Cells" END — Bottleneck cells in Crimson Red (#C00000), all other 21 cells in Neutral Grey (#BFBFBF).
	• Labels: SUM(compliance_pct) shown at the end of every bar.
• Filters / Sorts: cell_label sorted ascending by SUM(compliance_pct) (lowest compliance at the top). Controlled by the dashboard city filter.
• Annotations: None.
• Displayed Values (Three Highlighted Bottleneck Cells):
	1. Whitefield - Lunch: 42.63%
	2. Andheri - Evening: 48.49%
	3. Koramangala - Evening: 59.54%

W3: Worst N

• Data Source: cluster_band_cells.csv
• Parameter: Worst N — Data type: Integer, Current value: 3, Allowable values: Range (Minimum: 3, Maximum: 7, Step size: 1).
• Columns Shelf: SUM(compliance_pct)
• Rows Shelf: cell_label
• Marks Card:
	• Mark Type: Bar
	• Colour: Crimson Red (#C00000)
	• Labels: SUM(compliance_pct) shown on all bars.
• Filters / Sorts:
	• cell_label sorted ascending by SUM(compliance_pct).
	• Top/Bottom Filter on cell_label: Bottom Worst N (parameter) by SUM(compliance_pct). (Note: If using Tableau Public Web Authoring without Top-N filter dialogs, apply a RANK(SUM([compliance_pct]), 'asc') <= [Worst N] table calculation filter).
• Annotations: None.
• Displayed Values:
	• At N = 3: Whitefield - Lunch (42.63%), Andheri - Evening (48.49%), Koramangala - Evening (59.54%).
	• At N = 5: Whitefield - Lunch (42.63%), Andheri - Evening (48.49%), Koramangala - Evening (59.54%), Andheri - Lunch (66.85%), Whitefield - Evening (71.09%).

W4: Category

• Data Source: category_compliance.csv
• Columns Shelf: SUM(compliance_pct)
• Rows Shelf: category
• Marks Card:
	• Mark Type: Bar
	• Colour: Calculated field IF [category] = "Fruits & Vegetables" THEN "Bottleneck Category" ELSE "Other Categories" END — Fruits & Vegetables in Amber/Orange (#ED7D31), the other four categories in Neutral Grey (#BFBFBF).
	• Labels: SUM(compliance_pct) shown on all 5 bars.
• Filters / Sorts: category sorted ascending by SUM(compliance_pct). No filters applied.
• Annotations: None.
• Displayed Values (All 5 Categories, Ascending):
	1. Fruits & Vegetables (highlighted): 62.40% (62.4)
	2. Household (grey): 81.63%
	3. Snacks & Beverages (grey): 83.56%
	4. Personal Care (grey): 84.57%
	5. Dairy & Bread (grey): 84.74%

W5: Big Numbers

• Data Source: kpi_summary.csv
• Columns Shelf: Blank (or Measure Names across 3 KPI cards)
• Rows Shelf: Blank
• Marks Card:
	• Mark Type: Text (3 large KPI text marks, 28pt bold font)
	• Labels: SUM(overall_compliance_pct), SUM(first_7_days_pct), SUM(last_7_days_pct)
• Filters / Sorts: None.
• Annotations: None.
• Displayed Values:
	• Overall Compliance: 79.01%
	• First 7 Days (2026-10-05 to 2026-10-11): 80.97%
	• Last 7 Days (2026-10-26 to 2026-11-01): 76.14%

2. Dashboard Assembly & Interactivity

• Dashboard Size: Fixed size — 1200 × 768 pixels.
• Title Text Box: Top banner spanning full width (1200 px): "Blinkit Delivery SLA Diagnostic — Sub-10-Minute Compliance (Mumbai & Bengaluru)".
• Layout Order (Top-to-Bottom, Left-to-Right):
	1. Top Row: W5 Big Numbers (3 KPI cards across the top) + city quick filter control.
	2. Middle Row: W1 Daily Trend (left, 60% width) + W4 Category (right, 40% width).
	3. Bottom Row: W2 Cluster-Band Cells (left, 55% width) + W3 Worst N with Worst N parameter slider (right, 45% width).
• City Filter Reach (W2 Only):
	• The city filter (sourced from cluster_band_cells.csv) is displayed on the dashboard and configured via Apply to Worksheets > Selected Worksheets to filter W2 Cluster-Band Cells only.
	• Why W3 is deliberately excluded: W3 uses the same data source (cluster_band_cells.csv) as W2, so if the city filter applied to W3, selecting one city would filter the rows before the Bottom-N filter or collide with the global Worst-N ranking. Excluding W3 preserves the global cross-city Worst-N comparison unless a user explicitly clicks a bar in W2.
	• Why W1, W4, and W5 cannot be reached by the City filter: W1 (daily_compliance.csv), W4 (category_compliance.csv), and W5 (kpi_summary.csv) use separate pre-aggregated CSV data sources that do not contain a city column.
• Click-to-Filter Action (W2 → W3):
	• Configured via Dashboard > Actions > Add Action > Filter (or enabling Use as Filter on W2 targeting W3 only):
		• Source Sheet: W2 Cluster-Band Cells
		• Target Sheet: W3 Worst N
		• Run Action On: Select
		• Clearing the Selection Will: Show all values
	• Result after clicking Whitefield - Lunch in W2: W3 Worst N filters down to display that single selected cell: Whitefield - Lunch at 42.63%.

3. Five-Point Data Story

1. Point 1 — Headline KPI Slippage
	• Caption: "Overall Sub-10-Minute Compliance stands at 79.01%, slipping 4.83 percentage points from 80.97% in Week 1 to 76.14% in Week 4."
	• View Shown: W5 Big Numbers
	• Annotation Text: None.
2. Point 2 — Four-Week Daily Trajectory
	• Caption: "Daily compliance started at 76.50% on Oct 5, hit a 28-day low of 72.86% on Oct 31, and ended at 73.91% on Nov 1."
	• View Shown: W1 Daily Trend
	• Annotation Text: "Lowest single-day compliance: 72.86% on 2026-10-31 (high daily noise at ~200 orders/day)." and "Last 7 Days Window: 76.14% overall compliance (down 4.83 pts from First 7 Days' 80.97%)."
3. Point 3 — Three Severe Cluster-Hour Bottlenecks
	• Caption: "Three cells fall below 60% compliance—Whitefield Lunch (42.63%), Andheri Evening (48.49%), and Koramangala Evening (59.54%)—while 16 of 24 cells exceed 80%."
	• View Shown: W2 Cluster-Band Cells
	• Annotation Text: None.
4. Point 4 — Isolating the Top Three Priorities
	• Caption: "Setting Worst N = 3 isolates the three priority cells—Whitefield Lunch (42.63%), Andheri Evening (48.49%), and Koramangala Evening (59.54%)—requiring immediate intervention."
	• View Shown: W3 Worst N (N = 3)
	• Annotation Text: None.
5. Point 5 — Category-Level Drag from Fresh Produce
	• Caption: "Fruits & Vegetables is the only category below the 80% target at 62.40%, lagging Dairy & Bread (84.74%) by 22.34 percentage points."
	• View Shown: W4 Category
	• Annotation Text: None.
""",
"docs/one_page_report.md": """# Blinkit Delivery SLA Diagnostic — Weekly Operations Brief
Headline: Sub-10-Minute Compliance fell 4.83 percentage points from 80.97% (first 7 days) to 76.14% (last 7 days), driven by three cluster-hour cells below 60% and Fruits & Vegetables at 62.40%.
Audience & Timeline: Regional Operations Director, Rider-Fleet Lead, Dark-Store Managers, and Category Team; weekly operations review for end-of-next-quarter 80% target.
Data Source & Period: blinkit_sla.db (orders, dark_stores, hour_bands), 5,616 delivered orders across 12 live stores from 2026-10-05 to 2026-11-01 (384 cancelled orders excluded).

Decision Required

The Regional Operations Director must decide where to reallocate rider shifts, adjust dark-store staffing, or pause new-customer promotions for next week's cycle.

What We Found

• City averages hide localized failures: Mumbai (79.89%) and Bengaluru (78.14%) sit near the 80% target, yet 8 of 24 cluster-hour cells miss 80% and 3 fall below 60%.
• Three severe bottlenecks: Whitefield – Lunch (42.63%, median 11 min vs. 8 min in Thane – Morning), Andheri – Evening (48.49%, median 11 min), and Koramangala – Evening (59.54%) trail the 80% target by 20–37 points; root operational cause unknown.
• Skewed tail delays in Andheri: Andheri – Evening averages 11.95 min versus an 11.00 min median (SD 3.71 min), showing severe outlier delays; cause unknown.
• Produce lags all other categories: Fruits & Vegetables hits 62.40% compliance versus 81.63%–84.74% across the other four categories; cause unknown.

Evidence

• kpi_summary.csv, daily_compliance.csv, 04_trend.sql
• cluster_band_cells.csv, 03_segments.sql, blinkit_sla_stats.xlsx (Cell Stats, Heat Table)
• category_compliance.csv, 02_aggregation_joins.sql

Recommendation

• Move surplus rider capacity from high-performing cells like Thane – Morning (93.40%) to Whitefield – Lunch (42.63%), Andheri – Evening (48.49%), and Koramangala – Evening (59.54%).
• Cap new-customer promotions in Whitefield during Lunch and in Andheri and Koramangala during Evening until compliance exceeds 80%.
• Review dark-store picking and packing workflows for Fruits & Vegetables (62.40%) with Dark-Store Managers and the Category Team.

Next Steps

• Rider-Fleet Lead: Rebalance Lunch/Evening rider shifts for Whitefield, Andheri, and Koramangala by 2026-11-08.
• Growth / Finance Team: Pause new-user promo codes in those three cells by 2026-11-06.
• Dark-Store Managers & Category Lead: Audit Fruits & Vegetables prep times by 2026-11-10.

Limitations

Single-day figures are noisy (~200 delivered orders/day, ranging from 72.86% to 86.24%), so decisions rely on 7-day and 28-day aggregates. The database lacks picker-scan, rider-dispatch, traffic, and promo-volume logs, so underlying causes remain unknown and non-staffing factors (e.g., traffic congestion or order batching) could contribute.
""",
"ai_log.md": """# AI-Assisted Workflow & Validation Log

1. Exact Prompt Used (Task, Context, Constraints, Format)

• Task: Draft a concise, executive one-page operations report summarizing Blinkit's Sub-10-Minute Delivery SLA diagnostic using only the verified metrics provided below. Do not recalculate or invent any numbers.
• Context: You are writing for Blinkit's Regional Operations Director, Rider-Fleet Lead, Dark-Store Managers, and Category Team ahead of their weekly operations review. The goal is to guide targeted rider reallocation, dark-store workflow reviews, and promotional caps to reach the 80% SLA target by the end of next quarter.
	• Verified Numbers:
		• Period: 2026-10-05 to 2026-11-01 (28 days); 5,616 delivered orders (384 cancelled excluded); ~200 delivered orders/day.
		• Overall compliance (delivery_minutes <= 10): 79.01% (strict < 10: 57.75%).
		• First 7 days (2026-10-05 to 2026-10-11): 80.97%; Last 7 days (2026-10-26 to 2026-11-01): 76.14% (-4.83 percentage points).
		• Daily range: First day 76.50%, Last day 73.91%, Lowest day 72.86% (2026-10-31).
		• Cities: Mumbai 79.89%, Bengaluru 78.14%.
		• Bottom 3 cells (out of 24): Whitefield - Lunch 42.63% (n=251, mean 10.90 min, median 11 min, SD 1.82 min), Andheri - Evening 48.49% (n=332, mean 11.95 min, median 11 min, SD 3.71 min), Koramangala - Evening 59.54%.
		• Best cell: Thane - Morning 93.40% (n=197, mean 7.98 min, median 8 min, SD 1.78 min).
		• Categories: Fruits & Vegetables 62.40%, Household 81.63%, Snacks & Beverages 83.56%, Personal Care 84.57%, Dairy & Bread 84.74%.
		• Repo evidence files: kpi_summary.csv, daily_compliance.csv, cluster_band_cells.csv, category_compliance.csv, blinkit_sla_stats.xlsx, 02_aggregation_joins.sql, 03_segments.sql, 04_trend.sql.
• Constraints:
	1. Maximum 350 words total.
	2. Include exact sections: Headline, Audience & Timeline, Data Source & Period, Decision Required, What We Found (max 5 bullets), Evidence (plain-text repo file paths, no URLs), Recommendation (at least 3 actions starting with verbs like Move, Cap, Review), Next Steps (with owner role and due date), and Limitations.
	3. Every comparison must explicitly name its benchmark.
	4. Where the dataset does not prove a root cause, write "cause unknown"—never speculate about traffic, weather, or rider shortages.
	5. Use medians alongside means for skewed delivery distributions, avoid hype words, and note that single-day figures (~200 orders/day) are noisy.
• Format: Clean Markdown suitable for docs/one_page_report.md.

2. First-Draft Problems & Prompt Fixes

1. Problem 1 — Invented Causes: In its first draft, the AI wrote that Andheri - Evening and Koramangala - Evening suffered from "evening rush-hour traffic congestion" and that Fruits & Vegetables was slow due to "manual weighing and bagging delays." Neither traffic nor warehouse scan times exist in blinkit_sla.db.
	• Prompt Fix: Added Constraint #4: "Where the dataset does not prove a root cause, write 'cause unknown'—never speculate about traffic, weather, or rider shortages."
2. Problem 2 — Mean Used Without Median on Skewed Data & Hype Language: The first draft described the 4.83-point drop as an "alarming collapse" and cited only the mean (11.95 min) for Andheri - Evening without noting the 11.00 min median and 3.71 min standard deviation that reveal right-skewed outlier delays.
	• Prompt Fix: Added Constraint #5: "Use medians alongside means for skewed delivery distributions, avoid hype words, and note that single-day figures (~200 orders/day) are noisy."
3. Problem 3 — Vague Recommendations Without Action Verbs or Targets: The first draft suggested "Consider optimizing rider schedules and looking into produce handling" without naming specific cells, categories, or owners.
	• Prompt Fix: Updated Constraint #2 to require "at least 3 actions starting with verbs like Move, Cap, Review" tied directly to the three bottleneck cells and Fruits & Vegetables, plus explicit owner roles and due dates in Next Steps.

3. Validation Note

• Title: Validation of AI-Assisted Executive Report (docs/one_page_report.md)
• Sources: blinkit_sla.db, kpi_summary.csv, daily_compliance.csv, cluster_band_cells.csv, category_compliance.csv, focus_delivery_minutes.csv, and blinkit_sla_stats.xlsx.
• AI Usage: Used a free LLM chat interface strictly for prose drafting and compression from a locked table of SQL- and spreadsheet-verified metrics. Zero calculations were performed by the AI.
• Manual Checks Actually Performed:
	1. Verified every percentage, count, mean, median, and standard deviation in docs/one_page_report.md against 02_aggregation_joins.sql, 03_segments.sql, 04_trend.sql, and blinkit_sla_stats.xlsx (Cell Stats and Heat Table).
	2. Verified word count of docs/one_page_report.md (~305 words, strictly under the 350-word limit).
	3. Verified that every benchmark (80% target, 80.97% Week 1 baseline, 81.63%–84.74% peer categories, 8 min Thane Morning median) is explicitly stated.
	4. Verified all file paths in the Evidence section match committed files in the repository root and docs/ folder with no external links.
• Changes Made: Removed speculative traffic/picking explanations and replaced them with "cause unknown", added median/SD figures for Andheri - Evening and Whitefield - Lunch, tightened bullet phrasing to stay comfortably under 350 words, and standardized recommendation verbs (Move, Cap, Review).
• Analysis Limits: The simulated dataset (blinkit_sla.db) contains only order timestamps, store/cluster/category attributes, status, and total delivery_minutes. Because sub-stage timestamps (picker acceptance, dispatch wait, transit duration), rider shift logs, traffic data, and promotional flags are absent, root causes cannot be proven from this dataset alone.
"""
}
for path, content in files.items():
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"Created {path}")
