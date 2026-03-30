import pytest
from fastapi.testclient import TestClient
import os


@pytest.fixture
def client():
    db_path = os.path.join(os.path.dirname(__file__), "test_users.db")
    os.environ["DB_PATH"] = db_path
    if os.path.exists(db_path):
        os.remove(db_path)
    from main import app, init_db
    init_db()
    with TestClient(app) as c:
        yield c
    if os.path.exists(db_path):
        os.remove(db_path)


class TestListUsers:
    def test_list_users(self, client):
        response = client.get("/users")
        assert response.status_code == 200
        assert isinstance(response.json(), list)


class TestGetUser:
    def test_get_user_not_found(self, client):
        response = client.get("/users/999")
        assert response.status_code == 404


class TestCreateUser:
    @pytest.mark.parametrize("name,email", [
        ("User1", "user1@test.com"),
        ("User2", "user2@test.com"),
        ("User3", "user3@test.com"),
    ])
    def test_create_user(self, client, name, email):
        new_user = {"name": name, "email": email}
        response = client.post("/users", json=new_user)
        assert response.status_code == 200
        data = response.json()
        assert data["name"] == name
        assert data["email"] == email
        assert "id" in data

    def test_create_user_duplicate_email(self, client):
        client.post("/users", json={"name": "Test", "email": "duplicate@test.com"})
        new_user = {"name": "Duplicate", "email": "duplicate@test.com"}
        response = client.post("/users", json=new_user)
        assert response.status_code == 400


class TestDeleteUser:
    def test_delete_user_not_found(self, client):
        response = client.delete("/users/999")
        assert response.status_code == 404
