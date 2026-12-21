FROM python:3.13-slim

WORKDIR /app

# Dependencies first: Docker caches this layer while requirements.txt and wheels/ are unchanged.
COPY requirements.txt .
COPY wheels/ wheels/
RUN pip install --no-cache-dir --default-timeout=120 --find-links=wheels -r requirements.txt

COPY . .

ENV WAREHOUSE_PATH=/app/data/warehouse.duckdb \
    PUBLISHED_PATH=/app/data/published.duckdb \
    LANDING_DIR=/app/data/landing \
    DO_NOT_TRACK=1

# Default: run the daily pipeline once. docker compose gives each service its own command.
CMD ["python", "-m", "flows.pipeline", "daily"]