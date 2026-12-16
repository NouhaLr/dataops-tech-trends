"""Show that the entry contract blocks a bad batch: the table stays unchanged."""
import shutil

import duckdb
import pandera.pandas as pa

from ingestion.load import load_raw

DEMO_DB = "warehouse_demo.duckdb"
shutil.copy("warehouse.duckdb", DEMO_DB)  # never experiment on the real warehouse


def count_rows():
    con = duckdb.connect(DEMO_DB, read_only=True)
    n = con.execute("select count(*) from raw.hn_stories").fetchone()[0]
    con.close()
    return n


bad_story = {
    "objectID": "demo-1",
    "title": "A story with negative points",
    "url": None,
    "author": "demo",
    "points": -5,
    "num_comments": 0,
    "created_at_i": 1765000000,
}

print("rows before:", count_rows())
try:
    load_raw([bad_story], DEMO_DB)
    print("loaded: the contract did NOT block it")
except pa.errors.SchemaErrors as error:
    print("blocked by the contract:")
    print(error.failure_cases[["column", "check", "failure_case"]].to_string(index=False))
print("rows after: ", count_rows())
