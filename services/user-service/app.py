"""User service: stores users in PostgreSQL and exposes /metrics for Prometheus."""
import os
import time

from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import Column, Integer, MetaData, String, Table, create_engine, insert, select

SERVICE = "user-service"
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///users.db")

app = Flask(__name__)
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
metadata = MetaData()
users = Table(
    "users", metadata,
    Column("id", Integer, primary_key=True),
    Column("name", String(100), nullable=False),
    Column("email", String(150), nullable=False),
)

REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency in seconds", ["service", "endpoint"])


def init_db(retries=30, delay=2):
    """Create tables, waiting for the database to come up."""
    for attempt in range(retries):
        try:
            metadata.create_all(engine)
            return
        except Exception as exc:  # database not ready yet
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


@app.route("/api/users", methods=["GET"])
def list_users(:   # DEMO: deliberate syntax error
    with engine.connect() as conn:
        rows = conn.execute(select(users).order_by(users.c.id)).mappings().all()
    return jsonify([dict(r) for r in rows])


@app.route("/api/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    with engine.connect() as conn:
        row = conn.execute(select(users).where(users.c.id == user_id)).mappings().first()
    if row is None:
        return jsonify(error="user not found"), 404
    return jsonify(dict(row))


@app.route("/api/users", methods=["POST"])
def create_user():
    data = request.get_json(silent=True) or {}
    name, email = (data.get("name") or "").strip(), (data.get("email") or "").strip()
    if not name or "@" not in email:
        return jsonify(error="name and a valid email are required"), 400
    with engine.begin() as conn:
        new_id = conn.execute(insert(users).values(name=name, email=email)).inserted_primary_key[0]
    return jsonify(id=new_id, name=name, email=email), 201


init_db()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
