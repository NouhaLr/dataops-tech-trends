import os
import sys

import duckdb

con = duckdb.connect(os.environ.get("WAREHOUSE_PATH", "warehouse.duckdb"), read_only=True)
print(con.sql(sys.argv[1]).df().to_string(index=False))
con.close()
