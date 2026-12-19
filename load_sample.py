"""Load the small fixed samples used by the CI (no internet needed)."""
import json
import os

from ingestion.load import load_raw, load_wiki

DB_PATH = os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb")

with open("tests/fixtures/hn_sample.json", encoding="utf-8") as f:
    print(f"raw.hn_stories holds {load_raw(json.load(f), DB_PATH)} rows")

with open("tests/fixtures/wiki_sample.json", encoding="utf-8") as f:
    print(f"raw.wiki_pageviews holds {load_wiki(json.load(f), DB_PATH)} rows")
