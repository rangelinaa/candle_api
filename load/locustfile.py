import random

from locust import HttpUser, between, task


class ShopUser(HttpUser):
    wait_time = between(0.5, 2)

    def on_start(self):
        self.category_id = self.client.post("/categories", json={"name": f"cat-{random.randint(1, 10**9)}"}).json()["id"]
        self.product_id = self.client.post("/products", json={
            "name": "Свеча", "price": 100, "category_id": self.category_id, "stock": 100}).json()["id"]
        self.customer_id = self.client.post("/customers", json={
            "full_name": "Load User", "email": f"u{random.randint(1, 10**9)}@test.ru"}).json()["id"]

    @task(5)
    def list_products(self):
        self.client.get("/products")

    @task(3)
    def get_product(self):
        self.client.get(f"/products/{self.product_id}", name="/products/{id}")

    @task(1)
    def create_order(self):
        self.client.post("/orders", json={
            "customer_id": self.customer_id,
            "items": [{"product_id": self.product_id, "quantity": 1}]})

    @task(1)
    def list_orders(self):
        self.client.get("/orders")
