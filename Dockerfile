FROM python:3.12-slim AS build

COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /bin/

WORKDIR /app
COPY . .
RUN uv sync --frozen --no-dev


FROM python:3.12-slim

RUN useradd --create-home app

WORKDIR /app
COPY --from=build --chown=app:app /app /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PATH="/app/.venv/bin:$PATH"

USER app

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
