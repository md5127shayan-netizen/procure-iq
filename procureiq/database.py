import sqlite3
from pathlib import Path
from .config import DB_PATH
from .data_generator import generate_data

SCHEMA = """
PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS suppliers (
 supplier_id INTEGER PRIMARY KEY, supplier_name TEXT NOT NULL, country TEXT,
 supplier_category TEXT, historical_otd REAL, quality_rating REAL, approved INTEGER
);
CREATE TABLE IF NOT EXISTS parts (
 part_id TEXT PRIMARY KEY, part_name TEXT, category TEXT, unit_cost REAL,
 criticality TEXT, standard_lead_time_days INTEGER
);
CREATE TABLE IF NOT EXISTS purchase_orders (
 po_id TEXT PRIMARY KEY, supplier_id INTEGER, part_id TEXT, order_date TEXT,
 promised_date TEXT, ordered_qty INTEGER, received_qty INTEGER, unit_price REAL, status TEXT,
 FOREIGN KEY(supplier_id) REFERENCES suppliers(supplier_id),
 FOREIGN KEY(part_id) REFERENCES parts(part_id)
);
CREATE TABLE IF NOT EXISTS shipments (
 shipment_id TEXT PRIMARY KEY, po_id TEXT, dispatch_date TEXT,
 expected_delivery TEXT, actual_delivery TEXT, shipment_status TEXT,
 FOREIGN KEY(po_id) REFERENCES purchase_orders(po_id)
);
CREATE TABLE IF NOT EXISTS inventory (
 part_id TEXT PRIMARY KEY, on_hand_qty INTEGER, reserved_qty INTEGER,
 safety_stock INTEGER, reorder_point INTEGER,
 FOREIGN KEY(part_id) REFERENCES parts(part_id)
);
CREATE TABLE IF NOT EXISTS demand (
 demand_id TEXT PRIMARY KEY, part_id TEXT, required_date TEXT,
 required_qty INTEGER, demand_type TEXT,
 FOREIGN KEY(part_id) REFERENCES parts(part_id)
);
"""

def initialize_database(force_reset=False):
    if force_reset and DB_PATH.exists():
        DB_PATH.unlink()
    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA)
    counts = conn.execute("SELECT COUNT(*) FROM suppliers").fetchone()[0]
    if counts == 0:
        datasets = generate_data()
        for name, df in datasets.items():
            df.to_sql(name, conn, if_exists="append", index=False)
    conn.commit()
    conn.close()
    return DB_PATH

def get_connection():
    initialize_database()
    return sqlite3.connect(DB_PATH)

def query_df(sql, params=None):
    conn = get_connection()
    try:
        import pandas as pd
        return pd.read_sql_query(sql, conn, params=params or ())
    finally:
        conn.close()
