"""Fetch the last N days of Wikipedia pageviews for every tracked article."""
import argparse
import datetime as dt
import os
import time

from ingestion.landing import save_landing
from ingestion.load import load_wiki
from ingestion.wiki import build_session, fetch_pageviews, tracked_articles


def main(days=7):
    # Wikipedia days are UTC days, and today is never complete: stop at yesterday.
    end = dt.datetime.now(dt.timezone.utc).date() - dt.timedelta(days=1)
    start = end - dt.timedelta(days=days - 1)
    articles = tracked_articles()

    print(f"[1/3] Fetching {len(articles)} articles from {start} to {end}")
    session = build_session()
    rows = []
    for article in articles:
        article_rows = fetch_pageviews(session, article, start, end)
        print(f"      {article}: {len(article_rows)} days")
        rows.extend(article_rows)
        time.sleep(0.2)  # be polite: one request at a time

    print("[2/3] Archiving the raw answer in the landing zone")
    print(f"      {save_landing('wikipedia', rows)}")

    print("[3/3] Loading into DuckDB")
    total = load_wiki(rows, os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb"))
    print(f"      raw.wiki_pageviews now holds {total} rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=7, help="how many days back to (re)load")
    main(parser.parse_args().days)
