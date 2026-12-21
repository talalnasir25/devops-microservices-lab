"""Frontend: a simple web page that talks to the user, product and order services."""
import os
import time

import requests
from flask import Flask, Response, g, jsonify, redirect, render_template, request, url_for
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

SERVICE = "frontend"
APP_VERSION = os.getenv("APP_VERSION", "v1")
USER_SERVICE_URL = os.getenv("USER_SERVICE_URL", "http://user-service:5001")
PRODUCT_SERVICE_URL = os.getenv("PRODUCT_SERVICE_URL", "http://product-service:5002")
ORDER_SERVICE_URL = os.getenv("ORDER_SERVICE_URL", "http://order-service:5003")

app = Flask(__name__)
TIMEOUT = (1, 3)  # P4 fix: (connect, read) seconds - fail fast if a pod is going away
SESSION = requests.Session()  # P6 fix: reuse TCP connections to the services instead of opening one per call
REQUESTS = Counter("http_requests_total", "Total HTTP requests", ["service", "method", "endpoint", "status"])
LATENCY = Histogram("http_request_duration_seconds", "HTTP request latency in seconds", ["service", "endpoint"])


def api_get(url):
    try:
        resp = SESSION.get(url, timeout=TIMEOUT)
        resp.raise_for_status()
        return resp.json()
    except requests.RequestException:
        return []


def api_post(url, payload):
    try:
        resp = SESSION.post(url, json=payload, timeout=TIMEOUT)
        body = resp.json()
    except (requests.RequestException, ValueError) as exc:
        return False, f"Service error: {exc}"
    if resp.status_code >= 400:
        return False, body.get("error", "request failed")
    return True, body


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
    return jsonify(status="ok", service=SERVICE, version=APP_VERSION)


@app.route("/")
def index():
    return render_template(
        "index.html",
        version=APP_VERSION,
        users=api_get(f"{USER_SERVICE_URL}/api/users"),
        products=api_get(f"{PRODUCT_SERVICE_URL}/api/products"),
        orders=api_get(f"{ORDER_SERVICE_URL}/api/orders"),
        message=request.args.get("msg", ""),
        ok=request.args.get("ok", "1") == "1",
    )


@app.route("/api/products")
def products_json():
    """Read-only pass-through used by the load test."""
    return jsonify(api_get(f"{PRODUCT_SERVICE_URL}/api/products"))


def _done(ok, result, success_text):
    return redirect(url_for("index", msg=success_text if ok else result, ok="1" if ok else "0"))


@app.route("/users", methods=["POST"])
def add_user():
    ok, res = api_post(f"{USER_SERVICE_URL}/api/users",
                       {"name": request.form.get("name"), "email": request.form.get("email")})
    return _done(ok, res, f"User {request.form.get('name')} added")


@app.route("/products", methods=["POST"])
def add_product():
    ok, res = api_post(f"{PRODUCT_SERVICE_URL}/api/products",
                       {"name": request.form.get("name"), "price": request.form.get("price")})
    return _done(ok, res, f"Product {request.form.get('name')} added")


@app.route("/orders", methods=["POST"])
def add_order():
    ok, res = api_post(f"{ORDER_SERVICE_URL}/api/orders", {
        "user_id": request.form.get("user_id"),
        "product_id": request.form.get("product_id"),
        "quantity": request.form.get("quantity"),
    })
    return _done(ok, res, f"Order placed, total {res['total']:.2f}" if ok else "")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
