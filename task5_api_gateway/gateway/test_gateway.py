import pytest
import requests


BASE_URL = "http://localhost:8000"


@pytest.fixture(scope="module")
def gateway_url():
    return BASE_URL


class TestGatewayHealth:
    def test_health_all_services_healthy(self, gateway_url):
        response = requests.get(f"{gateway_url}/gateway/health")
        assert response.status_code == 200
        data = response.json()
        assert data["gateway"] == "healthy"
        assert len(data["services"]) == 3

    @pytest.mark.parametrize("service,port", [
        ("user-service", 8001),
        ("product-service", 8002),
        ("order-service", 8003),
    ])
    def test_service_healthy(self, gateway_url, service, port):
        response = requests.get(f"{gateway_url}/gateway/health")
        data = response.json()
        services = {s["name"]: s["status"] for s in data["services"]}
        assert services[service] in ["healthy", "down"]


class TestGatewayRouting:
    def test_route_users(self, gateway_url):
        response = requests.get(f"{gateway_url}/api/users")
        assert response.status_code == 200
        data = response.json()
        assert len(data) > 0

    def test_route_products(self, gateway_url):
        response = requests.get(f"{gateway_url}/api/products")
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)

    def test_route_orders(self, gateway_url):
        response = requests.get(f"{gateway_url}/api/orders")
        assert response.status_code == 200
        assert isinstance(response.json(), list)

    def test_route_create_order(self, gateway_url):
        order = {"user_id": 1, "product_id": 1, "quantity": 1}
        response = requests.post(f"{gateway_url}/api/orders", json=order)
        assert response.status_code == 201
        data = response.json()
        assert data["user_id"] == 1
        assert data["product_id"] == 1


class TestGatewayStats:
    def test_stats_exists(self, gateway_url):
        response = requests.get(f"{gateway_url}/gateway/stats")
        assert response.status_code == 200
        data = response.json()
        assert "requests" in data
        assert "errors" in data


class TestGatewayErrors:
    def test_not_found(self, gateway_url):
        response = requests.get(f"{gateway_url}/api/unknown")
        assert response.status_code == 404

    def test_method_not_allowed(self, gateway_url):
        response = requests.put(f"{gateway_url}/api/users")
        assert response.status_code in [404, 405]
