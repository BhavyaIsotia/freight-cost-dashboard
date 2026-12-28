-- Premium (air expedite) freight: what drives it and what it costs.
SELECT
    month,
    site_id,
    premium_reason,
    count(*)                  AS shipments,
    round(sum(total_cost), 2) AS premium_spend
FROM our_spend
WHERE mode = 'Air Expedite'
GROUP BY month, site_id, premium_reason
ORDER BY month;
