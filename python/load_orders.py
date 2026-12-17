import json
import os
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

ORDERS_PATH = os.path.join(DATA_DIR, "orders.csv")
ADS_PATH = os.path.join(DATA_DIR, "ads.csv")
METRICS_PATH = os.path.join(DATA_DIR, "metrics_by_sku.csv")
CHECKS_PATH = os.path.join(DATA_DIR, "checks.json")

orders = pd.read_csv(ORDERS_PATH, parse_dates=["order_date"])
ads = pd.read_csv(ADS_PATH, parse_dates=["date"])

checks = {}
checks["total_orders"] = len(orders)
checks["status_sum"] = int(orders["status"].value_counts().sum())
checks["status_equals_total"] = checks["status_sum"] == checks["total_orders"]
checks["duplicates_order_id"] = int(orders["order_id"].duplicated().sum())
checks["empty_required"] = int(orders[["sku", "status", "price"]].isna().sum().sum())

orders["revenue"] = orders.apply(
    lambda r: r["price"] * r["qty"] if r["status"] == "выкуп" else 0,
    axis=1,
)
orders["cost_total"] = orders["cost"] * orders["qty"]
orders["commission"] = orders["revenue"] * orders["commission_rate"]
orders["logistics"] = orders["logistics_cost"]
orders["packaging"] = orders["packaging_cost"]

ads_by_sku = ads.groupby("sku", as_index=False)["ad_spend"].sum()

sku = orders.groupby("sku", as_index=False).agg(
    category=("category", "first"),
    orders=("order_id", "count"),
    purchased=("status", lambda s: (s == "выкуп").sum()),
    revenue=("revenue", "sum"),
    cost=("cost_total", "sum"),
    commission=("commission", "sum"),
    logistics=("logistics", "sum"),
    packaging=("packaging", "sum"),
)

sku = sku.merge(ads_by_sku, on="sku", how="left").fillna({"ad_spend": 0})

sku["profit"] = (
    sku["revenue"] - sku["cost"] - sku["commission"]
    - sku["logistics"] - sku["packaging"] - sku["ad_spend"]
)
sku["margin"] = sku["profit"] / sku["revenue"].replace(0, pd.NA)
sku["drr"] = sku["ad_spend"] / sku["revenue"].replace(0, pd.NA)
sku["conversion_to_purchase"] = sku["purchased"] / sku["orders"]

sku.to_csv(METRICS_PATH, index=False)

checks["revenue_by_sku"] = float(sku["revenue"].sum())
checks["revenue_total"] = float(orders["revenue"].sum())
checks["revenue_matches"] = abs(checks["revenue_by_sku"] - checks["revenue_total"]) < 0.01

with open(CHECKS_PATH, "w", encoding="utf-8") as f:
    json.dump(checks, f, ensure_ascii=False, indent=2)

print(f"Метрики: {METRICS_PATH}")
print(f"Проверки: {CHECKS_PATH}")
print(json.dumps(checks, ensure_ascii=False, indent=2))