"""The orchestration, with Prefect: the daily pipeline, the backfill and the health check.

What Prefect adds to the scripts you already have:
  - a schedule (every day at 05:15 UTC) instead of someone pressing a button;
  - automatic retries, with a delay, when an API has a hiccup;
  - one web page per run, with every step and its logs (http://localhost:4200);
  - an alert when a run fails.
"""
import datetime as dt
import os
import shutil
import subprocess
import time
from pathlib import Path

import requests
from prefect import flow, get_run_logger, task
from prefect.concurrency.sync import concurrency

from ingestion import storage
from ingestion.hn import fetch_stories
from ingestion.landing import save_landing
from ingestion.load import load_raw, load_wiki
from ingestion.ops import hours_since_last_load, record_run
from ingestion.wiki import build_session, fetch_pageviews, tracked_articles

MAX_AGE_HOURS = 26   # same promise as dbt source freshness and the dashboard
WAREHOUSE_LOCK = "warehouse"   # Prefect concurrency limit of 1, created by flows/serve.py


def warehouse_path():
    """The working warehouse: the pipeline writes here, the users never read it."""
    return os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb")


def published_path():
    """The published warehouse: a copy made only after every test passed. The dashboard reads it."""
    return os.environ.get("PUBLISHED_PATH", "published.duckdb")


# --- Tasks: one step each, each one retried on its own ------------------------------------

@task
def restore_warehouse():
    """On a brand-new machine (Docker volume or cloud server), start from the last published warehouse."""
    logger = get_run_logger()
    if Path(warehouse_path()).exists():
        logger.info(f"Working warehouse found: {warehouse_path()}")
    elif storage.download_if_exists(storage.WAREHOUSE_KEY, warehouse_path()):
        logger.info(f"Warehouse restored from the bucket {storage.bucket()}")
    else:
        logger.info("No warehouse anywhere: starting from an empty one")


@task(retries=3, retry_delay_seconds=[30, 120, 600])
def ingest_hn(hours: int) -> int:
    """Fetch the last N hours of HN, archive the raw answer, validate (Pandera) and load."""
    logger = get_run_logger()
    stories = fetch_stories(int(time.time()) - hours * 3600)
    path = save_landing("hn", stories)        # the raw answer first, even if the contract refuses it
    storage.upload(path, storage.landing_key(path))
    total = load_raw(stories, warehouse_path())
    logger.info(f"{len(stories)} stories fetched, raw.hn_stories holds {total} rows")
    return len(stories)


@task(retries=3, retry_delay_seconds=[30, 120, 600])
def ingest_wiki(days: int) -> int:
    """Fetch the last N complete days of Wikipedia views for every tracked article."""
    logger = get_run_logger()
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)   # today is never complete
    start = end - dt.timedelta(days=days - 1)
    session = build_session()
    rows = []
    for article in tracked_articles():
        rows.extend(fetch_pageviews(session, article, start, end))
        time.sleep(0.2)   # Wikimedia asks for one request at a time
    path = save_landing("wikipedia", rows)
    storage.upload(path, storage.landing_key(path))
    total = load_wiki(rows, warehouse_path())
    logger.info(f"{start} -> {end}: {len(rows)} rows fetched, raw.wiki_pageviews holds {total} rows")
    return len(rows)


@task
def run_dbt(*args: str):
    """Run one dbt command and copy its output into the Prefect logs. Red dbt = failed task."""
    logger = get_run_logger()
    result = subprocess.run(
        ["dbt", *args],
        capture_output=True,
        text=True,
        env={**os.environ, "WAREHOUSE_PATH": warehouse_path()},
    )
    for line in result.stdout.splitlines():
        logger.info(line)
    if result.returncode != 0:
        raise RuntimeError(f"dbt {' '.join(args)} failed (exit code {result.returncode}): see the logs above")


@task
def publish():
    """Write-audit-publish: the tests passed, so the users may now see this version."""
    logger = get_run_logger()
    target = Path(published_path())
    tmp = target.with_suffix(".tmp")
    shutil.copyfile(warehouse_path(), tmp)
    os.replace(tmp, target)   # atomic: the dashboard sees the old file or the new one, never half of it
    key = storage.upload(target, storage.WAREHOUSE_KEY)
    logger.info(f"Published to {target}" + (f" and s3://{storage.bucket()}/{key}" if key else ""))


