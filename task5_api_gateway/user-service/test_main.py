import pytest
from fastapi.testclient import TestClient
from main import app, users_db, next_id


@pytest.fixture
def client():
    users_db.clear()
    users_db[1] = {"id": 1, "name": "Alice", "email": "alice@example.com"}
    users_db[2] = {"id": 2, "name": "Bob", "email": "bob@example.com"}
    with TestClient(app) as c:
        yield c


class TestListUsers:
    def test_list_users(self, client):
        response = client.get("/users")
        assert response.status_code == 200
        data = response.json()
        assert len(data) >= 2

    def test_list_users_contains(self, client):
        response = client.get("/users")
        assert response.status_code == 200
        users = response.json()
        names = [u["name"] for u in users]
        assert "Alice" in names
        assert "Bob" in names


class TestGetUser:
    def test_get_user_success(self, client):
        response = client.get("/users/1")
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Alice"
        assert data["email"] == "alice@example.com"

    def test_get_user_not_found(self, client):
        response = client.get("/users/999")
        assert response.status_code == 404


class TestCreateUser:
    def test_create_user(self, client):
        new_user = {"name": "Dave", "email": "dave@example.com"}
        response = client.post("/users", json=new_user)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == "Dave"
        assert data["email"] == "dave@example.com"
        assert "id" in data


class TestDeleteUser:
    def test_delete_user_success(self, client):
        response = client.delete("/users/1")
        assert response.status_code == 200

    def test_delete_user_not_found(self, client):
        response = client.delete("/users/999")
        assert response.status_code == 404
