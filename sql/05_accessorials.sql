-- Accessorial charge exposure: extra fees on top of the base rate.
SELECT
    month,
    site_id,
    mode,
    carrier_id,
    accessorial_type,
    count(*)                          AS occurrences,
    round(sum(accessorial_charge), 2) AS accessorial_spend
FROM our_spend
WHERE accessorial_type IS NOT NULL AND accessorial_type <> ''
GROUP BY month, site_id, mode, carrier_id, accessorial_type
ORDER BY month, site_id;
