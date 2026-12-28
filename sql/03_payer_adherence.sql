-- Freight pay adherence: shipments where Northbridge ended up paying
-- freight that the customer's shipping terms say the customer should cover.
--   Collect        -> booked on our account instead of the customer's
--   Prepaid & Add  -> we paid but never billed the customer back
SELECT
    s.shipment_id,
    s.ship_date,
    s.month,
    s.site_id,
    s.customer_id,
    c.customer_name,
    c.shipping_terms,
    s.mode,
    s.carrier_id,
    s.total_cost AS recoverable_amount,
    CASE
        WHEN c.shipping_terms = 'Collect'       THEN 'Collect shipment billed to our account'
        WHEN c.shipping_terms = 'Prepaid & Add' THEN 'Freight not billed back to customer'
    END AS exception_type
FROM shipments s
JOIN customers c USING (customer_id)
WHERE (c.shipping_terms = 'Collect' AND s.actual_payer = 'Northbridge')
   OR (c.shipping_terms = 'Prepaid & Add' AND NOT s.billed_to_customer)
ORDER BY recoverable_amount DESC;
