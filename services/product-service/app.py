"""Product service: stores products in PostgreSQL and exposes /metrics for Prometheus."""
import os
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import Column, Float, Integer, MetaData, String, Table, create_engine, insert, select

SERVICE = "product-service"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///products.db")

app = Flask(__name__)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData()
products = Table(
    "products", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(100), nullable=False),
    Column("price", Float, nullable=False),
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


@app.route("/api/products", methods=["GET"])
def list_products():
    with engine.connect() as conn:
        rows = conn.execute(select(products).order_by(products.c.id)).mappings().all()
    return jsonify([dict(r) for r in rows])


@app.route("/api/products/<int:product_id>", methods=["GET"])
def get_product(product_id):
    with engine.connect() as conn:
        row = conn.execute(select(products).where(products.c.id == product_id)).mappings().first()
    if row is None:
        return jsonify(error="product not found"), 404
    return jsonify(dict(row))


@app.route("/api/products", methods=["POST"])
def create_product():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    try:
        price = float(data.get("price"))
    except (TypeError, ValueError):
        price = -1
    if not name or price <= 0:
        return jsonify(error="name and a positive price are required"), 400
    with engine.begin() as conn:
        new_id = conn.execute(insert(products).values(name=name, price=price)).inserted_primary_key[0]
    return jsonify(id=new_id, name=name, price=price), 201


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5002)
