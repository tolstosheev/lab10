import pytest
from fastapi.testclient import TestClient
from main import app


client = TestClient(app)


@pytest.mark.parametrize("name,expected", [
    ("World", "Hello, World"),
    ("John", "Hello, John"),
    ("", "Hello, "),
    ("Alice", "Hello, Alice"),
])
def test_hello_with_name(name, expected):
    response = client.get(f"/hello?name={name}")
    assert response.status_code == 200
    assert response.json() == {"message": expected}


@pytest.mark.parametrize("path,expected_status,expected_error", [
    ("/unknown", 404, "Not Found"),
    ("/api/v1/test", 404, "Not Found"),
    ("/hello/wrong", 404, "Not Found"),
])
def test_not_found(path, expected_status, expected_error):
    response = client.get(path)
    assert response.status_code == expected_status
    assert expected_error in response.text


@pytest.mark.parametrize("method", ["POST", "PUT", "DELETE", "PATCH"])
def test_method_not_allowed(method):
    response = client.request(method, "/hello")
    assert response.status_code == 405


def test_swagger_ui():
    response = client.get("/docs")
    assert response.status_code == 200
    assert "swagger" in response.text.lower()


def test_openapi_json():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "openapi" in data
    assert "paths" in data
    assert "/hello" in data["paths"]
    assert "get" in data["paths"]["/hello"]
    assert "hello" in data["paths"]["/hello"]["get"]["summary"].lower()


def test_openapi_errors_documented():
    response = client.get("/openapi.json")
    assert response.status_code == 200
    data = response.json()
    assert "components" in data
    assert "schemas" in data["components"]
