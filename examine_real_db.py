import sqlite3
import os

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\Litterv2bucketedThresholds (1).db"

size = os.path.getsize(db_path)
print(f"File size: {size:,} bytes ({size/1024/1024:.2f} MB)")
print("=" * 80)

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Get all tables
cursor.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
tables = [row[0] for row in cursor.fetchall()]

print(f"\nFound {len(tables)} tables:\n")
for table in tables:
    print(f"### Table: {table}")

    # Get schema
    cursor.execute(f"PRAGMA table_info({table})")
    columns = cursor.fetchall()
    print("Columns:")
    for col in columns:
        pk = " [PRIMARY KEY]" if col[5] else ""
        print(f"  - {col[1]} ({col[2]}){pk}")

    # Get row count
    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]
    print(f"Row count: {count:,}")

    # Show sample row
    if count > 0:
        cursor.execute(f"SELECT * FROM {table} LIMIT 1")
        sample = cursor.fetchone()
        print(f"Sample row: {sample[:3] if len(sample) > 3 else sample}...")

    print("-" * 80)

# Get all views
cursor.execute("SELECT name FROM sqlite_master WHERE type='view' ORDER BY name")
views = [row[0] for row in cursor.fetchall()]

if views:
    print(f"\nFound {len(views)} views:")
    for view in views:
        print(f"  - {view}")

conn.close()
print("\n" + "=" * 80)
