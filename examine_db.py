import sqlite3
import os

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\littervsbucketedthresholds(1).db"

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [row[0] for row in cursor.fetchall()]
print("Tables in database:")
print("=" * 60)
for table in tables:
    print(f"  - {table}")

print("\n" + "=" * 60)
print("\nSchema for each table:")
print("=" * 60)

for table in tables:
    print(f"\n### Table: {table}")
    cursor.execute(f"PRAGMA table_info({table})")
    columns = cursor.fetchall()
    for col in columns:
        print(f"  {col[1]} ({col[2]})" + (" [PRIMARY KEY]" if col[5] else ""))

    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"  Row count: {count}")

    # Show sample data (first 2 rows)
    if count > 0:
        cursor.execute(f"SELECT * FROM {table} LIMIT 2")
        sample = cursor.fetchall()
        print(f"  Sample rows: {len(sample)}")

conn.close()
print("\n" + "=" * 60)
print("Database examination complete")
