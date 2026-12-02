# Stack App + Banco com Docker Compose

Projeto prático de containerização e orquestração local utilizando **Docker Compose** para conectar uma aplicação web em **Python (Flask)** a um banco de dados **Redis** com persistência de dados.

## Arquitetura

- **App (`web`):** Aplicação web em Python/Flask exposta na porta `5000`.
- **Banco (`banco-redis`):** Redis 7 Alpine isolado na rede interna (sem porta exposta no host).
- **Rede (`rede-app`):** Rede `bridge` dedicada para comunicação interna entre os serviços.
- **Volume (`dados-redis`):** Armazenamento persistente com AOF (`--appendonly yes`) para manter o estado dos dados mesmo após destruir os contêineres.

## Estrutura do Projeto

```text
docker-compose-counter/
├── app/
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

2. Crie o arquivo `.env` na raiz do projeto (você pode copiar do `.env.example`):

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

4. Verifique os serviços em execução:

   ```bash
   docker compose ps
   ```

5. Acesse no navegador: `http://localhost:5000`

## Validando a persistência de dados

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
