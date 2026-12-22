import tempfile
import time
from pathlib import Path

import duckdb

from ingestion.hn import fetch_stories
from ingestion.load import load_raw


def count_rows(db_path):
    con = duckdb.connect(db_path, read_only=True)
    n, n_distinct = con.execute(
        "SELECT count(*), count(DISTINCT story_id) FROM raw.hn_stories"
    ).fetchone()
    con.close()
    return n, n_distinct


def main():
    since_ts = int(time.time()) - 24 * 3600
    stories = fetch_stories(since_ts, max_pages=2)
    print(f"Fetched {len(stories)} stories (once)")

    with tempfile.TemporaryDirectory() as folder:
        db_path = str(Path(folder) / "test.duckdb")

        load_raw(stories, db_path)
        n1, d1 = count_rows(db_path)
        print(f"After load #1: {n1} rows, {d1} distinct story_id")

        load_raw(stories, db_path)
        n2, d2 = count_rows(db_path)
        print(f"After load #2: {n2} rows, {d2} distinct story_id")

    if n1 == n2 and n2 == d2:
        print("PASS: idempotent, no duplicates")
    else:
        print("FAIL: loading twice changed the result")
        raise SystemExit(1)


if __name__ == "__main__":
    main()
