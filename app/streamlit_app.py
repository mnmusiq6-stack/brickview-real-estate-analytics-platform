"""BrickView: Real Estate Analytics Platform — Streamlit app.

Run from the project root with:
    source venv/bin/activate
    streamlit run app/streamlit_app.py
"""

import sqlite3
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from queries import QUERIES, flat_query_list  # noqa: E402

DB_PATH = PROJECT_ROOT / "db" / "brickview.db"

st.set_page_config(page_title="BrickView: Real Estate Analytics Platform", layout="wide")


def get_conn():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


conn = get_conn()

TABLE_SCHEMAS = {
    "agents": {
        "pk": "Agent_ID",
        "columns": ["Agent_ID", "Name", "Phone", "Email", "Commission_Rate",
                    "Deals_Closed", "Rating", "Experience_Years", "Avg_Closing_Days"],
        "types": {"Commission_Rate": "float", "Deals_Closed": "int", "Rating": "float",
                  "Experience_Years": "int", "Avg_Closing_Days": "int"},
    },
    "listings": {
        "pk": "Listing_ID",
        "columns": ["Listing_ID", "City", "Property_Type", "Price", "Area_sqft",
                    "Agent_ID", "Listed_Date", "Latitude", "Longitude"],
        "types": {"Price": "float", "Area_sqft": "float", "Latitude": "float", "Longitude": "float"},
    },
    "property_attributes": {
        "pk": "Attribute_ID",
        "columns": ["Attribute_ID", "Listing_ID", "Bedrooms", "Bathrooms", "Floor_Number",
                    "Total_Floors", "Year_Built", "Is_Rented", "Tenant_Count",
                    "Furnishing_Status", "Metro_Distance_Km", "Parking_Available", "Power_Backup"],
        "types": {"Bedrooms": "int", "Bathrooms": "int", "Floor_Number": "int", "Total_Floors": "int",
                  "Year_Built": "int", "Is_Rented": "int", "Tenant_Count": "int",
                  "Metro_Distance_Km": "float", "Parking_Available": "int", "Power_Backup": "int"},
    },
    "sales": {
        "pk": "Sale_ID",
        "columns": ["Sale_ID", "Listing_ID", "Sale_Date", "Sale_Price", "Days_On_Market"],
        "types": {"Sale_Price": "float", "Days_On_Market": "int"},
    },
    "buyers": {
        "pk": "Buyer_ID",
        "columns": ["Buyer_ID", "Sale_ID", "Buyer_Type", "Payment_Mode", "Loan_Taken",
                    "Loan_Provider", "Loan_Amount"],
        "types": {"Loan_Taken": "int", "Loan_Amount": "float"},
    },
}

page = st.sidebar.radio(
    "Navigate",
    ["🎛️ Filters & Explore", "📈 Visualizations", "🛠️ CRUD Operations", "🧮 SQL Queries"],
)

st.title("🏢 BrickView: Real Estate Analytics Platform")

# =============================================================== Filters ===
if page == "🎛️ Filters & Explore":
    full = pd.read_sql_query("SELECT * FROM vw_listing_full", conn)
    full["Listed_Date"] = pd.to_datetime(full["Listed_Date"])

    st.subheader("Filters")
    c1, c2, c3 = st.columns(3)
    with c1:
        cities = st.multiselect("City", sorted(full["City"].unique()))
        ptypes = st.selectbox("Property Type", ["All"] + sorted(full["Property_Type"].unique()))
    with c2:
        price_min, price_max = float(full["Price"].min()), float(full["Price"].max())
        price_range = st.slider("Price Range", price_min, price_max, (price_min, price_max))
        agent = st.selectbox("Agent", ["All"] + sorted(full["Agent_Name"].dropna().unique()))
    with c3:
        date_range = st.date_input(
            "Listed Date Range",
            (full["Listed_Date"].min().date(), full["Listed_Date"].max().date()),
        )

    filtered = full.copy()
    if cities:
        filtered = filtered[filtered["City"].isin(cities)]
    if ptypes != "All":
        filtered = filtered[filtered["Property_Type"] == ptypes]
    filtered = filtered[filtered["Price"].between(*price_range)]
    if agent != "All":
        filtered = filtered[filtered["Agent_Name"] == agent]
    if isinstance(date_range, tuple) and len(date_range) == 2:
        start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        filtered = filtered[filtered["Listed_Date"].between(start, end)]

    m1, m2, m3 = st.columns(3)
    m1.metric("Listings matched", len(filtered))
    m2.metric("Avg price", f"${filtered['Price'].mean():,.0f}" if len(filtered) else "-")
    m3.metric("Avg price/sqft", f"${(filtered['Price']/filtered['Area_sqft']).mean():,.0f}" if len(filtered) else "-")

    st.subheader("Map of listings")
    map_df = filtered.dropna(subset=["Latitude", "Longitude"]).rename(
        columns={"Latitude": "lat", "Longitude": "lon"}
    )
    if len(map_df):
        st.map(map_df[["lat", "lon"]])
    else:
        st.info("No listings match the current filters.")

    st.subheader("Matching listings")
    st.dataframe(
        filtered[["Listing_ID", "City", "Property_Type", "Price", "Area_sqft",
                   "Agent_Name", "Listed_Date", "Bedrooms", "Bathrooms", "Furnishing_Status"]],
        use_container_width=True, height=300,
    )

