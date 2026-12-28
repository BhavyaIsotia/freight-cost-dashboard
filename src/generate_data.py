"""
Generate a simulated 12-month freight dataset for a fictional medical-device
distributor ("Northbridge Medical Supply").

Every company, carrier and customer name here is made up. The patterns
(seasonal volume, premium air freight, accessorial fees, claims, payer
mistakes) are modeled on how freight data usually looks, so the analysis
has realistic problems to find.

Run:  python src/generate_data.py
Out:  data/raw/*.csv
"""
from pathlib import Path
import numpy as np
import pandas as pd

rng = np.random.default_rng(2026)
OUT = Path(__file__).resolve().parents[1] / "data" / "raw"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- dimensions
sites = pd.DataFrame({
    "site_id": ["SOM", "ELK", "MEM", "REN"],
    "site_name": ["Somerset, NJ DC", "Elkton, MD Plant", "Memphis, TN DC", "Reno, NV DC"],
    "volume_share": [0.34, 0.18, 0.30, 0.18],
})

carriers = pd.DataFrame({
    "carrier_id": ["SPX", "KFR", "BLT", "ATL", "SKY"],
    "carrier_name": ["Summit Parcel", "Keystone Freight", "BlueLine LTL", "Atlas Truckload", "SkyBridge Air"],
    "mode": ["Parcel", "LTL", "LTL", "FTL", "Air Expedite"],
})

# Shipping terms decide who should pay the carrier:
#   Prepaid         -> we pay and absorb the cost
#   Prepaid & Add   -> we pay, then bill the customer
#   Collect         -> the customer pays the carrier directly
terms = ["Prepaid", "Prepaid & Add", "Collect"]
n_cust = 40
customers = pd.DataFrame({
    "customer_id": [f"C{i:03d}" for i in range(1, n_cust + 1)],
    "customer_name": [f"{a} {b}" for a, b in zip(
        rng.choice(["Mercy", "Lakeview", "St. Anne", "Riverside", "Summit", "Valley", "Harbor",
                    "Pinecrest", "Northgate", "Cedar"], n_cust),
        rng.choice(["Health", "Medical Center", "Surgical", "Hospital", "Health Partners",
                    "Clinics", "Specialty Care"], n_cust))],
    "shipping_terms": rng.choice(terms, n_cust, p=[0.45, 0.30, 0.25]),
    "region": rng.choice(["Northeast", "Southeast", "Midwest", "West"], n_cust),
})
customers["customer_name"] = customers["customer_name"] + " (" + customers["customer_id"] + ")"

# ---------------------------------------------------------------- shipments
days = pd.date_range("2026-01-01", "2026-12-31", freq="D")
weekday = days[days.weekday < 5]
# Seasonality: busier in Q4 (budget flush at hospitals), dip in July/August
season = {1: .92, 2: .95, 3: 1.0, 4: 1.0, 5: 1.02, 6: 1.0, 7: .9, 8: .88, 9: 1.03, 10: 1.08, 11: 1.15, 12: 1.12}
weights = np.array([season[d.month] for d in weekday]); weights /= weights.sum()

N = 18000
ship_date = rng.choice(weekday, N, p=weights)
site = rng.choice(sites.site_id, N, p=sites.volume_share)
cust = rng.choice(customers.customer_id, N)
mode = rng.choice(["Parcel", "LTL", "FTL", "Air Expedite"], N, p=[0.48, 0.34, 0.12, 0.06])

df = pd.DataFrame({"ship_date": pd.to_datetime(ship_date), "site_id": site,
                   "customer_id": cust, "mode": mode})
df = df.sort_values("ship_date").reset_index(drop=True)
df.insert(0, "shipment_id", [f"S{i:06d}" for i in range(1, N + 1)])

# Premium air freight spikes in Nov-Dec when production runs late
q4 = df.ship_date.dt.month.isin([11, 12])
bump = q4 & (df["mode"].isin(["LTL", "Parcel"])) & (rng.random(N) < 0.06)
df.loc[bump, "mode"] = "Air Expedite"

def pick_carrier(m):
    if m == "LTL":
        return rng.choice(["KFR", "BLT"], p=[0.55, 0.45])
    return {"Parcel": "SPX", "FTL": "ATL", "Air Expedite": "SKY"}[m]
df["carrier_id"] = [pick_carrier(m) for m in df["mode"]]

# Weight and distance by mode
w_rng = {"Parcel": (5, 140), "LTL": (300, 6500), "FTL": (18000, 42000), "Air Expedite": (20, 900)}
df["weight_lb"] = [round(rng.uniform(*w_rng[m])) for m in df["mode"]]
df["miles"] = rng.integers(60, 2600, N)

# Base rate (cost per lb-mile style), fuel surcharge
rate = {"Parcel": 0.0042, "LTL": 0.00021, "FTL": 0.000052, "Air Expedite": 0.0029}
minimum = {"Parcel": 9.5, "LTL": 145, "FTL": 950, "Air Expedite": 210}
base = np.array([max(minimum[m], rate[m] * w * mi ** 0.85) for m, w, mi in
                 zip(df["mode"], df.weight_lb, df.miles)])
df["base_charge"] = (base * rng.normal(1, 0.08, N)).round(2)
df["fuel_surcharge"] = (df.base_charge * rng.uniform(0.18, 0.27, N)).round(2)

# Premium reason for expedited shipments
df["premium_reason"] = np.where(df["mode"] == "Air Expedite",
    rng.choice(["Late production", "Customer rush order", "Stockout recovery", "Missed truck"],
               N, p=[0.38, 0.27, 0.22, 0.13]), "")

