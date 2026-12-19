# syntax=docker/dockerfile:1
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
COPY wheels/ wheels/
# This dbt dependency downloads a 56 MB file from GitHub at install time.
# We give it the file ourselves, so the build does not depend on that download.
# The cache mount keeps downloaded packages between builds, even after a failed build.
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install --no-index --find-links wheels dbt-core-experimental-parser==2.0.15 \
 && pip install --default-timeout=120 --retries 10 -r requirements.txt

COPY . .

ENV WAREHOUSE_PATH=/app/data/warehouse.duckdb

CMD ["sh", "-c", "mkdir -p /app/data && python run_ingestion.py && dbt build && python -m pytest"]