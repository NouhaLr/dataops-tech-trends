"""Operational metadata: one row per pipeline run, in the schema ops of the warehouse."""
import datetime as dt

import duckdb


def record_run(db_path, flow_name, started_at, status, hn_rows=0, wiki_rows=0, error=None):
    """Append one row to ops.pipeline_runs. Times are stored in UTC."""
    finished_at = dt.datetime.now(dt.timezone.utc)
    con = duckdb.connect(db_path)
    con.execute("CREATE SCHEMA IF NOT EXISTS ops")
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS ops.pipeline_runs (
            flow        VARCHAR,
            started_at  TIMESTAMP,
            finished_at TIMESTAMP,
            duration_s  DOUBLE,
            status      VARCHAR,
            hn_rows     BIGINT,
            wiki_rows   BIGINT,
            error       VARCHAR
        )
        """
    )
    con.execute(
        "INSERT INTO ops.pipeline_runs VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            flow_name,
            started_at.replace(tzinfo=None),
            finished_at.replace(tzinfo=None),
            round((finished_at - started_at).total_seconds(), 1),
            status,
            hn_rows,
            wiki_rows,
            error,
        ],
    )
    con.close()


def hours_since_last_load(db_path):
    """Age in hours of the newest row of each raw table: {'hn_stories': 5.2, 'wiki_pageviews': 5.1}."""
    con = duckdb.connect(db_path, read_only=True)
    ages = {}
    for table in ("hn_stories", "wiki_pageviews"):
        ages[table] = con.execute(
            f"""
            select date_diff('minute', max(_loaded_at), current_timestamp::timestamp) / 60.0
            from raw.{table}
            """
        ).fetchone()[0]
    con.close()
    return ages
