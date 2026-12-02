import os
import socket
from flask import Flask, jsonify
import redis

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


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
