-- Invoice audit: fuel surcharge is billed as a percentage of the base rate
-- (18-27% under contract). If the base charge is inflated by a rating or
-- duplicate-charge error, the fuel percentage drops far below that range.
-- Flag invoices where fuel is under 15% of base.
SELECT shipment_id, ship_date, site_id, carrier_id, mode, weight_lb,
       base_charge, fuel_surcharge,
       round(fuel_surcharge / base_charge * 100, 1) AS fuel_pct,
       -- estimated overcharge: base implied by the fuel line at the 22.5% midpoint
       round(base_charge - fuel_surcharge / 0.225, 2) AS est_overcharge
FROM our_spend
WHERE fuel_surcharge / base_charge < 0.15
ORDER BY est_overcharge DESC;
