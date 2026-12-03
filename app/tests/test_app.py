from unittest.mock import patch
import pytest
import redis

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_api_visits_sucesso(client):
    with patch("app.cache.incr", return_value=42):
        response = client.get("/api/visits")

    data = response.get_json()
    assert response.status_code == 200
    assert data["visits"] == 42
    assert "hostname" in data
    assert "redis_host" in data


def test_api_visits_erro_redis(client):
    with patch("app.cache.incr", side_effect=redis.ConnectionError("Redis offline")):
        response = client.get("/api/visits")

    assert response.status_code == 503
    assert response.get_json() == {"error": "Redis indisponível"}


def test_api_reset_sucesso(client):
    with patch("app.cache.set", return_value=True) as mock_set:
        response = client.post("/api/reset")

    data = response.get_json()
    mock_set.assert_called_once_with("visitas", 0)
    assert response.status_code == 200
    assert data["visits"] == 0
    assert "hostname" in data


def test_api_reset_erro_redis(client):
    with patch("app.cache.set", side_effect=redis.ConnectionError("Redis offline")):
        response = client.post("/api/reset")

    assert response.status_code == 503
    assert response.get_json() == {"error": "Redis indisponível"}


def test_health_ok(client):
    with patch("app.cache.ping", return_value=True):
        response = client.get("/health")

    data = response.get_json()
    assert response.status_code == 200
    assert data["status"] == "ok"
    assert data["redis"] == "connected"
    assert "hostname" in data


def test_health_erro_redis(client):
    with patch("app.cache.ping", side_effect=redis.ConnectionError("Redis offline")):
        response = client.get("/health")

    data = response.get_json()
    assert response.status_code == 503
    assert data["status"] == "error"
    assert data["redis"] == "disconnected"
    assert "hostname" in data



def test_metrics_endpoint(client):
    response = client.get("/metrics")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "app_http_requests_total" in body
    assert "app_visits_current" in body
