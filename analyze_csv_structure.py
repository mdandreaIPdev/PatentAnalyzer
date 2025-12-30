import pandas as pd
import os

# File paths
legacy_csv = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\litterlegacy.csv"
primary_csv = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\CatLitterPrimaryThemisExport.csv"
bucket_csv = r"C:\Users\someb\OneDrive\Desktop\Dev\Patent Questions\CatLitterBucketDetailThemisExport.csv"

print("=" * 80)
print("CSV FILE STRUCTURE ANALYSIS")
print("=" * 80)

# Analyze each file
files = {
    "litterlegacy.csv": legacy_csv,
    "CatLitterPrimaryThemisExport.csv": primary_csv,
    "CatLitterBucketDetailThemisExport.csv": bucket_csv
}

for name, path in files.items():
    print(f"\n### {name}")
    print("-" * 80)

    # Read first few rows
    df = pd.read_csv(path, nrows=5)

    print(f"Columns ({len(df.columns)}):")
    for i, col in enumerate(df.columns, 1):
        print(f"  {i}. {col}")

    print(f"\nRow count: {len(pd.read_csv(path))}")
    print(f"File size: {os.path.getsize(path):,} bytes ({os.path.getsize(path)/1024/1024:.2f} MB)")

print("\n" + "=" * 80)
print("ANALYZING RELATIONSHIPS")
print("=" * 80)

# Check if publication_number is a common key
legacy_df = pd.read_csv(legacy_csv, nrows=100)
primary_df = pd.read_csv(primary_csv, nrows=100)
bucket_df = pd.read_csv(bucket_csv, nrows=100)

print("\nCommon columns across files:")
legacy_cols = set(legacy_df.columns)
primary_cols = set(primary_df.columns)
bucket_cols = set(bucket_df.columns)

print(f"\nLegacy ∩ Primary: {legacy_cols & primary_cols}")
print(f"Primary ∩ Bucket: {primary_cols & bucket_cols}")
print(f"Legacy ∩ Bucket: {legacy_cols & bucket_cols}")

# Check unique publication numbers
print(f"\nUnique patents in each file:")
if 'Publication Number' in legacy_df.columns:
    print(f"  Legacy: {legacy_df['Publication Number'].nunique()}")
if 'publication_number' in primary_df.columns:
    print(f"  Primary: {primary_df['publication_number'].nunique()}")
if 'Publication Number' in bucket_df.columns:
    print(f"  Bucket: {bucket_df['Publication Number'].nunique()}")

print("\n" + "=" * 80)
