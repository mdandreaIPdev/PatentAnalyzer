import sqlite3
import json

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\Litterv2bucketedThresholds (1).db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 80)
print("ACTUAL THEMIS DATABASE SCHEMA")
print("=" * 80)

# Look at a sample patent's bucket data
cursor.execute("SELECT pub_number, buckets_json FROM patents WHERE buckets_json IS NOT NULL LIMIT 1")
result = cursor.fetchone()

if result:
    pub_num, buckets_json = result
    print(f"\nSample Patent: {pub_num}")
    print("\nbuckets_json field content:")
    print("-" * 80)

    # Parse the JSON
    try:
        buckets_data = json.loads(buckets_json)
        print(f"Type: {type(buckets_data)}")
        print(f"Keys: {list(buckets_data.keys())[:5]}...")
        print(f"\nFirst bucket example:")
        first_bucket = list(buckets_data.keys())[0]
        print(f"Bucket: {first_bucket}")
        print(f"Data: {json.dumps(buckets_data[first_bucket], indent=2)}")
    except json.JSONDecodeError:
        print("Not valid JSON - raw content:")
        print(buckets_json[:500])

# Check buckets table
print("\n" + "=" * 80)
print("BUCKETS TABLE (Bucket Definitions)")
print("=" * 80)
cursor.execute("SELECT id, name FROM buckets ORDER BY id")
buckets = cursor.fetchall()
print(f"\nTotal buckets: {len(buckets)}")
for bucket_id, name in buckets[:5]:
    print(f"  {bucket_id}. {name}")
print("  ...")

# Check what fields are in json_result
print("\n" + "=" * 80)
print("JSON_RESULT FIELD")
print("=" * 80)
cursor.execute("SELECT pub_number, json_result FROM patents WHERE json_result IS NOT NULL LIMIT 1")
result = cursor.fetchone()
if result:
    pub_num, json_result = result
    try:
        data = json.loads(json_result)
        print(f"Sample patent: {pub_num}")
        print(f"JSON keys: {list(data.keys())}")
    except:
        print("Not valid JSON")

# Count patents with bucket data
cursor.execute("SELECT COUNT(*) FROM patents WHERE buckets_json IS NOT NULL")
count = cursor.fetchone()[0]
print(f"\n" + "=" * 80)
print(f"Patents with bucket analysis: {count:,} / {1124}")
print("=" * 80)

conn.close()
