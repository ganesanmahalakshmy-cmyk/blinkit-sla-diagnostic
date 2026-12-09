# Blinkit Delivery SLA Diagnostic — Weekly Operations Brief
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
