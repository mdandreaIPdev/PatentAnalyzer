"""
Unit tests for ThemisEmbedder
"""

import unittest
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.themis_db import ThemisDB
from app.themis_embedder import ThemisEmbedder
from app.themis_importer import ThemisImporter


class TestThemisEmbedder(unittest.TestCase):
    """Test ThemisEmbedder integration."""

    @classmethod
    def setUpClass(cls):
        """Set up test database and ensure it's optimized."""
        cls.test_db_path = Path(__file__).parent.parent / "Litterv2bucketedThresholds (1).db"

        if not cls.test_db_path.exists():
            raise FileNotFoundError(f"Test database not found: {cls.test_db_path}")

        # Ensure database is optimized
        import sqlite3
        conn = sqlite3.connect(str(cls.test_db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bucket_scores'")
        is_optimized = cursor.fetchone() is not None
        conn.close()

        if not is_optimized:
            print("\nOptimizing test database...")
            importer = ThemisImporter(str(cls.test_db_path))
            importer.optimize()
            print("Optimization complete")

    def test_embed_small_batch(self):
        """
        Test embedding a small batch of patents.

        Note: This test requires OpenAI API key and will make API calls.
        Skip if OPENAI_API_KEY not set.
        """
        import os
        if not os.environ.get('OPENAI_API_KEY'):
            self.skipTest("OPENAI_API_KEY not set")

        # Create limited test database with just 5 patents
        with ThemisDB(str(self.test_db_path)) as db:
            # Get just 5 patents
            patents_df = db.extract_patents()
            small_df = patents_df.head(5)

            # Create temporary test with these patents
            embedder = ThemisEmbedder(db)

            # Track progress
            progress_messages = []

            def track_progress(msg, pct):
                progress_messages.append((msg, pct))
                print(f"  {pct*100:.0f}% - {msg}")

            print("\nEmbedding 5 patents (this will take ~30-60 seconds)...")

            # This is a limited test - just verify it doesn't crash
            # Full embedding of 1,120 patents would take too long for unit test
            try:
                # Temporarily limit to 5 patents by modifying extract
                import pandas as pd
                original_extract = db.extract_patents

                def limited_extract():
                    return original_extract().head(5)

                db.extract_patents = limited_extract

                chunk_df, faiss_index, metadata = embedder.embed_patents(
                    batch_size=32,
                    progress_callback=track_progress
                )

                # Verify results
                self.assertGreater(len(chunk_df), 0, "Should have created chunks")
                self.assertIsNotNone(faiss_index, "Should have created FAISS index")
                self.assertEqual(len(metadata), len(chunk_df), "Metadata should match chunks")

                # Verify progress was tracked
                self.assertGreater(len(progress_messages), 0, "Should have progress updates")

                print(f"\n✓ Created {len(chunk_df)} chunks from 5 patents")
                print(f"✓ FAISS index size: {faiss_index.ntotal} vectors")

            finally:
                db.extract_patents = original_extract

    def test_search_similar(self):
        """
        Test semantic search (requires previous test to have run).

        Note: Requires OPENAI_API_KEY
        """
        import os
        if not os.environ.get('OPENAI_API_KEY'):
            self.skipTest("OPENAI_API_KEY not set")

        with ThemisDB(str(self.test_db_path)) as db:
            embedder = ThemisEmbedder(db)

            # Limit to 5 patents
            import pandas as pd
            original_extract = db.extract_patents

            def limited_extract():
                return original_extract().head(5)

            db.extract_patents = limited_extract

            try:
                print("\nEmbedding 5 patents for search test...")
                chunk_df, faiss_index, metadata = embedder.embed_patents(batch_size=32)

                print("Searching for 'starch'...")
                results = embedder.search_similar(
                    query="starch",
                    faiss_index=faiss_index,
                    metadata=metadata,
                    top_k=5
                )

                self.assertGreater(len(results), 0, "Should have search results")

                # Check result structure
                first_result = results[0]
                self.assertIn('publication_number', first_result)
                self.assertIn('score', first_result)
                self.assertIn('text', first_result)

                print(f"\n✓ Found {len(results)} results")
                print(f"  Top result: {first_result['publication_number']} (score: {first_result['score']:.3f})")

            finally:
                db.extract_patents = original_extract


if __name__ == '__main__':
    unittest.main()
