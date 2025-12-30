"""
Unit tests for ThemisDB and ThemisImporter
"""

import unittest
import sqlite3
from pathlib import Path
import sys

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.themis_db import ThemisDB
from app.themis_importer import ThemisImporter


class TestThemisImporter(unittest.TestCase):
    """Test ThemisImporter validation and info methods."""

    @classmethod
    def setUpClass(cls):
        """Set up test database path."""
        cls.test_db_path = Path(__file__).parent.parent / "Litterv2bucketedThresholds (1).db"

        if not cls.test_db_path.exists():
            raise FileNotFoundError(f"Test database not found: {cls.test_db_path}")

    def test_validate_themis_db_valid(self):
        """Test validation of a valid Themis database."""
        is_valid, error = ThemisImporter.validate_themis_db(str(self.test_db_path))
        self.assertTrue(is_valid, f"Validation failed: {error}")
        self.assertIsNone(error)

    def test_validate_themis_db_nonexistent(self):
        """Test validation of nonexistent file."""
        is_valid, error = ThemisImporter.validate_themis_db("nonexistent.db")
        self.assertFalse(is_valid)
        self.assertIn("does not exist", error)

    def test_get_db_info(self):
        """Test getting database information."""
        info = ThemisImporter.get_db_info(str(self.test_db_path))

        self.assertIn('total_patents', info)
        self.assertIn('analyzed_patents', info)
        self.assertIn('bucket_count', info)
        self.assertIn('file_size_mb', info)
        self.assertIn('has_optimization', info)

        # Check expected values from our analysis
        self.assertEqual(info['total_patents'], 1124)
        self.assertEqual(info['analyzed_patents'], 1120)
        self.assertEqual(info['bucket_count'], 28)
        self.assertGreater(info['file_size_mb'], 0)


class TestThemisDB(unittest.TestCase):
    """Test ThemisDB class methods."""

    @classmethod
    def setUpClass(cls):
        """Set up test database connection."""
        cls.test_db_path = Path(__file__).parent.parent / "Litterv2bucketedThresholds (1).db"

        if not cls.test_db_path.exists():
            raise FileNotFoundError(f"Test database not found: {cls.test_db_path}")

        cls.db = ThemisDB(str(cls.test_db_path))

    @classmethod
    def tearDownClass(cls):
        """Close database connection."""
        cls.db.close()

    def test_initialization(self):
        """Test database initialization."""
        self.assertIsNotNone(self.db.conn)
        self.assertEqual(self.db.db_path, self.test_db_path)

    def test_initialization_invalid_path(self):
        """Test initialization with invalid path."""
        with self.assertRaises(FileNotFoundError):
            ThemisDB("nonexistent.db")

    def test_get_metadata(self):
        """Test getting database metadata."""
        metadata = self.db.get_metadata()

        self.assertEqual(metadata['total_patents'], 1124)
        self.assertEqual(metadata['analyzed_patents'], 1120)
        self.assertEqual(metadata['bucket_count'], 28)
        self.assertEqual(metadata['assignee_count'], 682)
        self.assertIsNotNone(metadata['year_range'])
        self.assertEqual(metadata['year_range'][0], '2000')
        self.assertEqual(metadata['year_range'][1], '2025')

    def test_list_buckets(self):
        """Test listing all buckets."""
        buckets = self.db.list_buckets()

        self.assertEqual(len(buckets), 28)
        # Verify buckets exist without checking specific names
        self.assertGreater(len(buckets), 0)
        # Verify all bucket names are strings
        for bucket in buckets:
            self.assertIsInstance(bucket, str)
            self.assertGreater(len(bucket), 0)

    def test_extract_patents(self):
        """Test extracting patents for embedding."""
        df = self.db.extract_patents()

        self.assertEqual(len(df), 1120)  # analyzed_patents count
        self.assertIn('Publication Number', df.columns)
        self.assertIn('Title', df.columns)
        self.assertIn('Abstract', df.columns)
        self.assertIn('Description', df.columns)
        self.assertIn('Assignee', df.columns)

        # Check first row has data
        first_row = df.iloc[0]
        self.assertIsNotNone(first_row['Publication Number'])
        self.assertIsNotNone(first_row['Title'])

    def test_context_manager(self):
        """Test using ThemisDB as context manager."""
        with ThemisDB(str(self.test_db_path)) as db:
            metadata = db.get_metadata()
            self.assertEqual(metadata['total_patents'], 1124)


