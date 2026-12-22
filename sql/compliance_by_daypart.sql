WITH dayparted AS (
    SELECT
        CAST(STRFTIME('%H', order_ts) AS INTEGER) AS hour_num,
        delivery_minutes
    FROM orders_clean
    WHERE status = 'delivered'
)
SELECT
    CASE
        WHEN hour_num BETWEEN 7 AND 10 THEN 'Morning'
        WHEN hour_num BETWEEN 11 AND 14 THEN 'Midday'
        WHEN hour_num BETWEEN 15 AND 18 THEN 'Afternoon'
        WHEN hour_num BETWEEN 19 AND 21 THEN 'Evening'
        WHEN hour_num BETWEEN 22 AND 23 THEN 'Night'
        ELSE 'Other'
    END AS day_part,
    COUNT(*) AS orders,
    SUM(CASE WHEN delivery_minutes > 10.0 THEN 1 ELSE 0 END) AS late_orders,
    ROUND(100.0 * AVG(CASE WHEN delivery_minutes <= 10.0 THEN 1.0 ELSE 0.0 END), 2) AS compliance_pct
FROM dayparted
WHERE hour_num BETWEEN 7 AND 23
GROUP BY
    CASE
        WHEN hour_num BETWEEN 7 AND 10 THEN 1
        WHEN hour_num BETWEEN 11 AND 14 THEN 2
        WHEN hour_num BETWEEN 15 AND 18 THEN 3
        WHEN hour_num BETWEEN 19 AND 21 THEN 4
        WHEN hour_num BETWEEN 22 AND 23 THEN 5
        ELSE 6
    END,
    day_part
ORDER BY
    CASE
        WHEN hour_num BETWEEN 7 AND 10 THEN 1
        WHEN hour_num BETWEEN 11 AND 14 THEN 2
        WHEN hour_num BETWEEN 15 AND 18 THEN 3
        WHEN hour_num BETWEEN 19 AND 21 THEN 4
        WHEN hour_num BETWEEN 22 AND 23 THEN 5
        ELSE 6
    END;
