import os
from flask import Flask
import redis

app = Flask(__name__)

# Lê o endereço e a porta do banco a partir das variáveis de ambiente
redis_host = os.getenv("REDIS_HOST", "redis")
redis_port = int(os.getenv("REDIS_PORT", 6379))

cache = redis.Redis(host=redis_host, port=redis_port, decode_responses=True)


@app.route("/")
def contar_acessos():
    visitas = cache.incr("visitas")
    return (
        "<h1>Stack Docker Compose funcionando!</h1>"
        f"<p>Total de acessos salvos no banco: <strong>{visitas}</strong></p>"
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
