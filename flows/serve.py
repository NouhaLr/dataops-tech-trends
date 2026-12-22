"""The process that stays up: it registers the flows in the Prefect server and runs them on time."""
from prefect import serve

from flows.pipeline import backfill, daily_pipeline, health_check

if __name__ == "__main__":
    serve(
        daily_pipeline.to_deployment(name="daily", cron="15 5 * * *"),   # every day at 05:15 UTC
        health_check.to_deployment(name="every-6h", cron="0 */6 * * *"),  # 00:00, 06:00, 12:00, 18:00 UTC
        backfill.to_deployment(name="manual"),                           # only when you press "Run"
    )
