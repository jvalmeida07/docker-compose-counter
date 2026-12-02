# DevOps Counter — Nginx + Frontend + Flask API + Redis

[![CI - Testes e Validacao Docker](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml/badge.svg)](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml)

Projeto prático de arquitetura **Full-Stack com foco em DevOps** utilizando **Docker Compose**, **Nginx** servindo o frontend estático e atuando como proxy reverso na porta `80`, API REST em **Python (Flask + Gunicorn)**, **Redis** com persistência de dados e pipeline de **CI no GitHub Actions**.

## Arquitetura

```text
Cliente (Navegador / curl)
        │
        ▼ HTTP :80
┌───────────────────────────────────────────┐
│            proxy-nginx (Nginx)            │  ← única porta exposta + headers de segurança
├────────────────────┬──────────────────────┤
│ location /         │ location /api/       │
│ (Frontend HTML/CSS │ location = /health   │
│  /JS estático :ro) │ (Proxy Reverso)      │
└────────────────────┴──────────┬───────────┘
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

- **Separação Frontend Estático vs API (Nginx):** O Nginx serve `HTML/CSS/JS` diretamente de `/usr/share/nginx/html` (montado em `:ro`), sem sobrecarregar o Python, e usa *path-based routing* para encaminhar `/api/*` e `/health` ao backend.
- **Hardening HTTP:** Headers de segurança (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`) aplicados diretamente no Nginx.
- **Isolamento de rede (`rede-app`):** Nem a API (`web:5000`) nem o banco (`banco-redis:6379`) têm portas publicadas no host — apenas o Nginx (`:80`) recebe conexões externas.
- **Servidor WSGI em produção (`Gunicorn`):** Múltiplos *workers* com logs enviados diretamente para `stdout`.
- **Segurança em contêiner (`non-root`):** Imagem `python:3.12-alpine` executando como usuário sem privilégios (`appuser`) e `.dockerignore` excluindo testes e arquivos de desenvolvimento.
- **Observabilidade e Healthchecks:** Endpoint `GET /health` testa ativamente o Redis (`200 OK` / `503 Service Unavailable`). Todos os 3 serviços possuem `healthcheck` e inicialização ordenada (`banco-redis` → `web` → `nginx`).
- **CI Automatizado (GitHub Actions):** Executa 6 testes unitários (`pytest`), valida o `docker-compose.yml`, sobe a stack completa, audita o usuário `non-root`, valida o frontend, API, persistência após `down`/`up` e reset.

## Endpoints da API

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/` | Dashboard web estático servido pelo Nginx |
| `GET` | `/api/visits` | Incrementa e retorna o total de acessos + hostname do contêiner |
| `POST` | `/api/reset` | Zera o contador no Redis |
| `GET` | `/health` | Verifica conectividade ativa com o Redis (`200` / `503`) |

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
├── frontend/
│   ├── app.js
│   ├── index.html
│   └── style.css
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

5. Acesse no navegador (porta padrão `80`):
   - Dashboard: `http://localhost`
   - Healthcheck: `http://localhost/health`
   - API JSON: `http://localhost/api/visits`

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
