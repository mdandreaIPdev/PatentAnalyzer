import pandas as pd

# Load the files
print("Loading CSV files...")
primary_df = pd.read_csv(r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\CatLitterPrimaryThemisExport.csv")
bucket_df = pd.read_csv(r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\CatLitterBucketDetailThemisExport.csv")

print("\n" + "=" * 80)
print("DATA MODEL ANALYSIS")
print("=" * 80)

# Check the relationship
print(f"\nPrimary Export:")
print(f"  Total patents: {len(primary_df)}")
print(f"  Columns: {list(primary_df.columns)}")

print(f"\nBucket Detail Export:")
print(f"  Total rows: {len(bucket_df)}")
print(f"  Unique patents: {bucket_df['Publication Number'].nunique()}")
print(f"  Unique buckets: {bucket_df['Bucket'].nunique()}")
print(f"  Rows per patent (avg): {len(bucket_df) / bucket_df['Publication Number'].nunique():.1f}")

# List all unique buckets
print(f"\nAll 28 Buckets:")
buckets = sorted(bucket_df['Bucket'].unique())
for i, bucket in enumerate(buckets, 1):
    print(f"  {i}. {bucket}")

# Sample one patent's bucket breakdown
sample_patent = bucket_df['Publication Number'].iloc[0]
sample_data = bucket_df[bucket_df['Publication Number'] == sample_patent]

print(f"\n" + "=" * 80)
print(f"EXAMPLE: Patent {sample_patent}")
print("=" * 80)
print(f"\nNumber of bucket rows: {len(sample_data)}")
print(f"\nTop 5 buckets by score:")
top_buckets = sample_data.nlargest(5, 'Relevance Score')[['Bucket', 'Relevance Score', 'Notable']]
for _, row in top_buckets.iterrows():
    notable_flag = " [NOTABLE]" if row['Notable'] else ""
    print(f"  {row['Bucket']:<35} {row['Relevance Score']:.2f}{notable_flag}")

# Check primary export bucket data structure
print(f"\n" + "=" * 80)
print("PRIMARY EXPORT - BUCKET STORAGE FORMAT")
print("=" * 80)

sample_primary = primary_df.iloc[0]
print(f"\nSample patent: {sample_primary['publication_number']}")
print(f"\nqualified_buckets (list): {sample_primary['qualified_buckets'][:200]}...")
print(f"\nbucket_scores (dict-like): {sample_primary['bucket_scores'][:300]}...")

print("\n" + "=" * 80)
print("ASSESSMENT FOR INTEGRATION")
print("=" * 80)

print("""
✅ WHAT THIS DATA MODEL SUPPORTS:

1. Patent-level queries (Primary Export):
   - Single row per patent with all metadata
   - bucket_scores stored as single field (needs parsing)
   - qualified_buckets stored as list
   - Overall relevancy_score available

2. Bucket-level queries (Bucket Detail Export):
   - Normalized structure: one row per patent-bucket combination
   - Easy filtering by bucket
   - Individual bucket rationales and excerpts
   - "Notable" flag per bucket

3. Key fields available:
   - publication_number (join key)
   - working_example (extracted embodiment)
   - relevancy_score (overall)
   - bucket scores (0-1 for each of 28 buckets)
   - rationales per bucket
   - threshold values used

❌ GAPS COMPARED TO IDEAL STRUCTURE:

1. No normalized SQLite database:
   - Data is in CSV only (slower queries)
   - No indexes for fast lookups
   - CSV parsing overhead for each query

2. bucket_scores field format:
   - Stored as string, not structured JSON
   - Needs parsing: "13. Post-Process Mechanical & Thermal: 1.0 | 17. Food: 1.0 | ..."
   - Not ideal for programmatic access

3. Missing useful aggregations:
   - No pre-computed bucket statistics
   - No assignee × bucket matrices
   - No temporal trend tables

4. No citation data:
   - Themis doesn't appear to integrate citation networks
   - Would need to pull from separate source
""")

print("\n" + "=" * 80)
