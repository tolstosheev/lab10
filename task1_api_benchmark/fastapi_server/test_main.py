import pytest
from fastapi.testclient import TestClient
from main import app, count_primes


client = TestClient(app)


@pytest.mark.parametrize("limit,expected", [
    (0, 0),
    (1, 0),
    (2, 1),
    (10, 4),
    (100, 25),
    (1000, 168),
    (1000000, 78498),
])
def test_count_primes(limit, expected):
    assert count_primes(limit) == expected


@pytest.mark.parametrize("limit,expected", [
    (10, 4),
    (100, 25),
    (1000, 168),
])
def test_primes_endpoint(limit, expected):
    response = client.get(f"/primes?limit={limit}")
    assert response.status_code == 200
    assert response.json() == {"count": expected}


def test_primes_endpoint_invalid():
    response = client.get("/primes?limit=abc")
    assert response.status_code == 422
