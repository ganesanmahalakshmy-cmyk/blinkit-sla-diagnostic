# Project Requirements & KPI Definition — Blinkit Delivery SLA Diagnostic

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
