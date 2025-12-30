"""
Emergency FAISS Index Save Script
Run this while keeping your flet_app.py window open.
This will re-run embedding and save the index to disk.
"""

import sys
from pathlib import Path

# Add app to path
sys.path.insert(0, str(Path(__file__).parent))

from app.db_cache import get_themis_db
from app.themis_embedder import ThemisEmbedder
from app.themis_importer import ThemisImporter
import faiss
import pickle

def save_embeddings():
    print("\n" + "="*60)
    print("EMERGENCY FAISS INDEX SAVE")
    print("="*60)

    # Get database path
    db_path = input("\nEnter the full path to your Themis database file: ").strip().strip('"')

    if not Path(db_path).exists():
        print(f"ERROR: Database not found at {db_path}")
        return

    print(f"\n✓ Found database: {db_path}")

    # Ask for save location
    save_dir = input("\nWhere do you want to save the index? (press Enter for current directory): ").strip().strip('"')
    if not save_dir:
        save_dir = Path(__file__).parent
    else:
        save_dir = Path(save_dir)

    save_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n✓ Will save to: {save_dir}")
    print("\nStarting embedding process...")
    print("This will take approximately 30 minutes.")
    print("Do NOT close this window or your flet_app window.\n")

    try:
        # Connect to DB
        print("Connecting to database...")
        db = get_themis_db(db_path)

        # Check if optimized
        if not db.is_optimized():
            print("Database not optimized. Optimizing now...")
            importer = ThemisImporter(db_path)
            importer.optimize(progress_callback=lambda msg, pct: print(f"  {msg} ({pct*100:.0f}%)"))
            db = get_themis_db(db_path)

        print("\n✓ Database ready")

        # Run embedding
        print("\nEmbedding patents (this takes time)...")
        embedder = ThemisEmbedder(db)

        def progress(msg, pct):
            print(f"  [{pct*100:3.0f}%] {msg}")

        chunk_df, faiss_index, metadata = embedder.embed_patents(
            batch_size=128,
            progress_callback=progress
        )

        print("\n✓ Embedding complete!")

        # Save FAISS index
        index_path = save_dir / "emergency_faiss.index"
        faiss.write_index(faiss_index, str(index_path))
        print(f"\n✓ Saved FAISS index: {index_path}")

        # Save metadata
        metadata_path = save_dir / "emergency_metadata.pkl"
        with open(metadata_path, 'wb') as f:
            pickle.dump(metadata, f)
        print(f"✓ Saved metadata: {metadata_path}")

        # Save database path for reference
        dbpath_file = save_dir / "emergency_dbpath.txt"
        dbpath_file.write_text(db_path)
        print(f"✓ Saved DB path reference: {dbpath_file}")

        print("\n" + "="*60)
        print("SUCCESS! Your embeddings are saved.")
        print("="*60)
        print("\nYou can now:")
        print("1. Close the flet_app window")
        print("2. Restart flet_app.py with the new code")
        print("3. Load this saved index using the Projects tab")
        print("="*60 + "\n")

    except Exception as ex:
        print(f"\n✗ ERROR: {ex}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    save_embeddings()
