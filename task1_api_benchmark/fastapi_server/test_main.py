import pytest
from fastapi.testclient import TestClient
from main import app, count_primes


client = TestClient(app)


def test_count_primes():
    assert count_primes(10) == 4
    assert count_primes(100) == 25
    assert count_primes(1000) == 168
    assert count_primes(0) == 0
    assert count_primes(1) == 0
    assert count_primes(2) == 1


def test_primes_endpoint():
    response = client.get("/primes?limit=10")
    assert response.status_code == 200
    assert response.json() == {"count": 4}


def test_primes_endpoint_hundred():
    response = client.get("/primes?limit=100")
    assert response.status_code == 200
    assert response.json() == {"count": 25}


def test_primes_endpoint_invalid():
    response = client.get("/primes?limit=abc")
    assert response.status_code == 422
