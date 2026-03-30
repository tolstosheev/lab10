import sqlite3
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional
from contextlib import asynccontextmanager
import os

DB_PATH = os.getenv("DB_PATH", os.path.join(os.path.dirname(__file__), "products.db"))


def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            price REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    """)
    cursor.execute("SELECT COUNT(*) FROM products")
    if cursor.fetchone()[0] == 0:
        seed_products = [
            ("Laptop Pro", 1299.99, 15),
            ("Wireless Mouse", 29.99, 50),
            ("Mechanical Keyboard", 149.99, 25),
            ("Monitor 27\"", 399.99, 20),
            ("Webcam HD", 79.99, 30),
            ("Headphones", 199.99, 40),
            ("USB Hub", 24.99, 100),
            ("External SSD 1TB", 129.99, 35),
        ]
        cursor.executemany("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", seed_products)
    conn.commit()
    conn.close()


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


class Product(BaseModel):
    id: Optional[int] = None
    name: str
    price: float
    stock: int


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(lifespan=lifespan)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/products")
def list_products():
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, price, stock FROM products")
    products = [{"id": row[0], "name": row[1], "price": row[2], "stock": row[3]} for row in cursor.fetchall()]
    conn.close()
    return products


@app.get("/products/{product_id}")
def get_product(product_id: int):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT id, name, price, stock FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"id": row[0], "name": row[1], "price": row[2], "stock": row[3]}


@app.post("/products")
def create_product(product: Product):
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("INSERT INTO products (name, price, stock) VALUES (?, ?, ?)", 
                   (product.name, product.price, product.stock))
    product_id = cursor.lastrowid
    conn.commit()
    cursor.execute("SELECT id, name, price, stock FROM products WHERE id = ?", (product_id,))
    row = cursor.fetchone()
    result = {"id": row[0], "name": row[1], "price": row[2], "stock": row[3]}
    conn.close()
    return result


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8002, log_level="warning")
