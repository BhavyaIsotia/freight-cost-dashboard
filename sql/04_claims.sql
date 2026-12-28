-- Freight claims by carrier, site, customer and root cause,
-- with dollar value and recovery status.
SELECT
    cl.claim_id,
    cl.filed_date,
    date_trunc('month', cl.filed_date) AS month,
    cl.carrier_id,
    ca.carrier_name,
    cl.site_id,
    cl.customer_id,
    cl.root_cause,
    cl.claim_amount,
    cl.recovered_amount,
    cl.status
FROM claims cl
JOIN carriers ca USING (carrier_id)
ORDER BY cl.filed_date;
