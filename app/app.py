import os
import socket
import time
from flask import Flask, Response, g, jsonify, request
import redis
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, Histogram, generate_latest
app = Flask(__name__)

# Lê o endereço e a porta do banco a partir das variáveis de ambiente
redis_host = os.getenv("REDIS_HOST", "redis")
redis_port = int(os.getenv("REDIS_PORT", 6379))

cache = redis.Redis(
    host=redis_host,
    port=redis_port,
    decode_responses=True,
    socket_connect_timeout=2,
    socket_timeout=2,
)

REQUEST_COUNT = Counter(
    "app_http_requests_total",
    "Total de requisicoes HTTP recebidas",
    ["method", "endpoint", "status"],
)
REQUEST_LATENCY = Histogram(
    "app_http_request_duration_seconds",
    "Duracao das requisicoes HTTP em segundos",
    ["endpoint"],
)
VISITS_GAUGE = Gauge(
    "app_visits_current",
    "Valor atual do contador de visitas no Redis",
)

@app.before_request
def start_timer():
    g.start_time = time.perf_counter()


@app.after_request
def record_metrics(response):
    if request.path != "/metrics":
        duration = time.perf_counter() - getattr(g, "start_time", time.perf_counter())
        REQUEST_COUNT.labels(
            method=request.method,
            endpoint=request.path,
            status=str(response.status_code),
        ).inc()
        REQUEST_LATENCY.labels(endpoint=request.path).observe(duration)
    return response



@app.route("/")
def api_info():
    return jsonify(
        {
            "service": "docker-compose-counter-api",
            "hostname": socket.gethostname(),
            "endpoints": ["/api/visits", "/api/reset", "/health"],
        }
    ), 200


@app.route("/api/visits", methods=["GET"])
def contar_acessos():
    try:
        visitas = cache.incr("visitas")
        VISITS_GAUGE.set(visitas)
    except redis.RedisError:
        return jsonify({"error": "Redis indisponível"}), 503

    return jsonify(
        {
            "visits": visitas,
            "hostname": socket.gethostname(),
            "redis_host": redis_host,
        }
    ), 200


@app.route("/api/reset", methods=["POST"])
def resetar_acessos():
    try:
        cache.set("visitas", 0)
        VISITS_GAUGE.set(0)
    except redis.RedisError:
        return jsonify({"error": "Redis indisponível"}), 503

    return jsonify(
        {
            "visits": 0,
            "hostname": socket.gethostname(),
            "message": "Contador zerado com sucesso",
        }
    ), 200


@app.route("/health", methods=["GET"])
def health():
    try:
        cache.ping()
        return jsonify(
            {
                "status": "ok",
                "redis": "connected",
                "hostname": socket.gethostname(),
            }
        ), 200
    except redis.RedisError:
        return jsonify(
            {
                "status": "error",
                "redis": "disconnected",
                "hostname": socket.gethostname(),
            }
        ), 503
@app.route("/metrics", methods=["GET"])
def metrics():
    return Response(generate_latest(), mimetype=CONTENT_TYPE_LATEST)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
