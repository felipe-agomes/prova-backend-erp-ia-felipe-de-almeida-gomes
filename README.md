# ERP Products API

API de produtos e estoque de um ERP, feita para a prova de back-end.

## Stack

FastAPI, SQLAlchemy (async) + asyncpg, PostgreSQL, Redis e Docker.

Dependências gerenciadas com `uv` (`pyproject.toml` + `uv.lock`). O Docker já instala o uv; não é necessário tê-lo no host.

## Como rodar

```bash
cp .env.example .env
docker compose up --build -d
```

- API: http://localhost:8000
- Swagger: http://localhost:8000/docs
- Health: http://localhost:8000/health/live

```bash
docker compose logs -f
docker compose down
```

## Desenvolvimento local

```bash
uv sync
cp .env.example .env
uv run uvicorn app.main:app --reload
```

## Qualidade

```bash
make check
```

## Estrutura

```
app/
  main.py
  core/
  api/v1/endpoints/
tests/
```

## Endpoints

| Método | Rota | Descrição |
|---|---|---|
| GET | `/health` | healthcheck |
| GET | `/health/live` | liveness |
| GET | `/health/ready` | readiness (Postgres + Redis) |
| GET | `/docs` | Swagger |

## Uso de IA

A preencher.

## Respostas teóricas

A preencher.
