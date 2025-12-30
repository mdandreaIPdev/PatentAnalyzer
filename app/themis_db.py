"""
Themis Database Interface

Provides access to Themis landscape analysis database with optimized queries
for bucket scores, patent data, and competitive intelligence.
"""

import sqlite3
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple
import pandas as pd


class ThemisDB:
    """
    Interface to Themis landscape analysis database.

    Provides methods for querying bucket scores, patent data,
    and landscape statistics.
    """

    def __init__(self, db_path: str):
        """
        Initialize connection to Themis database.

        Args:
            db_path: Path to Themis .db file

        Raises:
            FileNotFoundError: If database file doesn't exist
            ValueError: If database schema is invalid
        """
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            raise FileNotFoundError(f"Themis database not found: {db_path}")

        # Use check_same_thread=False to allow usage across threads (e.g., in async chatbot calls)
        # This is safe for read-only operations
        self.conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self._validate_schema()
        self._is_optimized = self._check_optimization()

    def _validate_schema(self) -> None:
        """
        Validate database has expected Themis schema.

        Raises:
            ValueError: If required tables are missing
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
        tables = {row[0] for row in cursor.fetchall()}

        required = {'patents', 'buckets'}
        if not required.issubset(tables):
            raise ValueError(f"Invalid Themis DB. Missing tables: {required - tables}")

    def _check_optimization(self) -> bool:
        """Check if database has been optimized (bucket_scores table exists)."""
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bucket_scores'")
        return cursor.fetchone() is not None

    def is_optimized(self) -> bool:
        """Return whether database has been optimized."""
        return self._is_optimized

    def extract_patents(self) -> pd.DataFrame:
        """
        Extract all patents with full text for embedding.

        Returns:
            DataFrame with columns:
            - Publication Number
            - Title
            - Abstract
            - Description (from body field)
            - Assignee
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT
                pub_number as "Publication Number",
                title as "Title",
                abstract as "Abstract",
                body as "Description",
                standardized_current_assignee as "Assignee"
            FROM patents
            WHERE bucketing_error = 0
        """)

        rows = cursor.fetchall()
        return pd.DataFrame(rows, columns=[
            "Publication Number", "Title", "Abstract", "Description", "Assignee"
        ])

    def get_metadata(self) -> Dict:
        """
        Get database statistics (patent count, bucket count, etc.).

        Returns:
            Dict with keys: total_patents, analyzed_patents, bucket_count,
            assignee_count, year_range
        """
        cursor = self.conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM patents")
        total_patents = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM patents WHERE bucketing_error = 0")
        analyzed_patents = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM buckets")
        bucket_count = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT standardized_current_assignee) FROM patents WHERE standardized_current_assignee IS NOT NULL")
        assignee_count = cursor.fetchone()[0]

        cursor.execute("SELECT MIN(app_year), MAX(app_year) FROM patents WHERE app_year IS NOT NULL")
        year_range = cursor.fetchone()

        return {
            'total_patents': total_patents,
            'analyzed_patents': analyzed_patents,
            'bucket_count': bucket_count,
            'assignee_count': assignee_count,
            'year_range': (year_range[0], year_range[1]) if year_range[0] else None
        }

    def list_buckets(self) -> List[str]:
        """
        Get list of all bucket names in this project.

        Returns:
            List of bucket names sorted alphabetically
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT name FROM buckets WHERE status='active' ORDER BY name")
        return [row[0] for row in cursor.fetchall()]

    def get_bucket_scores(self, pub_number: str) -> List[Dict]:
        """
        Get all bucket scores for a patent.

        Args:
            pub_number: Publication number (e.g., 'US10123456B2')

        Returns:
            List of dicts with keys: bucket_name, score, rationale, decision, confidence

        Raises:
            RuntimeError: If database not optimized
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before querying bucket scores. Call optimize() first.")

        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT bucket_name, score, rationale, decision, confidence
            FROM bucket_scores
            WHERE pub_number = ?
            ORDER BY score DESC
        """, (pub_number,))

        return [dict(row) for row in cursor.fetchall()]

    def find_bucket_leaders(self, bucket_name: str, top_n: int = 20,
                           min_score: float = 0.0) -> List[Dict]:
        """
        Find top patents in a specific bucket.

        Args:
            bucket_name: Name of the bucket
            top_n: Number of top results to return
            min_score: Minimum score threshold (0.0-1.0)

        Returns:
            List of dicts with keys: pub_number, assignee, title, score, rationale, decision

        Raises:
            RuntimeError: If database not optimized
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before querying bucket scores. Call optimize() first.")

        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT pub_number, assignee, title, score, rationale, decision
            FROM bucket_scores
            WHERE bucket_name = ? AND score >= ?
            ORDER BY score DESC
            LIMIT ?
        """, (bucket_name, min_score, top_n))

        return [dict(row) for row in cursor.fetchall()]

    def get_landscape_summary(self) -> List[Dict]:
        """
        Get summary statistics for all buckets.

        Returns:
            List of dicts with bucket stats (patent_count, avg_score, qualified_count, etc.)

        Raises:
            RuntimeError: If database not optimized
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before querying views. Call optimize() first.")

        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM v_bucket_summary")
        return [dict(row) for row in cursor.fetchall()]

    def get_assignee_bucket_strength(self, assignee: str) -> List[Dict]:
        """
        Get bucket scores for all patents by an assignee.

        Args:
            assignee: Company/assignee name (partial match supported)

        Returns:
            List of dicts with keys: bucket_name, patent_count, avg_score,
            max_score, qualified_count

        Raises:
            RuntimeError: If database not optimized
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before querying views. Call optimize() first.")

        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT bucket_name, patent_count, avg_score, max_score, qualified_count
            FROM v_assignee_bucket_matrix
            WHERE assignee LIKE ?
            ORDER BY avg_score DESC
        """, (f"%{assignee}%",))

        return [dict(row) for row in cursor.fetchall()]

    def compare_patents(self, pub_number1: str, pub_number2: str) -> Dict:
        """
        Compare bucket scores of two patents side-by-side.

        Args:
            pub_number1: First patent publication number
            pub_number2: Second patent publication number

        Returns:
            Dict with keys: patent1, patent2, differences (list of bucket comparisons)

        Raises:
            RuntimeError: If database not optimized
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before querying bucket scores. Call optimize() first.")

        scores1 = self.get_bucket_scores(pub_number1)
        scores2 = self.get_bucket_scores(pub_number2)

        scores1_dict = {s['bucket_name']: s for s in scores1}
        scores2_dict = {s['bucket_name']: s for s in scores2}

        # Get union of all buckets
        all_buckets = set(scores1_dict.keys()) | set(scores2_dict.keys())

        differences = []
        for bucket in all_buckets:
            s1 = scores1_dict.get(bucket, {}).get('score', 0.0)
            s2 = scores2_dict.get(bucket, {}).get('score', 0.0)
            diff = s1 - s2

            differences.append({
                'bucket_name': bucket,
                'patent1_score': s1,
                'patent2_score': s2,
                'difference': diff,
                'abs_difference': abs(diff)
            })

        differences.sort(key=lambda x: x['abs_difference'], reverse=True)

        return {
            'patent1': pub_number1,
            'patent2': pub_number2,
            'differences': differences
        }

    def search_by_assignee(self, assignee: str, bucket_name: Optional[str] = None,
                          min_score: float = 0.0, limit: int = 100) -> List[Dict]:
        """
        Search patents by assignee, optionally filtered by bucket.

        Args:
            assignee: Company/assignee name (partial match)
            bucket_name: Optional bucket filter
            min_score: Minimum bucket score (if bucket_name specified)
            limit: Maximum results

        Returns:
            List of dicts with patent info and scores
        """
        if not self._is_optimized:
            raise RuntimeError("Database must be optimized before searching. Call optimize() first.")

        cursor = self.conn.cursor()

        if bucket_name:
            cursor.execute("""
                SELECT DISTINCT pub_number, assignee, title, score
                FROM bucket_scores
                WHERE assignee LIKE ? AND bucket_name = ? AND score >= ?
                ORDER BY score DESC
                LIMIT ?
            """, (f"%{assignee}%", bucket_name, min_score, limit))
        else:
            cursor.execute("""
                SELECT DISTINCT pub_number, assignee, title, MAX(score) as score
                FROM bucket_scores
                WHERE assignee LIKE ?
                GROUP BY pub_number, assignee, title
                ORDER BY score DESC
                LIMIT ?
            """, (f"%{assignee}%", limit))

        return [dict(row) for row in cursor.fetchall()]

    def close(self):
        """Close database connection."""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()
