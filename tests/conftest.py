import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture(autouse=True)
def clean_storage():
    for store in (main.categories, main.products, main.customers, main.orders):
        store.clear()
    yield


@pytest.fixture
def client():
    return TestClient(main.app)


@pytest.fixture
def category(client):
    return client.post("/categories", json={"name": "Свечи"}).json()


@pytest.fixture
def product(client, category):
    payload = {"name": "Лаванда", "price": 450.0, "category_id": category["id"], "stock": 10}
    return client.post("/products", json=payload).json()


@pytest.fixture
def customer(client):
    payload = {"full_name": "Иван Иванов", "email": "ivan@example.com"}
    return client.post("/customers", json=payload).json()
