from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from contextlib import asynccontextmanager

products_db = {}
next_id = 1


class Product(BaseModel):
    id: Optional[int] = None
    name: str
    price: float
    stock: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    global next_id
    products_db.clear()
    next_id = 1
    products_db[1] = {"id": 1, "name": "Laptop", "price": 999.99, "stock": 10}
    products_db[2] = {"id": 2, "name": "Phone", "price": 599.99, "stock": 25}
    products_db[3] = {"id": 3, "name": "Tablet", "price": 399.99, "stock": 15}
    next_id = 4
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/products")
def list_products():
    return list(products_db.values())


@app.get("/products/{product_id}")
def get_product(product_id: int):
    if product_id not in products_db:
        raise HTTPException(status_code=404, detail="Product not found")
    return products_db[product_id]


@app.post("/products")
def create_product(product: Product):
    global next_id
    product.id = next_id
    products_db[next_id] = product.model_dump()
    next_id += 1
    return products_db[next_id - 1]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="warning")
