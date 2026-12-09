# Tableau Public Dashboard & Story Specification — Blinkit Delivery SLA Diagnostic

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