# ========================================================= Visualizations ===
elif page == "📈 Visualizations":
    listings = pd.read_sql_query("SELECT * FROM listings", conn)
    sales = pd.read_sql_query("SELECT * FROM sales", conn)

    st.subheader("Average price by city")
    st.bar_chart(listings.groupby("City")["Price"].mean().sort_values(ascending=False))

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Property type distribution")
        fig, ax = plt.subplots(figsize=(5, 5))
        listings["Property_Type"].value_counts().plot.pie(autopct="%1.1f%%", ax=ax)
        ax.set_ylabel("")
        st.pyplot(fig)
    with col2:
        st.subheader("Listings by city")
        st.bar_chart(listings["City"].value_counts())

    st.subheader("Monthly sales & listings trend")
    sales["Sale_Month"] = pd.to_datetime(sales["Sale_Date"]).dt.to_period("M").astype(str)
    listings["Listed_Month"] = pd.to_datetime(listings["Listed_Date"]).dt.to_period("M").astype(str)
    trend = pd.DataFrame({
        "Sales": sales.groupby("Sale_Month").size(),
        "New Listings": listings.groupby("Listed_Month").size(),
    }).fillna(0)
    st.line_chart(trend)

    st.subheader("Browse a saved SQL query")
    category = st.selectbox("Category", list(QUERIES.keys()))
    question = st.selectbox("Question", [q for q, _ in QUERIES[category]])
    sql = dict(QUERIES[category])[question]
    result = pd.read_sql_query(sql, conn)
    st.dataframe(result, use_container_width=True)

# ================================================================ CRUD =====
elif page == "🛠️ CRUD Operations":
    table = st.sidebar.selectbox("Table", list(TABLE_SCHEMAS.keys()))
    schema = TABLE_SCHEMAS[table]
    pk = schema["pk"]

    tab_view, tab_add, tab_update, tab_delete = st.tabs(["View", "Add", "Update", "Delete"])

    with tab_view:
        df = pd.read_sql_query(f"SELECT * FROM {table} LIMIT 500", conn)
        st.dataframe(df, use_container_width=True, height=400)
        st.caption(f"Showing up to 500 of {conn.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]} rows.")

    with tab_add:
        st.write(f"Add a new **{table}** record")
        with st.form(f"add_{table}"):
            values = {}
            for col in schema["columns"]:
                col_type = schema["types"].get(col, "text")
                if col_type == "int":
                    values[col] = st.number_input(col, step=1, value=0, key=f"add_{table}_{col}")
                elif col_type == "float":
                    values[col] = st.number_input(col, step=0.01, value=0.0, key=f"add_{table}_{col}")
                else:
                    values[col] = st.text_input(col, key=f"add_{table}_{col}")
            submitted = st.form_submit_button("Add record")
            if submitted:
                try:
                    placeholders = ", ".join(["?"] * len(schema["columns"]))
                    conn.execute(
                        f"INSERT INTO {table} ({', '.join(schema['columns'])}) VALUES ({placeholders})",
                        [values[c] for c in schema["columns"]],
                    )
                    conn.commit()
                    st.success(f"Added record with {pk} = {values[pk]}")
                except sqlite3.Error as e:
                    st.error(f"Insert failed: {e}")

    with tab_update:
        st.write(f"Update an existing **{table}** record")
        ids = pd.read_sql_query(f"SELECT {pk} FROM {table}", conn)[pk].tolist()
        selected_id = st.selectbox(f"Select {pk}", ids, key=f"update_select_{table}")
        if selected_id:
            row = pd.read_sql_query(f"SELECT * FROM {table} WHERE {pk} = ?", conn, params=(selected_id,)).iloc[0]
            with st.form(f"update_{table}"):
                new_values = {}
                for col in schema["columns"]:
                    if col == pk:
                        new_values[col] = row[col]
                        st.text_input(col, value=str(row[col]), disabled=True, key=f"upd_{table}_{col}_disabled")
                        continue
                    col_type = schema["types"].get(col, "text")
                    if col_type == "int":
                        new_values[col] = st.number_input(col, value=int(row[col]) if pd.notna(row[col]) else 0,
                                                            step=1, key=f"upd_{table}_{col}")
                    elif col_type == "float":
                        new_values[col] = st.number_input(col, value=float(row[col]) if pd.notna(row[col]) else 0.0,
                                                            step=0.01, key=f"upd_{table}_{col}")
                    else:
                        new_values[col] = st.text_input(col, value=str(row[col]) if pd.notna(row[col]) else "",
                                                          key=f"upd_{table}_{col}")
                submitted = st.form_submit_button("Update record")
                if submitted:
                    set_cols = [c for c in schema["columns"] if c != pk]
                    set_clause = ", ".join(f"{c} = ?" for c in set_cols)
                    conn.execute(
                        f"UPDATE {table} SET {set_clause} WHERE {pk} = ?",
                        [new_values[c] for c in set_cols] + [selected_id],
                    )
                    conn.commit()
                    st.success(f"Updated {pk} = {selected_id}")

    with tab_delete:
        st.write(f"Delete a **{table}** record")
        ids = pd.read_sql_query(f"SELECT {pk} FROM {table}", conn)[pk].tolist()
        selected_id = st.selectbox(f"Select {pk} to delete", ids, key=f"delete_select_{table}")
        if st.button("Delete record", type="primary"):
            try:
                conn.execute(f"DELETE FROM {table} WHERE {pk} = ?", (selected_id,))
                conn.commit()
                st.success(f"Deleted {pk} = {selected_id}")
            except sqlite3.Error as e:
                st.error(f"Delete failed (likely referenced by another table): {e}")

# ========================================================== SQL Queries ====
elif page == "🧮 SQL Queries":
    st.write(f"All {len(flat_query_list())} analytical SQL queries, grouped by category.")
    for category, items in QUERIES.items():
        st.subheader(category)
        for question, sql in items:
            with st.expander(question):
                st.code(sql, language="sql")
                result = pd.read_sql_query(sql, conn)
                st.dataframe(result, use_container_width=True)
