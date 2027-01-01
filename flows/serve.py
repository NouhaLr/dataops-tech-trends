"""The process that stays up: it registers the flows in the Prefect server and runs them on time."""
from prefect import serve
from prefect.client.orchestration import get_client
from prefect.client.schemas.actions import GlobalConcurrencyLimitCreate
from prefect.exceptions import ObjectNotFound

from flows.pipeline import WAREHOUSE_LOCK, backfill, daily_pipeline, health_check


def ensure_warehouse_lock():
    """One run at a time may write the warehouse (DuckDB has a single writer)."""
    with get_client(sync_client=True) as client:
        try:
            client.read_global_concurrency_limit_by_name(WAREHOUSE_LOCK)
        except ObjectNotFound:
            client.create_global_concurrency_limit(GlobalConcurrencyLimitCreate(name=WAREHOUSE_LOCK, limit=1))

if __name__ == "__main__":
    ensure_warehouse_lock()
    serve(
        daily_pipeline.to_deployment(name="daily", cron="15 5 * * *"),   # every day at 05:15 UTC
        health_check.to_deployment(name="every-6h", cron="0 */6 * * *"),  # 00:00, 06:00, 12:00, 18:00 UTC
        backfill.to_deployment(name="manual"),                           # only when you press "Run"
    )
