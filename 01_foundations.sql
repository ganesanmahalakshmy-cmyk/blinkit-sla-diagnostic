-- (a) WHERE — stores in Mumbai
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
