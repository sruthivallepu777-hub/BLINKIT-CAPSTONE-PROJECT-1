-- Question A3: Overall SLA compliance across cleaned delivered orders.
SELECT
    COUNT(*) AS delivered_orders,
    SUM(CASE WHEN delivery_minutes <= 10.0 THEN 1 ELSE 0 END) AS on_time_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS sla_pct,
    ROUND(AVG(delivery_minutes), 2) AS avg_delivery_minutes
FROM orders_clean
WHERE status = 'delivered';
