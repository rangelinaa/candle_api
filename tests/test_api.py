import pytest

from app.main import next_id


# next_id
def test_next_id_empty_store():
    assert next_id({}) == 1


def test_next_id_returns_max_plus_one():
    assert next_id({1: {}, 5: {}, 3: {}}) == 6


# categories
def test_categories_empty_list(client):
    r = client.get("/categories")
    assert r.status_code == 200
    assert r.json() == []


def test_create_category(client):
    r = client.post("/categories", json={"name": "Ароматические"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "name": "Ароматические"}


def test_create_category_ids_increment(client):
    client.post("/categories", json={"name": "A"})
    r = client.post("/categories", json={"name": "B"})
    assert r.json()["id"] == 2


def test_create_category_without_name_returns_422(client):
    assert client.post("/categories", json={}).status_code == 422


def test_list_categories_returns_created(client, category):
    assert client.get("/categories").json() == [category]


# products 
def test_create_product(client, category):
    payload = {"name": "Ваниль", "price": 300, "category_id": category["id"]}
    r = client.post("/products", json=payload)
    assert r.status_code == 201
    body = r.json()
    assert body["id"] == 1
    assert body["stock"] == 0
    assert body["description"] is None


def test_create_product_unknown_category_returns_400(client):
    r = client.post("/products", json={"name": "X", "price": 1, "category_id": 999})
    assert r.status_code == 400
    assert r.json()["detail"] == "Category does not exist"


def test_create_product_invalid_price_returns_422(client, category):
    r = client.post("/products", json={"name": "X", "price": "abc", "category_id": category["id"]})
    assert r.status_code == 422


def test_list_products(client, product):
    r = client.get("/products")
    assert r.status_code == 200
    assert r.json() == [product]


def test_get_product(client, product):
    r = client.get(f"/products/{product['id']}")
    assert r.status_code == 200
    assert r.json() == product


def test_get_product_not_found(client):
    r = client.get("/products/42")
    assert r.status_code == 404
    assert r.json()["detail"] == "Product not found"


def test_get_product_non_int_id_returns_422(client):
    assert client.get("/products/abc").status_code == 422


def test_update_product(client, product):
    new = {"name": "Лаванда XL", "price": 600, "category_id": product["category_id"], "stock": 5}
    r = client.put(f"/products/{product['id']}", json=new)
    assert r.status_code == 200
    assert r.json()["name"] == "Лаванда XL"
    assert client.get(f"/products/{product['id']}").json()["price"] == 600


def test_update_product_not_found(client, category):
    new = {"name": "X", "price": 1, "category_id": category["id"]}
    assert client.put("/products/42", json=new).status_code == 404


def test_delete_product(client, product):
    r = client.delete(f"/products/{product['id']}")
    assert r.status_code == 204
    assert client.get(f"/products/{product['id']}").status_code == 404


def test_delete_product_not_found(client):
    assert client.delete("/products/42").status_code == 404


# customers
def test_create_customer(client):
    r = client.post("/customers", json={"full_name": "Анна", "email": "a@b.ru", "phone": "+7900"})
    assert r.status_code == 201
    assert r.json() == {"id": 1, "full_name": "Анна", "email": "a@b.ru", "phone": "+7900"}


def test_create_customer_missing_email_returns_422(client):
    assert client.post("/customers", json={"full_name": "Анна"}).status_code == 422


# orders
def test_create_order_calculates_total(client, customer, product):
    r = client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 3}],
    })
    assert r.status_code == 201
    body = r.json()
    assert body["total"] == 1350.0
    assert body["status"] == "new"
    assert body["items"][0]["unit_price"] == 450.0
    assert "created_at" in body


def test_create_order_multiple_items(client, customer, product, category):
    p2 = client.post("/products", json={"name": "Мята", "price": 100.5, "category_id": category["id"]}).json()
    r = client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [
            {"product_id": product["id"], "quantity": 1},
            {"product_id": p2["id"], "quantity": 2},
        ],
    })
    assert r.json()["total"] == 651.0


def test_create_order_unknown_customer_returns_400(client, product):
    r = client.post("/orders", json={"customer_id": 99, "items": [{"product_id": product["id"], "quantity": 1}]})
    assert r.status_code == 400
    assert r.json()["detail"] == "Customer does not exist"


def test_create_order_unknown_product_returns_400(client, customer):
    r = client.post("/orders", json={"customer_id": customer["id"], "items": [{"product_id": 99, "quantity": 1}]})
    assert r.status_code == 400
    assert "99" in r.json()["detail"]


def test_create_order_empty_items(client, customer):
    r = client.post("/orders", json={"customer_id": customer["id"], "items": []})
    assert r.status_code == 201
    assert r.json()["total"] == 0


def test_list_orders(client, customer, product):
    client.post("/orders", json={"customer_id": customer["id"], "items": [{"product_id": product["id"], "quantity": 1}]})
    r = client.get("/orders")
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_order_keeps_price_after_product_update(client, customer, product):
    oid = client.post("/orders", json={
        "customer_id": customer["id"],
        "items": [{"product_id": product["id"], "quantity": 1}],
    }).json()["id"]
    client.put(f"/products/{product['id']}", json={
        "name": "Лаванда", "price": 9999, "category_id": product["category_id"]})
    order = [o for o in client.get("/orders").json() if o["id"] == oid][0]
    assert order["total"] == 450.0
