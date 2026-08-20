from fastapi import FastAPI

from .database import Base, engine
from .routers import products, orders

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SwiftCart",
    description="Scalable e-commerce backend platform",
    version="1.0.0",
)

app.include_router(products.router)
app.include_router(orders.router)


@app.get("/health")
def health():
    return {"status": "ok"}
