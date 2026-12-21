"""Order service: validates the user and product by calling the other two services,
computes the total and stores the order in PostgreSQL."""
import os
import time

import requests
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import Column, Float, Integer, MetaData, Table, create_engine, insert, select

SERVICE = "order-service"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///orders.db")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:5001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://product-service:5002")

app = Flask(__name__)
SESSION = requests.Session()  # P6 fix: reuse connections to user/product services
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData()
orders = Table(
    "orders", metadata,
    Column("id", Integer, primary_key=True),
    Column("user_id", Integer, nullable=False),
    Column("product_id", Integer, nullable=False),
    Column("quantity", Integer, nullable=False),
    Column("total", Float, nullable=False),
)

REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency in seconds", ["service", "endpoint"])


def init_db(retries=30, delay=2):
    for attempt in range(retries):
        try:
            metadata.create_all(engine)
            return
        except Exception as exc:
            print(f"DB not ready ({attempt + 1}/{retries}): {exc}", flush=True)
            time.sleep(delay)
    raise RuntimeError("database not reachable")


def fetch(url):
    """GET a JSON resource from another microservice; returns None on 404."""
    resp = SESSION.get(url, timeout=(1, 3))
    if resp.status_code == 404:
        return None
    resp.raise_for_status()
    return resp.json()


@app.before_request
def _start_timer():
    g.start = time.time()


@app.after_request
def _record(response):
    endpoint = request.url_rule.rule if request.url_rule else "unknown"
    if endpoint != "/metrics":
        LATENCY.labels(SERVICE, endpoint).observe(time.time() - g.start)
        REQUESTS.labels(SERVICE, request.method, endpoint, response.status_code).inc()
    return response


@app.route("/metrics")
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)


@app.route("/health")
def health():
    return jsonify(status="ok", service=SERVICE)


@app.route("/api/orders", methods=["GET"])
def list_orders():
    with engine.connect() as conn:
        rows = conn.execute(select(orders).order_by(orders.c.id)).mappings().all()
    return jsonify([dict(r) for r in rows])


@app.route("/api/orders", methods=["POST"])
def create_order():
    data = request.get_json(silent=True) or {}
    try:
        user_id, product_id = int(data.get("user_id")), int(data.get("product_id"))
        quantity = int(data.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify(error="user_id, product_id and quantity must be numbers"), 400
    if quantity < 1:
        return jsonify(error="quantity must be at least 1"), 400
    try:
        user = fetch(f"{USER_SERVICE_URL}/api/users/{user_id}")
        product = fetch(f"{PRODUCT_SERVICE_URL}/api/products/{product_id}")
    except requests.RequestException as exc:
        return jsonify(error=f"dependency unavailable: {exc}"), 503
    if user is None:
        return jsonify(error="user not found"), 404
    if product is None:
        return jsonify(error="product not found"), 404
    total = round(product["price"] * quantity, 2)
    with engine.begin() as conn:
        new_id = conn.execute(insert(orders).values(
            user_id=user_id, product_id=product_id, quantity=quantity, total=total)).inserted_primary_key[0]
    return jsonify(id=new_id, user=user["name"], product=product["name"], quantity=quantity, total=total), 201


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5003)
