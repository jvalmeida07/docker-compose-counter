# Stack Nginx + Flask + Redis com Docker Compose e CI

[![CI - Testes e Validacao Docker](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml/badge.svg)](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml)

Projeto prático de containerização, orquestração local e integração contínua utilizando **Docker Compose**, **Nginx** como proxy reverso na porta `80`, **Python (Flask + Gunicorn)**, **Redis** com persistência de dados e pipeline de **CI no GitHub Actions**.

## Arquitetura

```text
Cliente (Navegador / curl)
        │
        ▼ HTTP :80
┌──────────────────────┐
│  proxy-nginx (Nginx) │  ← única porta exposta no host
└──────────┬───────────┘
           │ rede-app (bridge interna)
           ▼ HTTP :5000
┌──────────────────────┐
│ app-contador (Flask  │  ← Gunicorn + usuário non-root (appuser)
│    + Gunicorn)       │
└──────────┬───────────┘
           │ rede-app (bridge interna)
           ▼ TCP :6379
┌──────────────────────┐
│ banco-redis (Redis)  │  ← AOF (--appendonly yes)
└──────────┬───────────┘
           │
           ▼
   [ dados-redis ]        ← Volume persistente
```

### Boas Práticas de DevOps Aplicadas

- **Proxy Reverso (`nginx`):** Nginx 1.27 Alpine exposto na porta `80` com arquivo de configuração montado em modo somente leitura (`:ro`), encaminhando tráfego para o serviço interno `web:5000`.
- **Isolamento de rede (`rede-app`):** Nem a aplicação (`web:5000`) nem o banco (`banco-redis:6379`) têm portas publicadas no host — apenas o Nginx recebe conexões externas.
- **Servidor WSGI em produção (`Gunicorn`):** Substitui o servidor de desenvolvimento do Flask por múltiplos *workers* com logs enviados diretamente para `stdout`.
- **Segurança (`non-root`):** A imagem `python:3.12-alpine` executa com usuário dedicado sem privilégios (`appuser`) e `.dockerignore` excluindo testes e arquivos desnecessários.
- **Observabilidade e Healthchecks:** Endpoint `GET /health` testa ativamente o Redis (`200 OK` / `503 Service Unavailable`). Todos os 3 serviços possuem `healthcheck` e ordem de inicialização resiliente (`banco-redis` → `web` → `nginx` via `condition: service_healthy`).
- **CI Automatizado (GitHub Actions):** A cada `push` ou `pull_request` na `main`, executa testes unitários (`pytest`), valida o `docker-compose.yml`, sobe a stack completa, audita o usuário `non-root` e testa a persistência de dados ponta a ponta.

## Estrutura do Projeto

```text
docker-compose-counter/
├── .github/
│   └── workflows/
│       └── ci.yml
├── app/
│   ├── tests/
│   │   └── test_app.py
│   ├── .dockerignore
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements-dev.txt
│   └── requirements.txt
├── nginx/
│   └── default.conf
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
   NGINX_PORT=80
   REDIS_HOST=banco-redis
   REDIS_PORT=6379
   ```

3. Suba a stack completa aguardando os healthchecks:

   ```bash
   docker compose up -d --build --wait
   ```

4. Verifique se os 3 serviços estão saudáveis (`healthy`):

   ```bash
   docker compose ps
   ```

5. Acesse no navegador (porta padrão `80`, sem precisar informar porta):
   - Contador: `http://localhost`
   - Healthcheck: `http://localhost/health`

## Validando as práticas de DevOps

### 1. Testes unitários (`pytest`)

```bash
pip install -r app/requirements-dev.txt
PYTHONPATH=app pytest app/tests -v
```

### 2. Persistência de dados

```bash
# Destrói os contêineres mantendo o volume dados-redis
docker compose down

# Sobe novamente e confirma que o contador manteve o histórico
docker compose up -d --wait
```

Para remover tudo, incluindo o volume persistente (zerando o contador):

```bash
docker compose down -v
```

### 3. Segurança (execução como usuário `non-root`)

```bash
docker exec app-contador whoami
# Saída esperada: appuser
```

### 4. Logs em tempo real

```bash
docker compose logs -f nginx web
```