# Accessorials: liftgate/residential on LTL & parcel, detention on FTL/LTL.
acc_type = np.array([""] * N, dtype=object)
acc_amt = np.zeros(N)
for i, (m, s, d) in enumerate(zip(df["mode"], df.site_id, df.ship_date)):
    if m in ("LTL", "FTL"):
        det_p = 0.05
        if s == "REN" and d.month in (7, 8, 9):   # dock congestion at Reno in Q3
            det_p = 0.24
        r = rng.random()
        if r < det_p:
            acc_type[i], acc_amt[i] = "Detention", rng.uniform(75, 420)
        elif r < det_p + 0.09:
            acc_type[i], acc_amt[i] = "Liftgate", rng.uniform(45, 110)
        elif r < det_p + 0.12:
            acc_type[i], acc_amt[i] = "Inside delivery", rng.uniform(60, 180)
        elif r < det_p + 0.14:
            acc_type[i], acc_amt[i] = "Redelivery", rng.uniform(90, 260)
    elif m == "Parcel" and rng.random() < 0.07:
        acc_type[i], acc_amt[i] = rng.choice(["Address correction", "Residential"]), rng.uniform(12, 24)
df["accessorial_type"] = acc_type
df["accessorial_charge"] = acc_amt.round(2)
df["total_cost"] = (df.base_charge + df.fuel_surcharge + df.accessorial_charge).round(2)

# Who SHOULD pay vs who DID pay
df = df.merge(customers[["customer_id", "shipping_terms"]], on="customer_id")
df["contracted_payer"] = np.where(df.shipping_terms == "Collect", "Customer", "Northbridge")
df["actual_payer"] = df["contracted_payer"]
df["billed_to_customer"] = df.shipping_terms == "Prepaid & Add"

# Mistakes: some Collect shipments get booked on our account, and some
# Prepaid & Add shipments never get billed back. A few customers are worse.
sloppy = set(rng.choice(customers.customer_id, 5, replace=False))
p_err = np.where(df.customer_id.isin(sloppy), 0.22, 0.04)
collect_err = (df.shipping_terms == "Collect") & (rng.random(len(df)) < p_err)
df.loc[collect_err, "actual_payer"] = "Northbridge"
add_err = (df.shipping_terms == "Prepaid & Add") & (rng.random(len(df)) < p_err * 0.8)
df.loc[add_err, "billed_to_customer"] = False
df = df.drop(columns="shipping_terms").sort_values("shipment_id").reset_index(drop=True)

# Invoice errors: a handful of duplicated/overcharged invoices to find
dup = rng.choice(len(df), 25, replace=False)
df.loc[dup, "base_charge"] = (df.loc[dup, "base_charge"] * rng.uniform(2.5, 4, 25)).round(2)
df["total_cost"] = (df.base_charge + df.fuel_surcharge + df.accessorial_charge).round(2)

# ---------------------------------------------------------------- claims
we_paid = df[df.actual_payer == "Northbridge"]
claim_p = np.where((we_paid.carrier_id == "BLT") & (we_paid.site_id == "MEM"), 0.07, 0.012)
claimed = we_paid[rng.random(len(we_paid)) < claim_p].copy()
causes = ["Damage", "Shortage", "Loss", "Temperature excursion", "Concealed damage"]
claimed["root_cause"] = [rng.choice(causes, p=[.55, .15, .08, .07, .15]) if c == "BLT"
                         else rng.choice(causes, p=[.35, .25, .15, .1, .15]) for c in claimed.carrier_id]
claimed["claim_amount"] = (rng.lognormal(6.4, 0.8, len(claimed))).round(2)
claimed["filed_date"] = claimed.ship_date + pd.to_timedelta(rng.integers(3, 30, len(claimed)), "D")
status = rng.choice(["Paid", "Partially paid", "Denied", "Open"], len(claimed), p=[.45, .2, .15, .2])
late_filed = claimed.filed_date > pd.Timestamp("2026-11-30")
status[late_filed.to_numpy()] = "Open"
claimed["status"] = status
frac = np.select([claimed.status == "Paid", claimed.status == "Partially paid"],
                 [1.0, rng.uniform(.3, .7, len(claimed))], 0.0)
claimed["recovered_amount"] = (claimed.claim_amount * frac).round(2)
claims = claimed[["shipment_id", "filed_date", "carrier_id", "site_id", "customer_id", "root_cause",
                  "claim_amount", "status", "recovered_amount"]].reset_index(drop=True)
claims.insert(0, "claim_id", [f"CL{i:05d}" for i in range(1, len(claims) + 1)])

# ---------------------------------------------------------------- budget
# Plan = last year's run-rate per site & mode, set a little below actuals
actual = (df[df.actual_payer == "Northbridge"]
          .assign(month=df.ship_date.dt.to_period("M").dt.to_timestamp())
          .groupby(["month", "site_id", "mode"], as_index=False).total_cost.sum())
plan_mult = {"Parcel": 1.02, "LTL": 0.98, "FTL": 1.0, "Air Expedite": 0.62}
budget = actual.copy()
smooth = budget.groupby(["site_id", "mode"]).total_cost.transform("mean")
budget["budget_amount"] = (smooth * budget["mode"].map(plan_mult) *
                           budget.month.dt.month.map(season) / np.mean(list(season.values()))).round(0)
budget = budget.drop(columns="total_cost")

# ---------------------------------------------------------------- write
for name, frame in {"shipments": df, "claims": claims, "budget": budget, "sites": sites.drop(columns="volume_share"),
                    "carriers": carriers, "customers": customers}.items():
    frame.to_csv(OUT / f"{name}.csv", index=False)
    print(f"{name:10s} {len(frame):>6,} rows")
