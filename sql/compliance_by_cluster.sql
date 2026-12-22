WITH cluster_metrics AS (
    SELECT
        city,
        cluster,
        COUNT(*) AS orders,
        SUM(CASE WHEN delivery_minutes > 10.0 THEN 1 ELSE 0 END) AS late_orders,
        ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS compliance_pct,
        1.0 * SUM(CASE WHEN delivery_minutes > 10.0 THEN 1 ELSE 0 END) / COUNT(*) AS late_rate
    FROM orders_clean
    WHERE status = 'delivered'
    GROUP BY city, cluster
)
SELECT
    city,
    cluster,
    orders,
    late_orders,
    compliance_pct,
    ROUND(100.0 * late_rate, 2) AS late_rate_pct,
    DENSE_RANK() OVER (
        PARTITION BY city
        ORDER BY late_rate DESC
    ) AS rank_worst_to_best
FROM cluster_metrics
ORDER BY city, rank_worst_to_best, cluster;
