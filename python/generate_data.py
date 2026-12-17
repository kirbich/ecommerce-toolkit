import csv
import random
import os
from datetime import date, timedelta

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)

random.seed(42)

skus = [f"SKU-{i:03d}" for i in range(1, 21)]
categories = ["Одежда", "Дом", "Красота", "Электроника", "Аксессуары"]

sku_category = {
    sku: categories[(i - 1) % len(categories)]
    for i, sku in enumerate(skus, start=1)
}

statuses = ["выкуп", "отмена", "возврат"]
regions = ["Москва", "СПб", "Пермь", "Казань", "Новосибирск"]
sources = ["маркетплейс", "сайт", "реклама"]

start = date(2026, 9, 1)
orders = []

for i in range(1, 1001):
    d = start + timedelta(days=random.randint(0, 89))
    sku = random.choice(skus)
    qty = random.randint(1, 3)
    price = random.choice([990, 1290, 1590, 1990, 2490, 2990])
    cost = int(price * random.uniform(0.35, 0.55))
    status = random.choices(statuses, weights=[0.72, 0.18, 0.10])[0]

    orders.append({
        "order_id": f"ORD-{i:05d}",
        "order_date": d.isoformat(),
        "sku": sku,
        "category": sku_category[sku],
        "qty": qty,
        "price": price,
        "cost": cost,
        "commission_rate": 0.15,
        "logistics_cost": random.choice([120, 150, 180, 220]),
        "packaging_cost": random.choice([20, 30, 40]),
        "status": status,
        "region": random.choice(regions),
        "source": random.choice(sources),
    })

orders_path = os.path.join(DATA_DIR, "orders.csv")

with open(orders_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=orders[0].keys())
    writer.writeheader()
    writer.writerows(orders)

ads = []

for d in [start + timedelta(days=i) for i in range(90)]:
    for sku in skus:
        if random.random() < 0.35:
            ads.append({
                "date": d.isoformat(),
                "sku": sku,
                "ad_spend": random.choice([200, 300, 500, 700, 1000]),
            })

ads_path = os.path.join(DATA_DIR, "ads.csv")

with open(ads_path, "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["date", "sku", "ad_spend"])
    writer.writeheader()
    writer.writerows(ads)

print(f"Созданы {orders_path} и {ads_path}")