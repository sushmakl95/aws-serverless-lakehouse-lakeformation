-- Athena workgroup queries referenced by the Step Functions state machines and Superset.

-- Q1: refresh materialized view for sales 360
INSERT INTO gold.mv_sales_360
SELECT ds, country, sum(orders) AS orders, sum(gmv) AS gmv, sum(unique_customers) AS unique_customers
FROM gold.orders_daily
WHERE ds = current_date
GROUP BY ds, country;

-- Q2: daily anomaly detector (for GX expectations)
SELECT ds,
       country,
       gmv,
       avg(gmv) OVER (PARTITION BY country ORDER BY ds ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING) AS avg_7d,
       CASE WHEN gmv < 0.5 * avg(gmv) OVER (PARTITION BY country ORDER BY ds ROWS BETWEEN 7 PRECEDING AND 1 PRECEDING)
            THEN 'ANOMALY' ELSE 'OK' END AS status
FROM gold.orders_daily
WHERE ds >= current_date - INTERVAL '30' DAY;

-- Q3: time travel — compare two snapshots
SELECT 'now' AS epoch, count(*) FROM silver.orders
UNION ALL
SELECT 'snap_prev', count(*) FROM silver.orders FOR SYSTEM_VERSION AS OF 8675309;
