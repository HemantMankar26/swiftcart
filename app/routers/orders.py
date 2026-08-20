from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..cache import cache_invalidate
from .products import PRODUCTS_CACHE_KEY

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post("", response_model=schemas.OrderOut, status_code=201)
def create_order(order_in: schemas.OrderCreate, db: Session = Depends(get_db)):
    if not order_in.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    order = models.Order(customer_email=order_in.customer_email)
    total_cents = 0

    for item in order_in.items:
        product = db.query(models.Product).filter(models.Product.id == item.product_id).first()
        if not product:
            raise HTTPException(status_code=404, detail=f"Product {item.product_id} not found")
        if product.stock < item.quantity:
            raise HTTPException(
                status_code=409,
                detail=f"Insufficient stock for '{product.name}' (have {product.stock}, want {item.quantity})",
            )

        product.stock -= item.quantity  # reserve stock atomically within this transaction
        line_total = product.price_cents * item.quantity
        total_cents += line_total

        order.items.append(
            models.OrderItem(
                product_id=product.id,
                quantity=item.quantity,
                unit_price_cents=product.price_cents,
            )
        )

    order.total_cents = total_cents
    db.add(order)
    db.commit()
    db.refresh(order)
    cache_invalidate(PRODUCTS_CACHE_KEY)  # stock levels changed
    return order


@router.get("/{order_id}", response_model=schemas.OrderOut)
def get_order(order_id: str, db: Session = Depends(get_db)):
    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order


@router.post("/{order_id}/checkout")
def checkout_order(order_id: str, db: Session = Depends(get_db)):
    """
    Creates a Stripe PaymentIntent for the order total and returns the client
    secret for the frontend to confirm payment with. Requires STRIPE_SECRET_KEY
    to be set; falls back to a simulated intent id in dev/test so the endpoint
    is exercisable without real Stripe credentials.
    """
    import os

    order = db.query(models.Order).filter(models.Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order.status != models.OrderStatus.PENDING:
        raise HTTPException(status_code=409, detail=f"Order already {order.status}")

    stripe_key = os.getenv("STRIPE_SECRET_KEY")
    if stripe_key:
        import stripe
        stripe.api_key = stripe_key
        intent = stripe.PaymentIntent.create(
            amount=order.total_cents,
            currency="usd",
            metadata={"order_id": order.id},
        )
        intent_id = intent.id
        client_secret = intent.client_secret
    else:
        intent_id = f"sim_pi_{order.id[:8]}"
        client_secret = f"sim_secret_{order.id[:8]}"

    order.stripe_payment_intent_id = intent_id
    db.commit()

    return {"order_id": order.id, "payment_intent_id": intent_id, "client_secret": client_secret}
