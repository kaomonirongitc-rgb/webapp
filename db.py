import os
import psycopg2
import psycopg2.extras
from datetime import date # Import date for default order_date

def get_db_url():
    # Cloud concept: Configuration outside code (Secrets)
    # 1) Local/server environment variable
    url = os.environ.get("NEON_DATABASE_URL")
    if url:
        return url

    # 2) Streamlit Cloud Secrets
    try:
        import streamlit as st
        url = st.secrets.get("NEON_DATABASE_URL")
        if url:
            return url
    except Exception:
        pass

    return None

DB_URL = get_db_url()
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS orders (
  order_id SERIAL PRIMARY KEY,
  customer_id TEXT NOT NULL,
  order_date date not null default current_date,
  ship_date date,
  status TEXT NOT NULL,
  category TEXT NOT NULL,
  channel TEXT NOT NULL,
  total_amount float not null,
  discount float,
  payment text not null,
  region text
);
"""

INSERT_SQL = """
INSERT INTO orders (customer_id, order_date, ship_date, status, category, channel, total_amount, discount, payment, region)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
RETURNING order_id;
"""

SELECT_LATEST_SQL = """
SELECT order_id, customer_id, order_date, ship_date, status, category, channel, total_amount, discount, payment, region
FROM orders
ORDER BY order_id DESC
LIMIT %s;
"""

def get_conn():
    if not DB_URL:
        raise ValueError("NEON_DATABASE_URL is not set. Add it in Colab Secrets or os.environ.")
    return psycopg2.connect(DB_URL)

def init_db():
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(CREATE_TABLE_SQL)
        conn.commit() # Added commit for DDL

def insert_order(
    customer_id: str,
    order_date: date,
    ship_date: date,
    status: str,
    category: str,
    channel: str,
    total_amount: float,
    discount: float,
    payment: str,
    region: str
) -> int:
    with get_conn() as conn:
        with conn.cursor() as cur:
            cur.execute(INSERT_SQL, (
                customer_id,
                order_date,
                ship_date,
                status,
                category,
                channel,
                total_amount,
                discount,
                payment,
                region
            ))
            new_id = cur.fetchone()[0]
            conn.commit() # Commit changes after insert
            return int(new_id)

def fetch_latest(limit: int = 50):
    with get_conn() as conn:
        with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(SELECT_LATEST_SQL, (limit,))
            return cur.fetchall()
