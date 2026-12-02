# Stack App + Banco com Docker Compose

Projeto prático de containerização e orquestração local utilizando **Docker Compose** para conectar uma aplicação web em **Python (Flask + Gunicorn)** a um banco de dados **Redis** com persistência de dados e boas práticas de produção.

## Arquitetura e Boas Práticas de Produção

- **App (`web`):** Aplicação Python/Flask servida com **Gunicorn** (servidor WSGI com múltiplos *workers* e logs em `stdout`), exposta na porta `5000`.
- **Segurança (`non-root`):** Imagem leve (`python:3.12-alpine`) executando com usuário dedicado sem privilégios (`appuser`), aplicando o Princípio do Menor Privilégio, além de `.dockerignore` para otimizar o contexto de build.
- **Observabilidade (`/health`):** Endpoint `GET /health` que valida a conectividade ativa com o Redis (`200 OK` quando saudável, `503 Service Unavailable` em falha), com timeouts configurados no cliente Redis.
- **Healthchecks e inicialização resiliente:** Ambos os serviços possuem `healthcheck` no Docker Compose, e o serviço `web` só inicia após o `banco-redis` atingir o estado `healthy` (`condition: service_healthy`).
- **Banco (`banco-redis`):** Redis 7 Alpine isolado na rede interna (sem porta exposta no host).
- **Rede (`rede-app`):** Rede `bridge` dedicada para comunicação interna entre os serviços.
- **Volume (`dados-redis`):** Armazenamento persistente com AOF (`--appendonly yes`) para manter o estado dos dados mesmo após destruir os contêineres.

## Estrutura do Projeto

```text
docker-compose-counter/
├── app/
│   ├── .dockerignore
│   ├── app.py
│   ├── Dockerfile
│   └── requirements.txt
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Como executar

1. Clone o repositório:

   ```bash
   git clone https://github.com/jvalmeida07/docker-compose-counter.git
   cd docker-compose-counter
   ```

2. Crie o arquivo `.env` na raiz do projeto a partir do modelo:

   ```bash
   cp .env.example .env
   ```

   Conteúdo esperado:

   ```env
   APP_PORT=5000
   REDIS_HOST=banco-redis
   REDIS_PORT=6379
   ```

3. Suba os contêineres:

   ```bash
   docker compose up -d --build
   ```

4. Verifique se ambos os serviços estão saudáveis (`healthy`):

   ```bash
   docker compose ps
   ```

5. Acesse no navegador:
   - Contador: `http://localhost:5000`
   - Healthcheck: `http://localhost:5000/health`

## Validando as práticas de DevOps

### 1. Persistência de dados

```bash
# Destrói os contêineres mantendo o volume dados-redis
docker compose down

# Sobe novamente e confirma que o contador manteve o histórico
docker compose up -d
```

Para remover tudo, incluindo o volume persistente (zerando o contador):

```bash
docker compose down -v
```

### 2. Segurança (execução como usuário `non-root`)

```bash
docker exec app-contador whoami
# Saída esperada: appuser
```

### 3. Logs em tempo real (Gunicorn em `stdout`)

```bash
docker compose logs -f web
```
