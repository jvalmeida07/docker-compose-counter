import os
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
def contar_acessos():
    try:
        visitas = cache.incr("visitas")
    except redis.RedisError:
        return (
            "<h1>Serviço temporariamente indisponível</h1>"
            "<p>Não foi possível conectar ao Redis.</p>",
            503,
        )

    return (
        "<h1>Stack Docker Compose funcionando!</h1>"
        f"<p>Total de acessos salvos no banco: <strong>{visitas}</strong></p>"
    )


@app.route("/health")
def health():
    try:
        cache.ping()
        return jsonify({"status": "ok", "redis": "connected"}), 200
    except redis.RedisError:
        return jsonify({"status": "error", "redis": "disconnected"}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
