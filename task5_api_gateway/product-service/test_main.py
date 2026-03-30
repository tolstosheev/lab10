import pytest
from fastapi.testclient import TestClient
import os


@pytest.fixture
def client():
    db_path = os.path.join(os.path.dirname(__file__), "test_products.db")
    os.environ["DB_PATH"] = db_path
    if os.path.exists(db_path):
        os.remove(db_path)
    from main import app, init_db
    init_db()
    with TestClient(app) as c:
        yield c
    if os.path.exists(db_path):
        os.remove(db_path)


class TestListProducts:
    def test_list_products(self, client):
        response = client.get("/products")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestGetProduct:
    def test_get_product_not_found(self, client):
        response = client.get("/products/999")
        assert response.status_code == 404


class TestCreateProduct:
    @pytest.mark.parametrize("name,price,stock", [
        ("Prod1", 99.99, 10),
        ("Prod2", 199.99, 20),
        ("Prod3", 299.99, 30),
    ])
    def test_create_product(self, client, name, price, stock):
        new_product = {"name": name, "price": price, "stock": stock}
        response = client.post("/products", json=new_product)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == name
        assert data["price"] == price
        assert data["stock"] == stock
        assert "id" in data