class TestThemisDBOptimized(unittest.TestCase):
    """Test ThemisDB methods that require optimization."""

    @classmethod
    def setUpClass(cls):
        """Set up and optimize test database."""
        cls.test_db_path = Path(__file__).parent.parent / "Litterv2bucketedThresholds (1).db"

        if not cls.test_db_path.exists():
            raise FileNotFoundError(f"Test database not found: {cls.test_db_path}")

        # Check if already optimized
        conn = sqlite3.connect(str(cls.test_db_path))
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bucket_scores'")
        is_optimized = cursor.fetchone() is not None
        conn.close()

        if not is_optimized:
            print("\nOptimizing test database (this may take a minute)...")
            importer = ThemisImporter(str(cls.test_db_path))
            importer.optimize()
            print("Optimization complete")

        cls.db = ThemisDB(str(cls.test_db_path))

    @classmethod
    def tearDownClass(cls):
        """Close database connection."""
        cls.db.close()

    def test_is_optimized(self):
        """Test checking if database is optimized."""
        self.assertTrue(self.db.is_optimized())

    def test_get_bucket_scores(self):
        """Test getting bucket scores for a specific patent."""
        # Get first patent number
        df = self.db.extract_patents()
        pub_number = df.iloc[0]['Publication Number']

        scores = self.db.get_bucket_scores(pub_number)

        self.assertGreater(len(scores), 0)
        self.assertLessEqual(len(scores), 28)  # Max 28 buckets

        # Check structure
        first_score = scores[0]
        self.assertIn('bucket_name', first_score)
        self.assertIn('score', first_score)
        self.assertIn('rationale', first_score)
        self.assertIn('decision', first_score)
        self.assertIn('confidence', first_score)

        # Check sorted by score descending
        if len(scores) > 1:
            self.assertGreaterEqual(scores[0]['score'], scores[1]['score'])

    def test_find_bucket_leaders(self):
        """Test finding top patents in a bucket."""
        # Use first available bucket dynamically
        buckets = self.db.list_buckets()
        self.assertGreater(len(buckets), 0, "No buckets available for testing")
        test_bucket = buckets[0]
        
        results = self.db.find_bucket_leaders(test_bucket, top_n=10, min_score=0.7)

        self.assertLessEqual(len(results), 10)

        if len(results) > 0:
            # Check structure
            first_result = results[0]
            self.assertIn('pub_number', first_result)
            self.assertIn('assignee', first_result)
            self.assertIn('title', first_result)
            self.assertIn('score', first_result)
            self.assertGreaterEqual(first_result['score'], 0.7)

            # Check sorted by score descending
            if len(results) > 1:
                self.assertGreaterEqual(results[0]['score'], results[1]['score'])

    def test_get_landscape_summary(self):
        """Test getting bucket landscape summary."""
        summary = self.db.get_landscape_summary()

        self.assertEqual(len(summary), 28)  # One row per bucket

        # Check structure
        first_bucket = summary[0]
        self.assertIn('bucket_name', first_bucket)
        self.assertIn('patent_count', first_bucket)
        self.assertIn('avg_score', first_bucket)
        self.assertIn('qualified_count', first_bucket)

    def test_get_assignee_bucket_strength(self):
        """Test getting assignee strength across buckets."""
        # Get an assignee dynamically from the database
        df = self.db.extract_patents()
        assignees = df['Assignee'].dropna().unique()
        self.assertGreater(len(assignees), 0, "No assignees found in database")
        test_assignee = assignees[0]
        
        results = self.db.get_assignee_bucket_strength(test_assignee)

        if len(results) > 0:
            # Check structure
            first_result = results[0]
            self.assertIn('bucket_name', first_result)
            self.assertIn('patent_count', first_result)
            self.assertIn('avg_score', first_result)
            self.assertIn('qualified_count', first_result)

    def test_compare_patents(self):
        """Test comparing two patents."""
        # Get two patent numbers
        df = self.db.extract_patents()
        pub1 = df.iloc[0]['Publication Number']
        pub2 = df.iloc[1]['Publication Number']

        comparison = self.db.compare_patents(pub1, pub2)

        self.assertEqual(comparison['patent1'], pub1)
        self.assertEqual(comparison['patent2'], pub2)
        self.assertIn('differences', comparison)
        self.assertGreater(len(comparison['differences']), 0)

        # Check structure
        first_diff = comparison['differences'][0]
        self.assertIn('bucket_name', first_diff)
        self.assertIn('patent1_score', first_diff)
        self.assertIn('patent2_score', first_diff)
        self.assertIn('difference', first_diff)
        self.assertIn('abs_difference', first_diff)

        # Check sorted by abs_difference descending
        if len(comparison['differences']) > 1:
            self.assertGreaterEqual(
                comparison['differences'][0]['abs_difference'],
                comparison['differences'][1]['abs_difference']
            )

    def test_search_by_assignee(self):
        """Test searching patents by assignee."""
        # Get an assignee dynamically from the database
        df = self.db.extract_patents()
        assignees = df['Assignee'].dropna().unique()
        self.assertGreater(len(assignees), 0, "No assignees found in database")
        test_assignee = assignees[0]
        
        results = self.db.search_by_assignee(test_assignee, limit=5)

        self.assertLessEqual(len(results), 5)

        if len(results) > 0:
            first_result = results[0]
            self.assertIn('pub_number', first_result)
            self.assertIn('assignee', first_result)
            # Verify the assignee field contains the searched assignee (case-insensitive)
            self.assertIn(test_assignee.upper(), first_result['assignee'].upper())


if __name__ == '__main__':
    unittest.main()
