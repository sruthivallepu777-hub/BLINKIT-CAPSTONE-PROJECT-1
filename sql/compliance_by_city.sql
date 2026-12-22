SELECT
    city,
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes <= 10.0 THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS sla_pct,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END) - 90.0, 2) AS vs_90_target_pp,
    ROUND(AVG(delivery_minutes), 2) AS avg_delivery_minutes
FROM orders_clean
WHERE status = 'delivered'
GROUP BY city
ORDER BY city;
