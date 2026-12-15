import sys

import duckdb

con = duckdb.connect("warehouse.duckdb", read_only=True)