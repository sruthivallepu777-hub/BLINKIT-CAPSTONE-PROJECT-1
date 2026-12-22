WITH weekly AS (
    SELECT
        city,
        CAST(STRFTIME('%W', order_ts) AS INTEGER) AS week_num,
        delivery_minutes
    FROM orders_clean
    WHERE status = 'delivered'
)
SELECT
    CASE week_num
        WHEN 44 THEN 'Week 1'
        WHEN 45 THEN 'Week 2'
        WHEN 46 THEN 'Week 3'
        WHEN 47 THEN 'Week 4'
        ELSE 'Other (' || week_num || ')'
    END AS week_label,
    week_num,
    city,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes <= 10.0 THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS sla_pct,
    ROUND(AVG(delivery_minutes), 2) AS avg_delivery_minutes
FROM weekly
GROUP BY week_num, city
ORDER BY week_num, city;
