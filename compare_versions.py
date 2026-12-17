"""Compare row counts of every table between an old copy of the warehouse and the current one."""
import sys

import duckdb
import pandas as pd

old_path = sys.argv[1] if len(sys.argv) > 1 else "warehouse_v1.duckdb"

con = duckdb.connect()  # in-memory: we only read the two files
con.execute(f"ATTACH '{old_path}' AS old (READ_ONLY)")
con.execute("ATTACH 'warehouse.duckdb' AS new (READ_ONLY)")

tables = con.execute(
    """
    select distinct schema_name, table_name
    from duckdb_tables()
    where database_name in ('old', 'new')
    order by 1, 2
    """
).fetchall()

rows = []
for schema, table in tables:
    counts = []
    for db in ("old", "new"):
        try:
            counts.append(con.execute(f'select count(*) from {db}."{schema}"."{table}"').fetchone()[0])
        except duckdb.CatalogException:
            counts.append(None)  # table does not exist in this version
    rows.append((f"{schema}.{table}", *counts))

result = pd.DataFrame(rows, columns=["table", "old_rows", "new_rows"])
result = result.astype({"old_rows": "Int64", "new_rows": "Int64"})  # integers, empty = missing table
print(result.to_string(index=False))
con.close()
