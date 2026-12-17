import os
import sqlite3
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

ORDERS_PATH = os.path.join(DATA_DIR, "orders.csv")
ADS_PATH = os.path.join(DATA_DIR, "ads.csv")
DB_PATH = os.path.join(DATA_DIR, "ecommerce.db")

conn = sqlite3.connect(DB_PATH)

orders = pd.read_csv(ORDERS_PATH)
ads = pd.read_csv(ADS_PATH)

orders.to_sql("orders", conn, if_exists="replace", index=False)
ads.to_sql("ads", conn, if_exists="replace", index=False)

conn.close()
print(f"База создана: {DB_PATH}")