import os

os.environ["DATABASE_URL"] = "sqlite:///test_products.db"
import app as svc  # noqa: E402


def setup_function():
    svc.metadata.drop_all(svc.engine)
    svc.metadata.create_all(svc.engine)


client = svc.app.test_client()


def test_health():
    assert client.get("/health").get_json()["service"] == "product-service"


def test_create_and_list_product():
    r = client.post("/api/products", json={"name": "Laptop", "price": 999.5})
    assert r.status_code == 201
    pid = r.get_json()["id"]
    assert client.get(f"/api/products/{pid}").get_json()["price"] == 999.5
    assert [p["name"] for p in client.get("/api/products").get_json()] == ["Laptop"]


def test_negative_price_rejected():
    assert client.post("/api/products", json={"name": "X", "price": -5}).status_code == 400


def test_missing_product_404():
    assert client.get("/api/products/42").status_code == 404
