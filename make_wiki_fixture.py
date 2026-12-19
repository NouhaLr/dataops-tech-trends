"""Create the fixed Wikipedia sample used by the tests and the CI (run once, then commit the JSON)."""
import datetime as dt
import json

from ingestion.wiki import build_session, fetch_pageviews, tracked_articles

END = dt.date(2026, 12, 15)            # fixed dates: the CI always gets the same data
START = END - dt.timedelta(days=44)    # 45 days, enough history for the spike detector

session = build_session()
rows = []
for article in tracked_articles():
    article_rows = fetch_pageviews(session, article, START, END)
    print(f"{article}: {len(article_rows)} days")
    rows.extend(article_rows)

with open("tests/fixtures/wiki_sample.json", "w", encoding="utf-8") as f:
    json.dump(rows, f, indent=1)
print(f"Wrote {len(rows)} rows to tests/fixtures/wiki_sample.json")
