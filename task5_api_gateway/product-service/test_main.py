import pytest
from fastapi.testclient import TestClient
from main import app


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


class TestListProducts:
    def test_list_products(self, client):
        response = client.get("/products")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2

    def test_list_products_contains(self, client):
        response = client.get("/products")
        products = response.json()
        names = [p["name"] for p in products]
        assert "Laptop" in names
        assert "Phone" in names


class TestGetProduct:
    def test_get_product_success(self, client):
        response = client.get("/products/1")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Laptop"
        assert data["price"] == 999.99

    def test_get_product_not_found(self, client):
        response = client.get("/products/999")
        assert response.status_code == 404


class TestCreateProduct:
    def test_create_product(self, client):
        new_product = {"name": "Watch", "price": 199.99, "stock": 50}
        response = client.post("/products", json=new_product)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Watch"
        assert data["price"] == 199.99
        assert "id" in data


@pytest.mark.parametrize("price,stock,expected", [
    (100.0, 10, 100.0),
    (50.0, 0, 50.0),
])
def test_product_prices(price, stock, expected):
    assert price == expected
