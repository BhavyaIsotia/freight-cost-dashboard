"""
Run every SQL analysis and write the results the dashboard reads.

Run:  python src/build_metrics.py
Out:  dashboard/data.js  (loaded by dashboard/index.html)
"""
import json
from pathlib import Path
import duckdb

ROOT = Path(__file__).resolve().parents[1]
con = duckdb.connect()
con.execute((ROOT / "sql/01_views.sql").read_text())


def run(name, extra=""):
    sql = (ROOT / f"sql/{name}.sql").read_text().rstrip().rstrip(";")
    df = con.execute(f"SELECT * FROM ({sql}) {extra}").df()
    for col in df.columns:                       # dates -> 'YYYY-MM-DD' strings
        if "date" in str(df[col].dtype) or col == "month":
            df[col] = df[col].astype(str).str[:10]
    return df.to_dict(orient="records")


# Spend by month / site / mode / carrier, so the page can filter and regroup
spend = con.execute("""
    SELECT strftime(month, '%Y-%m-%d') AS month, site_id, mode, carrier_id,
           count(*) AS shipments, round(sum(total_cost), 2) AS spend,
           round(sum(accessorial_charge), 2) AS accessorials, sum(weight_lb) AS weight_lb
    FROM our_spend GROUP BY ALL ORDER BY month
""").df().to_dict(orient="records")

budget = con.execute("""
    SELECT strftime(month, '%Y-%m-%d') AS month, site_id, mode, budget_amount
    FROM budget ORDER BY month
""").df().to_dict(orient="records")

data = {
    "spend": spend,
    "budget": budget,
    "payer_exceptions": run("03_payer_adherence"),
    "claims": run("04_claims"),
    "accessorials": run("05_accessorials"),
    "invoice_flags": run("06_invoice_anomalies"),
    "premium": run("07_premium_freight"),
    "carriers": con.execute("SELECT * FROM carriers").df().to_dict(orient="records"),
    "sites": con.execute("SELECT * FROM sites").df().to_dict(orient="records"),
}

out = ROOT / "dashboard/data.js"
out.parent.mkdir(exist_ok=True)
out.write_text("window.DATA = " + json.dumps(data, default=str) + ";\n")
print(f"wrote {out.relative_to(ROOT)} ({out.stat().st_size / 1024:.0f} KB)")

# Headline numbers, printed so they can be checked against the dashboard
tot = sum(r["spend"] for r in spend)
bud = sum(r["budget_amount"] for r in budget)
rec = sum(r["recoverable_amount"] for r in data["payer_exceptions"])
print(f"Freight spend   ${tot:,.0f}  vs budget ${bud:,.0f}  ({(tot - bud) / bud:+.1%})")
print(f"Recoverable     ${rec:,.0f} across {len(data['payer_exceptions'])} shipments")
print(f"Invoice flags   {len(data['invoice_flags'])}")
