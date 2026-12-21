import os

os.environ["DATABASE_URL"] = "sqlite:///test_users.db"
import app as svc  # noqa: E402


def setup_function():
    svc.metadata.drop_all(svc.engine)
    svc.metadata.create_all(svc.engine)


client = svc.app.test_client()


def test_health():
    assert client.get("/health").get_json()["status"] == "ok"


def test_create_and_get_user():
    r = client.post("/api/users", json={"name": "Ali", "email": "ali@example.com"})
    assert r.status_code == 201
    uid = r.get_json()["id"]
    assert client.get(f"/api/users/{uid}").get_json()["name"] == "Ali"
    assert len(client.get("/api/users").get_json()) == 1


def test_invalid_user_rejected():
    assert client.post("/api/users", json={"name": "", "email": "bad"}).status_code == 400


def test_missing_user_404():
    assert client.get("/api/users/999").status_code == 404


def test_metrics_exposed():
    client.get("/health")
    body = client.get("/metrics").get_data(as_text=True)
    assert "http_requests_total" in body
