from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from .. import models, schemas
from ..database import get_db
from ..cache import cache_get, cache_set, cache_invalidate

router = APIRouter(prefix="/products", tags=["products"])

PRODUCTS_CACHE_KEY = "products:all"


@router.get("", response_model=list[schemas.ProductOut])
def list_products(db: Session = Depends(get_db)):
    cached = cache_get(PRODUCTS_CACHE_KEY)
    if cached is not None:
        return cached

    products = db.query(models.Product).all()
    result = [schemas.ProductOut.model_validate(p).model_dump() for p in products]
    cache_set(PRODUCTS_CACHE_KEY, result, ttl_seconds=30)
    return result


@router.post("", response_model=schemas.ProductOut, status_code=201)
def create_product(product_in: schemas.ProductCreate, db: Session = Depends(get_db)):
    product = models.Product(**product_in.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    cache_invalidate(PRODUCTS_CACHE_KEY)
    return product


@router.get("/{product_id}", response_model=schemas.ProductOut)
def get_product(product_id: str, db: Session = Depends(get_db)):
    product = db.query(models.Product).filter(models.Product.id == product_id).first()
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product
