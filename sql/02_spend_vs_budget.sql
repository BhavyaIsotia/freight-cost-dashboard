-- Freight spend vs budget by month, site and mode.
-- Budget variance = actual - budget (positive = over plan).
SELECT
    b.month,
    b.site_id,
    b.mode,
    round(coalesce(sum(s.total_cost), 0), 2)                 AS actual_spend,
    b.budget_amount,
    round(coalesce(sum(s.total_cost), 0) - b.budget_amount, 2) AS variance,
    count(s.shipment_id)                                      AS shipments,
    coalesce(sum(s.weight_lb), 0)                             AS weight_lb
FROM budget b
LEFT JOIN our_spend s
       ON s.month = b.month AND s.site_id = b.site_id AND s.mode = b.mode
GROUP BY b.month, b.site_id, b.mode, b.budget_amount
ORDER BY b.month, b.site_id, b.mode;
