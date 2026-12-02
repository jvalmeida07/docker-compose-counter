from unittest.mock import patch
import pytest
import redis

from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def test_contar_acessos_sucesso(client):
    with patch("app.cache.incr", return_value=42):
        response = client.get("/")

    assert response.status_code == 200
    assert "42" in response.get_data(as_text=True)


def test_contar_acessos_erro_redis(client):
    with patch("app.cache.incr", side_effect=redis.ConnectionError("Redis offline")):
        response = client.get("/")

    assert response.status_code == 503
    assert "temporariamente indisponível" in response.get_data(as_text=True)


def test_health_ok(client):
    with patch("app.cache.ping", return_value=True):
        response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok", "redis": "connected"}


def test_health_erro_redis(client):
    with patch("app.cache.ping", side_effect=redis.ConnectionError("Redis offline")):
        response = client.get("/health")

    assert response.status_code == 503
    assert response.get_json() == {"status": "error", "redis": "disconnected"}
