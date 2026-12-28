# Freight Cost and Claims Dashboard

An end-to-end freight analytics project: simulated shipment, invoice and claims data, SQL analysis in DuckDB, automated data-quality checks, and an interactive dashboard for transportation and finance leaders.

![Dashboard screenshot](docs/dashboard.png)

**[Live dashboard](https://freight-dashboard-bhavya.vercel.app/)** · Python · SQL (DuckDB) · Chart.js

> **About the data:** real freight invoices and claims aren't public, so this project uses a simulated 12-month dataset for **Northbridge Medical Supply**, a fictional medical-device distributor. Every company, carrier and customer is made up. The data is built to reflect common freight patterns, such as Q4 volume peaks, premium air freight when production runs late, accessorial fees, carrier claims and billing mistakes, so the analysis has realistic problems to find.

## The business questions

A transportation analyst supporting logistics, finance and customer operations gets asked:

| Question | Where it's answered |
|---|---|
| Are we over our freight budget, and where? | Spend vs budget by month, site and mode |
| Are we paying freight that customers should pay? | Freight pay adherence: shipping terms vs actual payer |
| Which carriers cause the most damage and loss? | Claims per 1,000 shipments by carrier and root cause |
| How much of our claim money do we get back? | Recovery rate on closed claims, open claim dollars |
| What hidden fees are we paying? | Accessorial charges by type, site and month |
| Why are we paying for expensive air freight? | Premium freight by reason and month |
| Are carriers overbilling us? | Invoice audit on fuel surcharge vs base rate |

## What the analysis found

Across 18,000 shipments and $6.5M in freight spend:

- **Spend is 5.3% over budget**, driven mostly by premium air freight. December is the worst month, at about $121K over plan.
- **$221K is recoverable** across 517 shipments where Northbridge paid freight the customer's terms say the customer should pay. The top 5 customers account for about half, so fixing their account setup is the fastest win.
- **BlueLine LTL files 26 claims per 1,000 shipments**, about 2.3x the other carriers, and over half its claims are damage out of the Memphis DC.
- **Detention fees at Reno spike in July to September**, pointing to a dock appointment problem.
- **Late production drives the most premium air freight**, and November and December alone are 27% of the year's premium spend.
- **19 invoices look overbilled**: their fuel surcharge is under 15% of the base rate when the contract range is 18 to 27%, about $20K in likely overcharges.

## How it works

```
src/generate_data.py   builds the simulated dataset        -> data/raw/*.csv
src/validate.py        runs 8 data-quality checks           (fails loudly on bad data)
sql/*.sql              one file per business question       (DuckDB SQL)
src/build_metrics.py   runs the SQL, writes dashboard data  -> dashboard/data.js
dashboard/index.html   interactive dashboard, filter by site and mode
```

**Data model:** `shipments` is the fact table (one row per shipment, with base, fuel and accessorial charges, contracted vs actual payer). It joins to `customers` (shipping terms), `carriers`, `sites`, `claims` and a monthly `budget` by site and mode.

**Key logic**
- *Recoverable freight:* a `Collect` customer's shipment billed to our account, or a `Prepaid & Add` shipment never billed back to the customer (`sql/03_payer_adherence.sql`).
- *Claim rate:* claims divided by shipments per carrier, so a big carrier isn't penalized for volume.
- *Invoice audit:* fuel surcharge is a percentage of the base rate, so an inflated base rate shows up as an unusually low fuel percentage (`sql/06_invoice_anomalies.sql`).

**Data-quality checks** (`src/validate.py`): unique shipment IDs, no zero or negative charges, totals equal base + fuel + accessorials to the cent, every shipment maps to a known carrier, site and customer, carrier matches mode, every claim maps to a shipment, recoveries never exceed the claim, and claims are filed after the ship date.

## Run it

```bash
pip install -r requirements.txt
python src/generate_data.py
python src/validate.py
python src/build_metrics.py
python -m http.server 8000      # then open http://localhost:8000/dashboard/
```

## What I'd add next

- A Power BI version on the same star schema, with DAX measures for budget variance and recovery rate
- A monthly freight spend report package for leadership, exported automatically
- Landed cost and duty analysis for imported components