# --- Alert ----------------------------------------------------------------------------------

def send_alert(text):
    """Post a message on Discord. Without a webhook, just print it (on your PC, in the CI)."""
    url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not url:
        print(f"[ALERT, no DISCORD_WEBHOOK_URL set] {text}")
        return
    requests.post(url, json={"content": text[:1900]}, timeout=10)


def alert_on_failure(flow, flow_run, state):
    """Prefect calls this function when a flow ends in failure."""
    send_alert(f"🔴 Tech Trends : le flow **{flow.name}** a échoué (run `{flow_run.name}`).\n{state.message}")


# --- Flows ----------------------------------------------------------------------------------

def _run_pipeline(name, hn_hours, wiki_days, dbt_args):
    # DuckDB accepts only ONE writer at a time. After a restart, Prefect can launch several
    # late runs at once: they now wait for each other instead of colliding on the file lock.
    with concurrency(WAREHOUSE_LOCK, occupy=1):
        _run_pipeline_alone(name, hn_hours, wiki_days, dbt_args)


def _run_pipeline_alone(name, hn_hours, wiki_days, dbt_args):
    db = warehouse_path()
    started_at = dt.datetime.now(dt.timezone.utc)
    hn_rows = wiki_rows = 0
    restore_warehouse()
    try:
        hn_rows = ingest_hn(hn_hours)
        wiki_rows = ingest_wiki(wiki_days)
        run_dbt(*dbt_args)          # write + audit: models AND tests
    except Exception as error:
        record_run(db, name, started_at, "failed", hn_rows, wiki_rows, str(error)[:500])
        raise                       # nothing is published, and the flow turns red
    record_run(db, name, started_at, "success", hn_rows, wiki_rows)
    publish()


@flow(name="daily-pipeline", on_failure=[alert_on_failure])
def daily_pipeline(hn_hours: int = 48, wiki_days: int = 7):
    """Every morning: ingest both sources, build and test with dbt, publish if everything is green.

    48 h of HN and 7 days of Wikipedia: each day is loaded several times, so one missed run
    is caught up the next day. No duplicates thanks to the primary keys (INSERT OR REPLACE).
    """
    _run_pipeline("daily-pipeline", hn_hours, wiki_days, ["build"])


@flow(name="backfill", on_failure=[alert_on_failure])
def backfill(hn_hours: int = 720, wiki_days: int = 60):
    """Replay the past (30 days of HN and 60 of Wikipedia by default). Running it twice changes nothing."""
    # The volume tests check that *yesterday* is complete: they say nothing about old days.
    _run_pipeline("backfill", hn_hours, wiki_days, ["build", "--exclude", "tag:volume"])


@flow(name="health-check")
def health_check(max_age_hours: float = MAX_AGE_HOURS):
    """Dead man's switch: even if the pipeline never started, someone is told the data is late."""
    logger = get_run_logger()
    if not Path(published_path()).exists():
        send_alert("🟠 Tech Trends : aucune base publiée. Le pipeline n'a encore jamais réussi.")
        raise RuntimeError("No published warehouse yet")
    ages = hours_since_last_load(published_path())
    logger.info(f"Age of the published data, in hours: {ages}")
    late = {table: age for table, age in ages.items() if age is None or age > max_age_hours}
    if late:
        details = ", ".join(f"{t} ({'jamais' if a is None else f'{a:.0f} h'})" for t, a in late.items())
        send_alert(f"🟠 Tech Trends : données en retard de plus de {max_age_hours:.0f} h : {details}.")
        raise RuntimeError(f"Late data: {late}")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Run one flow once (no Prefect server needed)")
    parser.add_argument("flow", choices=["daily", "backfill", "health"])
    parser.add_argument("--hn-hours", type=int)
    parser.add_argument("--wiki-days", type=int)
    args = parser.parse_args()
    options = {k: v for k, v in {"hn_hours": args.hn_hours, "wiki_days": args.wiki_days}.items() if v}

    if args.flow == "daily":
        daily_pipeline(**options)
    elif args.flow == "backfill":
        backfill(**options)
    else:
        health_check()
