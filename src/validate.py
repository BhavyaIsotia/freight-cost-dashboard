"""
Data quality checks run before any reporting. A report is only as good as
the data underneath it, so these fail loudly instead of quietly.

Run:  python src/validate.py
"""
import sys
import duckdb

con = duckdb.connect()
con.execute(open("sql/01_views.sql").read())

checks = {
    "shipment IDs are unique":
        "SELECT count(*) - count(DISTINCT shipment_id) FROM shipments",
    "no negative or zero charges":
        "SELECT count(*) FROM shipments WHERE base_charge <= 0 OR total_cost <= 0",
    "total = base + fuel + accessorials (to the cent)":
        "SELECT count(*) FROM shipments WHERE abs(total_cost - (base_charge + fuel_surcharge + accessorial_charge)) > 0.01",
    "every shipment has a known carrier, site and customer":
        """SELECT count(*) FROM shipments s
           LEFT JOIN carriers c USING (carrier_id) LEFT JOIN sites t USING (site_id)
           LEFT JOIN customers u USING (customer_id)
           WHERE c.carrier_id IS NULL OR t.site_id IS NULL OR u.customer_id IS NULL""",
    "carrier matches the shipment's mode":
        "SELECT count(*) FROM shipments s JOIN carriers c USING (carrier_id) WHERE s.mode <> c.mode",
    "every claim points to a real shipment":
        "SELECT count(*) FROM claims c LEFT JOIN shipments s USING (shipment_id) WHERE s.shipment_id IS NULL",
    "recovered amount never exceeds the claim":
        "SELECT count(*) FROM claims WHERE recovered_amount > claim_amount + 0.01",
    "claims are filed after the ship date":
        "SELECT count(*) FROM claims c JOIN shipments s USING (shipment_id) WHERE c.filed_date < s.ship_date",
}

failed = 0
for name, sql in checks.items():
    bad = con.execute(sql).fetchone()[0]
    print(f"{'PASS' if bad == 0 else 'FAIL'}  {name}" + ("" if bad == 0 else f"  ({bad} rows)"))
    failed += bad > 0

sys.exit(1 if failed else 0)
