import sqlite3
import os

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\littervsbucketedthresholds(1).db"

# Check file size
size = os.path.getsize(db_path)
print(f"File size: {size:,} bytes ({size/1024:.2f} KB)")

conn = sqlite3.connect(db_path)
cursor = conn.cursor()

# Try to get all objects in the database
cursor.execute("""
    SELECT type, name, tbl_name, sql
    FROM sqlite_master
    ORDER BY type, name
""")
objects = cursor.fetchall()

if objects:
    print(f"\nFound {len(objects)} database objects:\n")
    for obj in objects:
        print(f"Type: {obj[0]}")
        print(f"Name: {obj[1]}")
        print(f"Table: {obj[2]}")
        print(f"SQL: {obj[3]}")
        print("-" * 60)
else:
    print("\nNo database objects found (empty database)")

# Try to dump everything
cursor.execute("PRAGMA database_list")
print("\nDatabase list:")
for db in cursor.fetchall():
    print(f"  {db}")

conn.close()
