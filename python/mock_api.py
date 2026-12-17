import os
import pandas as pd
from flask import Flask, request, jsonify

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, "data")

ORDERS_PATH = os.path.join(DATA_DIR, "orders.csv")
ADS_PATH = os.path.join(DATA_DIR, "ads.csv")

ORDERS = pd.read_csv(ORDERS_PATH).to_dict(orient="records") if os.path.exists(ORDERS_PATH) else []
ADS = pd.read_csv(ADS_PATH).to_dict(orient="records") if os.path.exists(ADS_PATH) else []

app = Flask(__name__)


@app.route("/api/orders", methods=["GET"])
def get_orders():
    page = max(request.args.get("page", default=1, type=int), 1)
    limit = max(min(request.args.get("limit", default=100, type=int), 500), 1)

    total = len(ORDERS)
    start = (page - 1) * limit
    end = start + limit

    return jsonify({
        "data": ORDERS[start:end],
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
    })


@app.route("/api/ads", methods=["GET"])
def get_ads():
    page = max(request.args.get("page", default=1, type=int), 1)
    limit = max(min(request.args.get("limit", default=100, type=int), 500), 1)

    total = len(ADS)
    start = (page - 1) * limit
    end = start + limit

    return jsonify({
        "data": ADS[start:end],
        "page": page,
        "limit": limit,
        "total": total,
        "total_pages": (total + limit - 1) // limit,
    })


if __name__ == "__main__":
    app.run(debug=False, host="127.0.0.1", port=5000)