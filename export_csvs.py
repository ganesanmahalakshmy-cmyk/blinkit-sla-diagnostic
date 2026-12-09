import sqlite3
import csv

conn = sqlite3.connect("blinkit_sla.db")
cur = conn.cursor()

def export_query(filename, query):
    cur.execute(query)
    headers = [desc[0] for desc in cur.description]
    rows = cur.fetchall()
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        writer.writerows(rows)
    print(f"Exported {filename}: {len(rows)} rows")

export_query("cluster_band_cells.csv", """
WITH cell_metrics AS (
    SELECT
        d.city, d.cluster, h.band,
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
    city, cluster, band, cell_label, delivered_orders,
    within_sla_orders, compliance_pct, avg_minutes,
    RANK() OVER (ORDER BY compliance_pct ASC) AS rank_overall
FROM cell_metrics
ORDER BY rank_overall ASC;
""")

export_query("daily_compliance.csv", """
SELECT
    order_date,
    COUNT(delivery_minutes) AS delivered_orders,
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS compliance_pct
FROM orders
WHERE delivery_minutes IS NOT NULL
GROUP BY order_date
ORDER BY order_date ASC;
""")

export_query("category_compliance.csv", """
SELECT
    category,
    COUNT(delivery_minutes) AS delivered_orders,
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS compliance_pct
FROM orders
WHERE delivery_minutes IS NOT NULL
GROUP BY category
ORDER BY compliance_pct ASC;
""")

export_query("kpi_summary.csv", """
SELECT
    ROUND(SUM(within_sla) * 100.0 / COUNT(delivery_minutes), 2) AS overall_compliance_pct,
    ROUND(SUM(CASE WHEN order_date BETWEEN '2026-10-05' AND '2026-10-11' THEN within_sla ELSE 0 END) * 100.0 /
          COUNT(CASE WHEN order_date BETWEEN '2026-10-05' AND '2026-10-11' THEN delivery_minutes END), 2) AS first_7_days_pct,
    ROUND(SUM(CASE WHEN order_date BETWEEN '2026-10-26' AND '2026-11-01' THEN within_sla ELSE 0 END) * 100.0 /
          COUNT(CASE WHEN order_date BETWEEN '2026-10-26' AND '2026-11-01' THEN delivery_minutes END), 2) AS last_7_days_pct
FROM orders
WHERE delivery_minutes IS NOT NULL;
""")

export_query("focus_delivery_minutes.csv", """
SELECT
    o.order_id, d.city, d.cluster, h.band, o.delivery_minutes
FROM orders o
INNER JOIN dark_stores d ON o.store_id = d.store_id
INNER JOIN hour_bands h ON STRFTIME('%H', o.order_ts) = h.hour_text
WHERE o.delivery_minutes IS NOT NULL
  AND ((d.cluster = 'Andheri' AND h.band = 'Evening')
    OR (d.cluster = 'Whitefield' AND h.band = 'Lunch')
    OR (d.cluster = 'Thane' AND h.band = 'Morning'))
ORDER BY d.cluster ASC, h.band ASC, o.order_id ASC;
""")

conn.close()
