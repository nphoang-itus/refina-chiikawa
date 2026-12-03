# syntax=docker/dockerfile:1
# Build context: the repository root (ARCHITECTURE §10).
#   docker build -f backend/Dockerfile .

# Stage 1: build the frontend.
FROM node:22-bookworm-slim AS web
WORKDIR /src/frontend
RUN corepack enable
COPY frontend/package.json frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile
COPY frontend/ ./
RUN pnpm build

# Stage 2: the Python runtime with the built frontend.
FROM python:3.12-slim-bookworm AS app
COPY --from=ghcr.io/astral-sh/uv:0.13.12 /uv /usr/local/bin/uv
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never
WORKDIR /app/backend
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY backend/app ./app
COPY backend/config ./config
COPY backend/content ./content
COPY backend/prompts ./prompts
COPY --from=web /src/frontend/dist /app/frontend/dist
RUN useradd --system --uid 10001 --no-create-home refina \
    && mkdir /data && chown refina /data
USER refina
ENV PATH=/app/backend/.venv/bin:$PATH \
    REFINA_ENV=production \
    REFINA_DB_PATH=/data/refina.db
EXPOSE 8000
# One worker (the review semaphore is in-process); trust forwarded headers only
# from the proxy address in REFINA_FORWARDED_ALLOW_IPS (F6 “Client IP”).
CMD ["sh", "-c", "exec uvicorn app.main:create_app --factory --host 0.0.0.0 --port 8000 --workers 1 --proxy-headers --forwarded-allow-ips \"${REFINA_FORWARDED_ALLOW_IPS:-127.0.0.1}\""]
