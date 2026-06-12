FROM python:3.12-slim AS deps
WORKDIR /build
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip \
 && pip install --no-cache-dir .

FROM python:3.12-slim AS runtime
WORKDIR /app

COPY --from=deps /usr/local/lib/python3.12 /usr/local/lib/python3.12
COPY --from=deps /usr/local/bin/uvicorn /usr/local/bin/uvicorn

COPY app/ ./app/
COPY frontend/ ./frontend/
COPY fixtures/ ./fixtures/
COPY pyproject.toml ./

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8080 \
    APM_MODE=auto \
    FRONTEND_DIR=/app/frontend \
    FIXTURES_DIR=/app/fixtures

EXPOSE 8080

RUN apt-get update && apt-get install -y --no-install-recommends curl \
 && rm -rf /var/lib/apt/lists/*

HEALTHCHECK --interval=10s --timeout=3s --start-period=15s --retries=3 \
  CMD curl -fsS http://localhost:8080/healthz || exit 1

RUN useradd -r -u 1000 -m apm
USER apm

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080"]
