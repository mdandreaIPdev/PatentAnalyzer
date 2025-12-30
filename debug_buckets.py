import sqlite3
import json

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\Litterv2bucketedThresholds (1).db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

cursor.execute("SELECT pub_number, buckets_json FROM patents WHERE buckets_json IS NOT NULL LIMIT 1")
result = cursor.fetchone()

if result:
    pub_num, buckets_json = result
    data = json.loads(buckets_json)

    print(f"Patent: {pub_num}")
    print(f"\nType of data['buckets']: {type(data['buckets'])}")
    print(f"data['buckets'] content:")
    print(json.dumps(data['buckets'], indent=2)[:2000])  # First 2000 chars

conn.close()
