import os

os.environ["DATABASE_URL"] = "sqlite:///test_orders.db"
import app as svc  # noqa: E402

FAKE = {
    "/api/users/1": {"id": 1, "name": "Ali", "email": "ali@example.com"},
    "/api/products/1": {"id": 1, "name": "Pen", "price": 2.5},
}


def fake_fetch(url):
    for path, value in FAKE.items():
        if url.endswith(path):
            return value
    return None


def setup_function():
    svc.metadata.drop_all(svc.engine)
    svc.metadata.create_all(svc.engine)
    svc.fetch = fake_fetch


client = svc.app.test_client()


def test_create_order_computes_total():
    r = client.post("/api/orders", json={"user_id": 1, "product_id": 1, "quantity": 4})
    assert r.status_code == 201
    assert r.get_json()["total"] == 10.0
    assert len(client.get("/api/orders").get_json()) == 1


def test_unknown_user_returns_404():
    assert client.post("/api/orders", json={"user_id": 7, "product_id": 1}).status_code == 404


def test_bad_quantity_rejected():
    assert client.post("/api/orders", json={"user_id": 1, "product_id": 1, "quantity": 0}).status_code == 400
