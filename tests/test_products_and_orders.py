import os
os.environ["DATABASE_URL"] = "sqlite:///./test.db"
os.environ["REDIS_URL"] = "redis://nonexistent-host:6379/0"

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def _create_product(name="Test Widget", price_cents=999, stock=10):
    resp = client.post("/products", json={"name": name, "price_cents": price_cents, "stock": stock})
    assert resp.status_code == 201
    return resp.json()


def test_create_and_list_products():
    _create_product()
    resp = client.get("/products")
    assert resp.status_code == 200
    assert len(resp.json()) >= 1


def test_create_order_reduces_stock_and_computes_total():
    product = _create_product(name="Order Test Widget", price_cents=500, stock=5)

    resp = client.post(
        "/orders",
        json={"customer_email": "buyer@example.com", "items": [{"product_id": product["id"], "quantity": 2}]},
    )
    assert resp.status_code == 201
    order = resp.json()
    assert order["total_cents"] == 1000
    assert order["status"] == "PENDING"

    # stock should now be reduced
    resp = client.get(f"/products/{product['id']}")
    assert resp.json()["stock"] == 3


def test_order_fails_on_insufficient_stock():
    product = _create_product(name="Scarce Widget", price_cents=500, stock=1)
    resp = client.post(
        "/orders",
        json={"customer_email": "buyer@example.com", "items": [{"product_id": product["id"], "quantity": 5}]},
    )
    assert resp.status_code == 409


def test_checkout_simulated_without_stripe_key():
    product = _create_product(name="Checkout Widget", price_cents=500, stock=5)
    order_resp = client.post(
        "/orders",
        json={"customer_email": "buyer@example.com", "items": [{"product_id": product["id"], "quantity": 1}]},
    )
    order_id = order_resp.json()["id"]

    resp = client.post(f"/orders/{order_id}/checkout")
    assert resp.status_code == 200
    body = resp.json()
    assert body["order_id"] == order_id
    assert "payment_intent_id" in body
