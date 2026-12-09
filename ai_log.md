# AI-Assisted Workflow & Validation Log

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
