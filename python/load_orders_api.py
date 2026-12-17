import json
import os
import time
import requests
import pandas as pd

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

METRICS_PATH = os.path.join(DATA_DIR, "metrics_by_sku_api.csv")
CHECKS_PATH = os.path.join(DATA_DIR, "checks_api.json")

BASE_URL = "http://127.0.0.1:5000"
TIMEOUT = 10
MAX_RETRIES = 3
RETRY_DELAY = 2
PAGE_LIMIT = 100


def fetch_page(endpoint: str, page: int, limit: int) -> dict:
    url = f"{BASE_URL}{endpoint}"
    params = {"page": page, "limit": limit}

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            response = requests.get(url, params=params, timeout=TIMEOUT)
        except requests.RequestException as e:
            print(f"[попытка {attempt}] Сетевая ошибка: {e}")
            if attempt == MAX_RETRIES:
                raise
            time.sleep(RETRY_DELAY)
            continue

        if response.status_code == 200:
            return response.json()

        if response.status_code == 429:
            retry_after = int(response.headers.get("Retry-After", RETRY_DELAY))
            print(f"[попытка {attempt}] 429, ждём {retry_after} с")
            time.sleep(retry_after)
            continue

        if 500 <= response.status_code < 600:
            print(f"[попытка {attempt}] {response.status_code} — ошибка сервера")
            time.sleep(RETRY_DELAY)
            continue

        response.raise_for_status()

    raise RuntimeError(f"Не удалось получить {url} после {MAX_RETRIES} попыток")


def fetch_all(endpoint: str, limit: int = PAGE_LIMIT) -> list:
    all_rows = []
    page = 1

    while True:
        print(f"→ {endpoint} страница {page}")
        payload = fetch_page(endpoint, page, limit)
        all_rows.extend(payload["data"])

        if page >= payload["total_pages"]:
            break
        page += 1

    print(f"  получено {len(all_rows)} записей")
    return all_rows


orders = pd.DataFrame(fetch_all("/api/orders"))
ads = pd.DataFrame(fetch_all("/api/ads"))

orders["order_date"] = pd.to_datetime(orders["order_date"])
ads["date"] = pd.to_datetime(ads["date"])

for col in ["qty", "price", "cost", "commission_rate", "logistics_cost", "packaging_cost"]:
    orders[col] = pd.to_numeric(orders[col], errors="coerce")
ads["ad_spend"] = pd.to_numeric(ads["ad_spend"], errors="coerce")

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
print(json.dumps(checks, ensure_ascii=False, indent=2))