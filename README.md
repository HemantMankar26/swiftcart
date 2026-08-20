# SwiftCart

Scalable e-commerce backend platform — product catalog, cart/order management,
and payment processing.

## Architecture

- **FastAPI** — REST API for products and orders
- **PostgreSQL** — normalized schema (`products`, `orders`, `order_items`) with
  transactional stock reservation on order creation
- **Redis** — read-through cache for the product listing endpoint (30s TTL),
  invalidated on writes; degrades gracefully to a DB read if Redis is down
- **Stripe API** — checkout creates a real PaymentIntent when `STRIPE_SECRET_KEY`
  is set, or a simulated one otherwise so the endpoint is testable without live keys

## Run it locally

```bash
docker compose up --build
```

API available at http://localhost:8000 (interactive docs at `/docs`).

## Usage

```bash
# Create a product
curl -X POST http://localhost:8000/products \
  -H "Content-Type: application/json" \
  -d '{"name": "Wireless Mouse", "price_cents": 1999, "stock": 25}'

# List products (served from cache after first request)
curl http://localhost:8000/products

# Place an order (reserves stock, computes total)
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_email": "buyer@example.com", "items": [{"product_id": "<id>", "quantity": 2}]}'

# Checkout (creates a Stripe PaymentIntent)
curl -X POST http://localhost:8000/orders/<order_id>/checkout
```

## Tests

```bash
pip install -r requirements.txt
pytest tests/ -v
```

Tests run against SQLite with Redis pointed at an unreachable host to exercise
the cache's graceful-degradation path (falls back to DB reads).

## Tech Stack

Python · FastAPI · PostgreSQL · SQLAlchemy · Redis · Stripe API · Docker · GitHub Actions
