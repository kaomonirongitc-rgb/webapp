import pandas as pd
import streamlit as st

import db
from datetime import date

from db import init_db, insert_order, fetch_latest

st.set_page_config(page_title="Orders → Postgres", page_icon="🛒", layout="centered")

# Create table once per app start

# Cloud concept: Idempotency - safe to run multiple times
try:
    db.init_db()
except Exception as e:
    st.error("Database initialization failed.")
    st.exception(e)
    st.stop()

init_db()

st.title("🛒 Orders → Neon Postgres")
st.caption("Submit an order. Data is saved to Postgres and shown below.")

# -------------------------
# Order form
# -------------------------
with st.form("order_form", clear_on_submit=True):
    customer_id = st.text_input("Customer ID", placeholder="e.g., CUST-001")

    c1, c2 = st.columns(2)
    with c1:
        order_date = st.date_input("Order date", value=date.today())
    with c2:
        has_ship_date = st.checkbox("Ship date known?", value=False)

    ship_date = st.date_input("Ship date", value=date.today()) if has_ship_date else None

    c3, c4, c5 = st.columns(3)
    with c3:
        status = st.selectbox("Status", ["pending", "processing", "shipped", "delivered", "cancelled"])
    with c4:
        category = st.text_input("Category", placeholder="e.g., coffee, pastry, accessories")
    with c5:
        channel = st.selectbox("Channel", ["online", "store", "phone", "partner"])

    c6, c7, c8 = st.columns(3)
    with c6:
        total_amount = st.number_input("Total amount", min_value=0.0, step=1.0, format="%.2f")
    with c7:
        has_discount = st.checkbox("Discount?", value=False)
        discount = st.number_input("Discount", min_value=0.0, step=1.0, format="%.2f") if has_discount else None
    with c8:
        payment = st.selectbox("Payment", ["cash", "card", "bank_transfer", "e-wallet"])

    region = st.text_input("Region (optional)", placeholder="e.g., Phnom Penh")

    submitted = st.form_submit_button("Save order")

if submitted:
    customer_id_clean = customer_id.strip()
    category_clean = category.strip()
    region_clean = region.strip() or None

    if not customer_id_clean:
        st.error("Customer ID is required.")
    elif not category_clean:
        st.error("Category is required.")
    elif total_amount <= 0:
        st.error("Total amount must be greater than 0.")
    else:
        try:
            new_id = insert_order(
                customer_id=customer_id_clean,
                order_date=order_date,
                ship_date=ship_date,
                status=status,
                category=category_clean,
                channel=channel,
                total_amount=float(total_amount),
                discount=(float(discount) if discount is not None else None),
                payment=payment,
                region=region_clean,
            )
            st.success(f"✅ Saved to Postgres (order_id={new_id})")
        except Exception as e:
            st.error("Could not save the order.")
            st.code(str(e))

st.divider()
st.subheader("📄 Latest Orders")

try:
    rows = fetch_latest(200)

    if not rows:
        st.info("No orders yet. Submit the form above.")
    else:
        df = pd.DataFrame(rows)

        # ---- Chart ABOVE the latest orders table ----
        # Group the latest orders by day (count + revenue).
        # Works whether order_date arrives as date or string.
        if "order_date" in df.columns and "total_amount" in df.columns:
            _tmp = df.copy()
            _tmp["order_date"] = pd.to_datetime(_tmp["order_date"], errors="coerce")
            daily = (
                _tmp.dropna(subset=["order_date"])
                    .groupby(_tmp["order_date"].dt.date)
                    .agg(
                        orders=("order_id", "count") if "order_id" in _tmp.columns else ("total_amount", "count"),
                        revenue=("total_amount", "sum"),
                    )
                    .reset_index()
                    .rename(columns={"order_date": "date"})
            )
            daily["date"] = pd.to_datetime(daily["date"])
            daily = daily.sort_values("date")

            ch1, ch2 = st.columns(2)
            with ch1:
                st.caption("Revenue by day (from latest 200 orders)")
                st.line_chart(daily.set_index("date")["revenue"])
            with ch2:
                st.caption("Orders by day (from latest 200 orders)")
                st.bar_chart(daily.set_index("date")["orders"])

        # Latest orders table (kept below the chart)
        st.dataframe(df, use_container_width=True, hide_index=True)

except Exception as e:
    st.error("Could not fetch rows from the database.")
    st.code(str(e))
