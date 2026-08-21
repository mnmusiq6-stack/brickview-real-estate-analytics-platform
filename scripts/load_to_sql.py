"""
Data Preparation + Database Creation (brief steps 1-2).

- Reads the raw JSON/CSV files
- Flattens the nested `location` object in listings
- Standardizes dates (mixed formats -> ISO), booleans ("Yes"/"No"/0/1 -> 0/1)
- Loads into a normalized SQLite schema (listings, property_attributes,
  agents, sales, buyers) with foreign keys, indexes, and two convenience views
"""

import json
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
DB_PATH = PROJECT_ROOT / "db" / "brickview.db"
DB_PATH.parent.mkdir(exist_ok=True)


def to_bool_int(val):
    if isinstance(val, str):
        return 1 if val.strip().lower() == "yes" else 0
    return int(bool(val))


def standardize_date(series):
    return pd.to_datetime(series, format="mixed", dayfirst=False, errors="coerce").dt.strftime("%Y-%m-%d")


# --------------------------------------------------------------- listings ---
with open(RAW_DIR / "listings_final_expanded.json") as f:
    listings_raw = json.load(f)
listings = pd.json_normalize(listings_raw, sep="_")  # flattens location_latitude / location_longitude
listings = listings.rename(columns={"location_latitude": "Latitude", "location_longitude": "Longitude"})
listings["Listed_Date"] = standardize_date(listings["Listed_Date"])
listings["Price"] = listings["Price"].astype(float)
listings["Area_sqft"] = listings["Area_sqft"].astype(float)

# --------------------------------------------------------- property_attributes
with open(RAW_DIR / "property_attributes_final_expanded.json") as f:
    attrs_raw = json.load(f)
attrs = pd.DataFrame(attrs_raw)
attrs["Is_Rented"] = attrs["Is_Rented"].apply(to_bool_int)
attrs["Parking_Available"] = attrs["Parking_Available"].apply(to_bool_int)
attrs["Power_Backup"] = attrs["Power_Backup"].apply(to_bool_int)

# ------------------------------------------------------------------ agents --
with open(RAW_DIR / "agents_cleaned.json") as f:
    agents = pd.DataFrame(json.load(f))

# ------------------------------------------------------------------- sales --
sales = pd.read_csv(RAW_DIR / "sales_cleaned.csv")
sales["Sale_Date"] = standardize_date(sales["Sale_Date"])
sales.insert(0, "Sale_ID", sales.pop("Sale_ID"))

# ------------------------------------------------------------------ buyers --
with open(RAW_DIR / "buyers_cleaned.json") as f:
    buyers_raw = json.load(f)
buyers = pd.DataFrame(buyers_raw)
buyers["Loan_Taken"] = buyers["Loan_Taken"].apply(to_bool_int)
buyers["Loan_Amount"] = buyers["Loan_Amount"].fillna(0)
buyers["Loan_Provider"] = buyers["Loan_Provider"].fillna("N/A")

# ------------------------------------------------------------ load to SQLite
if DB_PATH.exists():
    DB_PATH.unlink()

conn = sqlite3.connect(DB_PATH)
conn.execute("PRAGMA foreign_keys = ON")

conn.executescript("""
CREATE TABLE agents (
    Agent_ID TEXT PRIMARY KEY,
    Name TEXT NOT NULL,
    Phone TEXT,
    Email TEXT,
    Commission_Rate REAL,
    Deals_Closed INTEGER,
    Rating REAL,
    Experience_Years INTEGER,
    Avg_Closing_Days INTEGER
);

CREATE TABLE listings (
    Listing_ID TEXT PRIMARY KEY,
    City TEXT NOT NULL,
    Property_Type TEXT NOT NULL,
    Price REAL NOT NULL,
    Area_sqft REAL NOT NULL,
    Agent_ID TEXT REFERENCES agents(Agent_ID),
    Listed_Date TEXT NOT NULL,
    Latitude REAL,
    Longitude REAL
);

CREATE TABLE property_attributes (
    Attribute_ID TEXT PRIMARY KEY,
    Listing_ID TEXT UNIQUE REFERENCES listings(Listing_ID),
    Bedrooms INTEGER,
    Bathrooms INTEGER,
    Floor_Number INTEGER,
    Total_Floors INTEGER,
    Year_Built INTEGER,
    Is_Rented INTEGER,
    Tenant_Count INTEGER,
    Furnishing_Status TEXT,
    Metro_Distance_Km REAL,
    Parking_Available INTEGER,
    Power_Backup INTEGER
);

CREATE TABLE sales (
    Sale_ID TEXT PRIMARY KEY,
    Listing_ID TEXT REFERENCES listings(Listing_ID),
    Sale_Date TEXT NOT NULL,
    Sale_Price REAL NOT NULL,
    Days_On_Market INTEGER
);

CREATE TABLE buyers (
    Buyer_ID TEXT PRIMARY KEY,
    Sale_ID TEXT REFERENCES sales(Sale_ID),
    Buyer_Type TEXT,
    Payment_Mode TEXT,
    Loan_Taken INTEGER,
    Loan_Provider TEXT,
    Loan_Amount REAL
);

CREATE INDEX idx_listings_city ON listings(City);
CREATE INDEX idx_listings_type ON listings(Property_Type);
CREATE INDEX idx_listings_agent ON listings(Agent_ID);
CREATE INDEX idx_attrs_listing ON property_attributes(Listing_ID);
CREATE INDEX idx_sales_listing ON sales(Listing_ID);
CREATE INDEX idx_sales_date ON sales(Sale_Date);
CREATE INDEX idx_buyers_sale ON buyers(Sale_ID);

CREATE VIEW vw_listing_full AS
SELECT l.*, p.Bedrooms, p.Bathrooms, p.Floor_Number, p.Total_Floors, p.Year_Built,
       p.Is_Rented, p.Tenant_Count, p.Furnishing_Status, p.Metro_Distance_Km,
       p.Parking_Available, p.Power_Backup,
       a.Name AS Agent_Name, a.Rating AS Agent_Rating, a.Experience_Years AS Agent_Experience_Years
FROM listings l
LEFT JOIN property_attributes p ON l.Listing_ID = p.Listing_ID
LEFT JOIN agents a ON l.Agent_ID = a.Agent_ID;

CREATE VIEW vw_sales_full AS
SELECT s.Sale_ID, s.Listing_ID, s.Sale_Date, s.Sale_Price, s.Days_On_Market,
       l.City, l.Property_Type, l.Price AS List_Price, l.Agent_ID, l.Listed_Date,
       b.Buyer_Type, b.Payment_Mode, b.Loan_Taken, b.Loan_Provider, b.Loan_Amount
FROM sales s
LEFT JOIN listings l ON s.Listing_ID = l.Listing_ID
LEFT JOIN buyers b ON s.Sale_ID = b.Sale_ID;
""")

agents.to_sql("agents", conn, if_exists="append", index=False)
listings[["Listing_ID", "City", "Property_Type", "Price", "Area_sqft", "Agent_ID",
          "Listed_Date", "Latitude", "Longitude"]].to_sql("listings", conn, if_exists="append", index=False)
attrs.to_sql("property_attributes", conn, if_exists="append", index=False)
sales.to_sql("sales", conn, if_exists="append", index=False)
buyers.to_sql("buyers", conn, if_exists="append", index=False)

conn.commit()

for table in ["agents", "listings", "property_attributes", "sales", "buyers"]:
    n = conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    print(f"{table}: {n} rows")

conn.close()
print(f"Database created at {DB_PATH}")
