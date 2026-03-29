import pytest
from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


def test_hello_default():
    response = client.get("/hello")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, World"}


def test_hello_with_name():
    response = client.get("/hello?name=John")
    assert response.status_code == 200
    assert response.json() == {"message": "Hello, John"}


def test_swagger_ui():
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_openapi_json():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "openapi" in response.text.lower()
