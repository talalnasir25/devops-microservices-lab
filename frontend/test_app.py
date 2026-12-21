import app as fe


class FakeResp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body

    def raise_for_status(self):
        pass


client = fe.app.test_client()


def test_health_reports_version():
    assert client.get("/health").get_json()["version"] == fe.APP_VERSION


def test_index_renders_data(monkeypatch):
    data = {"users": [{"id": 1, "name": "Ali", "email": "a@b.c"}],
            "products": [{"id": 1, "name": "Pen", "price": 2.0}], "orders": []}
    monkeypatch.setattr(fe, "api_get", lambda url: data[url.rsplit("/", 1)[-1]])
    html = client.get("/").get_data(as_text=True)
    assert "Mini Shop" in html and "Ali" in html and "Pen" in html


def test_add_user_redirects_with_message(monkeypatch):
    monkeypatch.setattr(fe.requests, "post", lambda *a, **k: FakeResp(201, {"id": 1}))
    r = client.post("/users", data={"name": "Sara", "email": "s@x.com"})
    assert r.status_code == 302 and "Sara" in r.headers["Location"]
