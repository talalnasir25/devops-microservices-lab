"""Locust workload: browse the shop page and list products (read-heavy, like real shoppers)."""
from locust import HttpUser, between, task


class Shopper(HttpUser):
    wait_time = between(0.5, 1.5)

    @task(3)
    def list_products(self):
        self.client.get("/api/products", name="GET /api/products")

    @task(1)
    def home_page(self):
        self.client.get("/", name="GET /")
