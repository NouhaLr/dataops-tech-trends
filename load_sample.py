"""Load the small fixed sample used by the CI (no internet needed)."""
import json

from ingestion.load import load_raw

with open("tests/fixtures/hn_sample.json", encoding="utf-8") as f:
    stories = json.load(f)

print(f"raw.hn_stories holds {load_raw(stories)} rows")