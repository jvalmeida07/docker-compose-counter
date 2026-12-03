# DevOps Counter — Nginx + Flask + Redis + Prometheus + Grafana + CI

[![CI - Testes e Validacao Docker](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml/badge.svg)](https://github.com/jvalmeida07/docker-compose-counter/actions/workflows/ci.yml)

Projeto prático de arquitetura **Full-Stack com foco em DevOps e Observabilidade** utilizando **Docker Compose**, **Nginx** como servidor estático e proxy reverso na porta `80`, API REST em **Python (Flask + Gunicorn)** instrumentada com **Prometheus**, dashboards provisionados como código no **Grafana**, persistência no **Redis** e pipeline de **CI no GitHub Actions**.

## Preview (Dashboard + Grafana ao vivo)

![Dashboard DevOps e Grafana](docs/preview.jpg)

## Arquitetura

```text
Cliente (Navegador / curl)
        │
        ▼ HTTP :80
┌───────────────────────────────────────────┐
│            proxy-nginx (Nginx)            │  ← única porta da app + headers HTTP
├────────────────────┬──────────────────────┤
│ location /         │ location /api/       │
│ (Frontend HTML/CSS │ location = /health   │
│  /JS estático :ro) │ (Proxy Reverso)      │
└────────────────────┴──────────┬───────────┘
                                │ rede-app (bridge interna)
                                ▼ HTTP :5000
                     ┌──────────────────────┐       GET /metrics (interno)
                     │ app-contador (Flask  │◄──────────────────────────────┐
                     │    + Gunicorn)       │                               │
                     └──────────┬───────────┘                      ┌────────┴────────┐
                                │ rede-app                         │   Prometheus    │ (:9090)
                                ▼ TCP :6379                        └────────▲────────┘
                     ┌──────────────────────┐                               │ PromQL
                     │ banco-redis (Redis)  │  ← AOF persistente   ┌────────┴────────┐
                     └──────────┬───────────┘                      │     Grafana     │ (:3000)
                                │                                  └─────────────────┘
                                ▼                                   (Provisioning :ro)
                        [ dados-redis ]
```

### Boas Práticas de DevOps Aplicadas

- **Separação Frontend Estático vs API (Nginx):** O Nginx serve `HTML/CSS/JS` diretamente de `/usr/share/nginx/html` (`:ro`) e usa *path-based routing* para encaminhar `/api/*` e `/health` ao backend.
- **Hardening HTTP e Rede Isolada (`rede-app`):** Headers de segurança (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`); nem a API (`:5000`), nem `/metrics`, nem o Redis (`:6379`) são expostos publicamente.
- **Servidor WSGI em produção (`Gunicorn`) + `non-root`:** Contêiner leve `python:3.12-alpine` rodando como usuário sem privilégios (`appuser`), `--workers 1 --threads 4` para concorrência compatível com métricas em memória e logs em `stdout`.
- **Healthchecks encadeados:** Todos os serviços possuem `healthcheck` e sobem em ordem garantida (`banco-redis` → `web` → `nginx` e `prometheus` → `grafana`).
- **Observabilidade como Código (*Monitoring as Code*):** API instrumentada com `prometheus-client` (`Counter`, `Histogram`, `Gauge`) e Grafana com datasource + dashboard versionados em YAML/JSON, ativados sob demanda via Docker Compose `profiles`.
- **CI Automatizado (GitHub Actions):** Executa 7 testes unitários (`pytest`), valida o `docker-compose.yml` (incluindo o profile `monitoring`), sobe a stack, audita `appuser`, verifica isolamento de `/metrics`, testa persistência após `down`/`up` e reset.

## Endpoints

| Método | Rota | Acesso | Descrição |
| :--- | :--- | :--- | :--- |
| `GET` | `/` | Público (`:80`) | Dashboard web estático servido pelo Nginx |
| `GET` | `/api/visits` | Público (`:80`) | Incrementa e retorna o total de acessos + hostname do contêiner |
| `POST` | `/api/reset` | Público (`:80`) | Zera o contador no Redis |
| `GET` | `/health` | Público (`:80`) | Verifica conectividade ativa com o Redis (`200` / `503`) |
| `GET` | `/metrics` | Interno (`web:5000`) | Métricas no formato Prometheus (coletado apenas na rede interna) |

## Estrutura do Projeto

```text
docker-compose-counter/
├── .github/workflows/ci.yml
├── app/
│   ├── tests/test_app.py
│   ├── .dockerignore
│   ├── app.py
│   ├── Dockerfile
│   ├── requirements-dev.txt
│   └── requirements.txt
├── docs/preview.jpg
├── frontend/
│   ├── app.js
│   ├── index.html
│   └── style.css
├── monitoring/
│   ├── prometheus.yml
│   └── grafana/
│       ├── dashboards/counter-overview.json
│       └── provisioning/
│           ├── dashboards/dashboards.yml
│           └── datasources/prometheus.yml
├── nginx/default.conf
├── .env.example
├── .gitignore
├── docker-compose.yml
└── README.md
```

## Como executar

1. Clone o repositório e crie o `.env`:

   ```bash
   git clone https://github.com/jvalmeida07/docker-compose-counter.git
   cd docker-compose-counter
   cp .env.example .env
   ```

2. **Modo enxuto** (Nginx + Flask + Redis):

   ```bash
   docker compose up -d --build --wait
   ```

3. **Modo completo com Observabilidade** (inclui Prometheus + Grafana):

   ```bash
   docker compose --profile monitoring up -d --build --wait
   ```

4. **Acesse no navegador:**
   - Dashboard da aplicação: `http://localhost`
   - Healthcheck: `http://localhost/health`
   - Prometheus (Targets): `http://localhost:9090/targets`
   - Grafana: `http://localhost:3000` *(credenciais definidas no `.env`; abra **Dashboards → DevOps Counter - Observabilidade**)*

## Validando as práticas de DevOps

### Testes unitários (`pytest`)

```bash
pip install -r app/requirements-dev.txt
PYTHONPATH=app pytest app/tests -v
```

### Persistência de dados no Redis

```bash
docker compose down
docker compose up -d --wait
# Para zerar tudo (incluindo volumes):
docker compose --profile monitoring down -v
```

### Auditoria de segurança (`non-root`)

```bash
docker exec app-contador whoami
# Saída esperada: appuser
```