from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, EmailStr

from .models import OrderStatus


class ProductCreate(BaseModel):
    name: str
    description: Optional[str] = None
    price_cents: int
    stock: int = 0


class ProductOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    price_cents: int
    stock: int

    class Config:
        from_attributes = True


class OrderItemIn(BaseModel):
    product_id: str
    quantity: int


class OrderCreate(BaseModel):
    customer_email: EmailStr
    items: List[OrderItemIn]


class OrderItemOut(BaseModel):
    product_id: str
    quantity: int
    unit_price_cents: int

    class Config:
        from_attributes = True


class OrderOut(BaseModel):
    id: str
    customer_email: str
    status: OrderStatus
    total_cents: int
    created_at: datetime
    items: List[OrderItemOut]

    class Config:
        from_attributes = True
