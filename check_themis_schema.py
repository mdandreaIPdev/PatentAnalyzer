import sqlite3

conn = sqlite3.connect('Litterv2bucketedThresholds (1).db')
cursor = conn.cursor()

# Check what's in body field
cursor.execute("SELECT pub_number, title, length(body), length(abstract) FROM patents LIMIT 3")
print("Sample patent field lengths:")
for row in cursor.fetchall():
    print(f"  {row[0]}: body={row[2]:,} chars, abstract={row[3]:,} chars")

# Check if body contains claims/description
cursor.execute("SELECT body FROM patents LIMIT 1")
body_sample = cursor.fetchone()[0]
if body_sample:
    print(f"\nBody field sample (first 500 chars):")
    print(body_sample[:500])
    print("\n...")

conn.close()
