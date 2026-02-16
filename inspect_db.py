"""Quick script to inspect vantage.db tables and sample data."""
import sqlite3

conn = sqlite3.connect("vantage.db")
c = conn.cursor()

c.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = c.fetchall()

print("=== TABLES IN vantage.db ===")
for t in tables:
    name = t[0]
    count = c.execute(f"SELECT COUNT(1) FROM [{name}]").fetchone()[0]
    print(f"  {name}: {count} rows")

print()

for t in tables:
    name = t[0]
    info = c.execute(f"PRAGMA table_info([{name}])").fetchall()
    cols = [row[1] for row in info]
    # skip blob columns for display
    cols_safe = [col for col in cols if col != "file_data"]
    col_str = ", ".join(cols_safe)
    print(f"--- {name} (first 3 rows) ---")
    print(f"  Columns: {cols_safe}")
    rows = c.execute(f"SELECT {col_str} FROM [{name}] LIMIT 3").fetchall()
    for r in rows:
        print(f"  {r}")
    print()

conn.close()
