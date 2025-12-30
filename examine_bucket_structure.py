import sqlite3
import json

db_path = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\Litterv2bucketedThresholds (1).db"
conn = sqlite3.connect(db_path)
cursor = conn.cursor()

print("=" * 80)
print("DETAILED BUCKET JSON STRUCTURE")
print("=" * 80)

cursor.execute("SELECT pub_number, buckets_json FROM patents WHERE buckets_json IS NOT NULL LIMIT 1")
result = cursor.fetchone()

if result:
    pub_num, buckets_json = result
    data = json.loads(buckets_json)

    print(f"\nSample Patent: {pub_num}")
    print("\nTop-level keys in buckets_json:")
    for key in data.keys():
        print(f"  - {key}")

    print("\n" + "=" * 80)
    print("BUCKETS ARRAY STRUCTURE")
    print("=" * 80)

    if 'buckets' in data and len(data['buckets']) > 0:
        print(f"\nNumber of buckets: {len(data['buckets'])}")
        print("\nFirst bucket (full structure):")
        first_bucket = data['buckets'][0]
        print(json.dumps(first_bucket, indent=2))

        print("\n" + "-" * 80)
        print("Second bucket (full structure):")
        if len(data['buckets']) > 1:
            second_bucket = data['buckets'][1]
            print(json.dumps(second_bucket, indent=2))

        print("\n" + "-" * 80)
        print("All bucket names and scores:")
        for bucket in data['buckets']:
            name = bucket.get('name', 'Unknown')
            score = bucket.get('score', 'N/A')
            notable = bucket.get('notable', False)
            notable_flag = " [NOTABLE]" if notable else ""
            print(f"  {name:<40} {score}{notable_flag}")

conn.close()
