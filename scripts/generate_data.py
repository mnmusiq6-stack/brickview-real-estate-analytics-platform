"""
Synthesizes the 5 raw source files referenced in the brief:
  listings_final_expanded.json, property_attributes_final_expanded.json,
  agents_cleaned.json, sales_cleaned.csv, buyers_cleaned.json

These weren't attached to the problem-statement doc / found locally, so this
generates a realistic substitute with the exact fields described, including
deliberate messiness the brief asks us to handle:
  - listings nest lat/lon under a "location" object (needs flattening)
  - dates come in mixed formats (needs standardizing)
  - booleans arrive as "Yes"/"No" strings or 0/1 (needs standardizing)
  - a slice of listings never sell (still-active inventory)
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DIR.mkdir(parents=True, exist_ok=True)

SEED = 7
rng = np.random.default_rng(SEED)

N_LISTINGS = 3000
N_AGENTS = 40

CITIES = {
    "New York": (40.7128, -74.0060, 1.35),
    "San Francisco": (37.7749, -122.4194, 1.5),
    "Los Angeles": (34.0522, -118.2437, 1.25),
    "Chicago": (41.8781, -87.6298, 0.85),
    "Austin": (30.2672, -97.7431, 0.95),
    "Seattle": (47.6062, -122.3321, 1.15),
    "Boston": (42.3601, -71.0589, 1.2),
    "Miami": (25.7617, -80.1918, 1.05),
    "Denver": (39.7392, -104.9903, 0.9),
    "Atlanta": (33.7490, -84.3880, 0.75),
}
PROPERTY_TYPES = ["Apartment", "Villa", "Condo", "Townhouse", "Studio"]
FURNISHING = ["Furnished", "Semi-Furnished", "Unfurnished"]
BUYER_TYPES = ["Investor", "End User"]
PAYMENT_MODES = ["Cash", "UPI", "Bank Transfer", "Cheque"]
LOAN_PROVIDERS = ["Chase", "Wells Fargo", "Bank of America", "Citi", "Local Credit Union"]


def rand_date(start_year=2021, end_year=2026, fmt="iso"):
    start = pd.Timestamp(f"{start_year}-01-01")
    end = pd.Timestamp(f"{end_year}-06-30")
    days = rng.integers(0, (end - start).days)
    d = start + pd.Timedelta(days=int(days))
    if fmt == "iso":
        return d.strftime("%Y-%m-%d")
    if fmt == "us":
        return d.strftime("%m/%d/%Y")
    if fmt == "text":
        return d.strftime("%d %b %Y")
    return d.strftime("%Y-%m-%d")


# ---------------------------------------------------------------- agents ----
agent_ids = [f"AGT{1000+i}" for i in range(N_AGENTS)]
agents = []
for aid in agent_ids:
    experience = int(rng.integers(1, 21))
    deals_closed = int(rng.integers(5, 30) + experience * rng.integers(2, 6))
    agents.append({
        "Agent_ID": aid,
        "Name": f"Agent {aid[-4:]}",
        "Phone": f"+1-{rng.integers(200,999)}-{rng.integers(200,999)}-{rng.integers(1000,9999)}",
        "Email": f"{aid.lower()}@brickview-realty.com",
        "Commission_Rate": round(float(rng.uniform(1.5, 4.0)), 2),
        "Deals_Closed": deals_closed,
        "Rating": round(float(np.clip(rng.normal(4.2, 0.5), 2.5, 5.0)), 1),
        "Experience_Years": experience,
        "Avg_Closing_Days": int(np.clip(rng.normal(45 - experience, 10), 10, 120)),
    })
with open(RAW_DIR / "agents_cleaned.json", "w") as f:
    json.dump(agents, f, indent=2)

# -------------------------------------------------------------- listings ----
city_names = list(CITIES.keys())
listings = []
for i in range(N_LISTINGS):
    city = rng.choice(city_names)
    lat_base, lon_base, price_mult = CITIES[city]
    ptype = rng.choice(PROPERTY_TYPES, p=[0.4, 0.15, 0.25, 0.15, 0.05])
    area = float(np.clip(rng.normal({"Apartment": 950, "Villa": 2400, "Condo": 1100,
                                      "Townhouse": 1700, "Studio": 550}[ptype], 250), 350, 4500))
    base_pps = rng.uniform(180, 420) * price_mult
    price = round(area * base_pps, 2)
    date_fmt = rng.choice(["iso", "us", "text"], p=[0.6, 0.25, 0.15])
    listings.append({
        "Listing_ID": f"LST{100000+i}",
        "City": city,
        "Property_Type": ptype,
        "Price": price,
        "Area_sqft": round(area, 1),
        "Agent_ID": rng.choice(agent_ids),
        "Listed_Date": rand_date(2022, 2026, date_fmt),
        "location": {
            "latitude": round(lat_base + rng.uniform(-0.15, 0.15), 5),
            "longitude": round(lon_base + rng.uniform(-0.15, 0.15), 5),
        },
    })
with open(RAW_DIR / "listings_final_expanded.json", "w") as f:
    json.dump(listings, f, indent=2)

# ------------------------------------------------------- property_attributes
attributes = []
for i, lst in enumerate(listings):
    ptype = lst["Property_Type"]
    bedrooms = {"Studio": 0, "Apartment": rng.integers(1, 4), "Condo": rng.integers(1, 4),
                "Townhouse": rng.integers(2, 5), "Villa": rng.integers(3, 6)}[ptype]
    bedrooms = int(bedrooms) if not isinstance(bedrooms, int) else bedrooms
    total_floors = int(rng.integers(1, 35))
    is_rented_raw = rng.choice(["Yes", "No", 1, 0], p=[0.2, 0.2, 0.3, 0.3])
    attributes.append({
        "Attribute_ID": f"ATT{100000+i}",
        "Listing_ID": lst["Listing_ID"],
        "Bedrooms": bedrooms,
        "Bathrooms": int(max(1, bedrooms + rng.integers(-1, 2))),
        "Floor_Number": int(rng.integers(0, total_floors + 1)),
        "Total_Floors": total_floors,
        "Year_Built": int(rng.integers(1980, 2026)),
        "Is_Rented": is_rented_raw if isinstance(is_rented_raw, str) else int(is_rented_raw),
        "Tenant_Count": int(rng.integers(0, 5)) if is_rented_raw in ("Yes", 1) else 0,
        "Furnishing_Status": rng.choice(FURNISHING),
        "Metro_Distance_Km": round(float(rng.uniform(0.1, 15.0)), 2),
        "Parking_Available": rng.choice(["Yes", "No"]),
        "Power_Backup": rng.choice(["Yes", "No"]),
    })
with open(RAW_DIR / "property_attributes_final_expanded.json", "w") as f:
    json.dump(attributes, f, indent=2)

# ------------------------------------------------------------------- sales --
sale_rows = []
sale_counter = 0
for lst in listings:
    if rng.random() < 0.68:  # ~68% of listings have sold
        listed_date = pd.to_datetime(
            lst["Listed_Date"], format="mixed", dayfirst=False, errors="coerce"
        )
        days_on_market = int(np.clip(rng.exponential(45), 3, 400))
        sale_date = listed_date + pd.Timedelta(days=days_on_market)
        price_ratio = float(np.clip(rng.normal(0.98, 0.06), 0.8, 1.15))
        sale_rows.append({
            "Sale_ID": f"SLE{200000+sale_counter}",
            "Listing_ID": lst["Listing_ID"],
            "Sale_Date": sale_date.strftime("%Y-%m-%d"),
            "Sale_Price": round(lst["Price"] * price_ratio, 2),
            "Days_On_Market": days_on_market,
        })
        sale_counter += 1
sales_df = pd.DataFrame(sale_rows)
sales_df.to_csv(RAW_DIR / "sales_cleaned.csv", index=False)

# ------------------------------------------------------------------ buyers --
buyers = []
for i, sale in enumerate(sale_rows):
    buyer_type = rng.choice(BUYER_TYPES, p=[0.35, 0.65])
    loan_taken = rng.choice(["Yes", "No"], p=[0.6, 0.4])
    buyers.append({
        "Buyer_ID": f"BYR{300000+i}",
        "Sale_ID": sale["Sale_ID"],
        "Buyer_Type": buyer_type,
        "Payment_Mode": rng.choice(PAYMENT_MODES, p=[0.1, 0.15, 0.6, 0.15]),
        "Loan_Taken": loan_taken,
        "Loan_Provider": rng.choice(LOAN_PROVIDERS) if loan_taken == "Yes" else None,
        "Loan_Amount": round(float(sale["Sale_Price"] * rng.uniform(0.5, 0.85)), 2) if loan_taken == "Yes" else 0,
    })
with open(RAW_DIR / "buyers_cleaned.json", "w") as f:
    json.dump(buyers, f, indent=2)

print(f"Agents: {len(agents)}")
print(f"Listings: {len(listings)}")
print(f"Property attributes: {len(attributes)}")
print(f"Sales: {len(sale_rows)} ({len(sale_rows)/len(listings):.1%} of listings sold)")
print(f"Buyers: {len(buyers)}")
print(f"Raw files written to {RAW_DIR}")
