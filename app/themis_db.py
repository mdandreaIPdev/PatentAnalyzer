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

    def get_bucket_definitions(self) -> List[Dict]:
        """
        Get bucket names and their full criteria/definitions.

        Returns:
            List of dicts with keys: name, criteria
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT name, criteria
            FROM buckets
            WHERE status='active'
            ORDER BY name
        """)
        return [{'name': row[0], 'criteria': row[1]} for row in cursor.fetchall()]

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

    # ==================== ANALYTICS METHODS ====================

    def get_top_assignees(self, top_n: int = 20, bucket_name: Optional[str] = None,
                          min_score: float = 0.0, use_relevancy_threshold: bool = False) -> List[Dict]:
        """
        Get top assignees by patent count.

        Args:
            top_n: Number of top assignees to return
            bucket_name: Optional bucket to filter by
            min_score: Minimum bucket score threshold
            use_relevancy_threshold: If True, use overall relevancy threshold from project_settings

        Returns:
            List of dicts with: assignee, patent_count, and bucket breakdown if applicable
        """
        cursor = self.conn.cursor()

        # Determine the threshold to use
        if use_relevancy_threshold:
            if bucket_name:
                threshold = self.get_threshold_for_bucket(bucket_name)
            else:
                threshold = self.get_relevancy_threshold()
        else:
            threshold = min_score

        if bucket_name and self._is_optimized:
            # Top assignees for a specific bucket
            cursor.execute("""
                SELECT assignee, COUNT(DISTINCT pub_number) as patent_count,
                       AVG(score) as avg_score, MAX(score) as max_score
                FROM bucket_scores
                WHERE bucket_name = ? AND score >= ? AND assignee IS NOT NULL AND assignee != ''
                GROUP BY assignee
                ORDER BY patent_count DESC
                LIMIT ?
            """, (bucket_name, threshold, top_n))
        elif self._is_optimized and threshold > 0:
            # Top assignees overall, but only count patents meeting relevancy threshold
            # A patent counts if it has ANY bucket score >= threshold
            cursor.execute("""
                SELECT bs.assignee, COUNT(DISTINCT bs.pub_number) as patent_count
                FROM bucket_scores bs
                WHERE bs.assignee IS NOT NULL AND bs.assignee != ''
                  AND bs.pub_number IN (
                      SELECT DISTINCT pub_number
                      FROM bucket_scores
                      WHERE score >= ?
                  )
                GROUP BY bs.assignee
                HAVING MAX(bs.score) >= ?
                ORDER BY patent_count DESC
                LIMIT ?
            """, (threshold, threshold, top_n))
        else:
            # Fallback: Top assignees overall (no threshold filtering)
            cursor.execute("""
                SELECT standardized_current_assignee as assignee,
                       COUNT(*) as patent_count
                FROM patents
                WHERE standardized_current_assignee IS NOT NULL
                  AND standardized_current_assignee != ''
                  AND bucketing_error = 0
                GROUP BY standardized_current_assignee
                ORDER BY patent_count DESC
                LIMIT ?
            """, (top_n,))

        return [dict(row) for row in cursor.fetchall()]

    def get_date_range(self) -> Dict:
        """
        Get the application date range of patents in the study.

        Returns:
            Dict with: min_year, max_year, total_patents, patents_by_year
        """
        cursor = self.conn.cursor()

        # Get year range
        cursor.execute("""
            SELECT MIN(app_year) as min_year, MAX(app_year) as max_year, COUNT(*) as total
            FROM patents
            WHERE app_year IS NOT NULL AND bucketing_error = 0
        """)
        row = cursor.fetchone()
        result = {
            'min_year': row[0],
            'max_year': row[1],
            'total_patents': row[2],
            'patents_by_year': []
        }

        # Get counts by year
        cursor.execute("""
            SELECT app_year, COUNT(*) as count
            FROM patents
            WHERE app_year IS NOT NULL AND bucketing_error = 0
            GROUP BY app_year
            ORDER BY app_year
        """)
        result['patents_by_year'] = [{'year': row[0], 'count': row[1]} for row in cursor.fetchall()]

        return result

    def get_filing_trends(self, bucket_name: Optional[str] = None,
                          assignee: Optional[str] = None,
                          min_score: float = 0.7) -> List[Dict]:
        """
        Get patent filing trends by year.

        Args:
            bucket_name: Optional bucket to filter by
            assignee: Optional assignee to filter by
            min_score: Minimum bucket score threshold

        Returns:
            List of dicts with: year, count, and optionally bucket/assignee breakdown
        """
        cursor = self.conn.cursor()

        if bucket_name and self._is_optimized:
            if assignee:
                # Trends for specific bucket AND assignee
                cursor.execute("""
                    SELECT p.app_year as year, COUNT(DISTINCT bs.pub_number) as count
                    FROM bucket_scores bs
                    JOIN patents p ON bs.pub_number = p.pub_number
                    WHERE bs.bucket_name = ? AND bs.score >= ?
                      AND bs.assignee LIKE ?
                      AND p.app_year IS NOT NULL
                    GROUP BY p.app_year
                    ORDER BY p.app_year
                """, (bucket_name, min_score, f"%{assignee}%"))
            else:
                # Trends for specific bucket
                cursor.execute("""
                    SELECT p.app_year as year, COUNT(DISTINCT bs.pub_number) as count
                    FROM bucket_scores bs
                    JOIN patents p ON bs.pub_number = p.pub_number
                    WHERE bs.bucket_name = ? AND bs.score >= ?
                      AND p.app_year IS NOT NULL
                    GROUP BY p.app_year
                    ORDER BY p.app_year
                """, (bucket_name, min_score))
        elif assignee:
            # Trends for specific assignee (all buckets)
            cursor.execute("""
                SELECT app_year as year, COUNT(*) as count
                FROM patents
                WHERE standardized_current_assignee LIKE ?
                  AND app_year IS NOT NULL AND bucketing_error = 0
                GROUP BY app_year
                ORDER BY app_year
            """, (f"%{assignee}%",))
        else:
            # Overall trends
            cursor.execute("""
                SELECT app_year as year, COUNT(*) as count
                FROM patents
                WHERE app_year IS NOT NULL AND bucketing_error = 0
                GROUP BY app_year
                ORDER BY app_year
            """)

        return [dict(row) for row in cursor.fetchall()]

    def get_bucket_activity_comparison(self, min_score: float = 0.7,
                                        recent_years: int = 5,
                                        use_bucket_thresholds: bool = False) -> List[Dict]:
        """
        Compare activity levels across buckets, including recent trends.

        Args:
            min_score: Minimum score to count as "relevant" to bucket (ignored if use_bucket_thresholds=True)
            recent_years: Number of recent years to analyze for trends
            use_bucket_thresholds: If True, use per-bucket thresholds from project_settings

        Returns:
            List of dicts with: bucket_name, total_patents, recent_patents,
            growth_indicator, top_assignees, relevancy_threshold
        """
        if not self._is_optimized:
            return []

        cursor = self.conn.cursor()

        # Get current year from data
        cursor.execute("SELECT MAX(CAST(app_year AS INTEGER)) FROM patents WHERE app_year IS NOT NULL")
        max_year = cursor.fetchone()[0] or 2024
        cutoff_year = max_year - recent_years

        results = []
        bucket_names = self.list_buckets()

        for bucket in bucket_names:
            # Use per-bucket threshold if requested, otherwise use the provided min_score
            if use_bucket_thresholds:
                threshold = self.get_threshold_for_bucket(bucket)
            else:
                threshold = min_score

            # Total patents with high score
            cursor.execute("""
                SELECT COUNT(DISTINCT pub_number)
                FROM bucket_scores
                WHERE bucket_name = ? AND score >= ?
            """, (bucket, threshold))
            total = cursor.fetchone()[0]

            # Recent patents
            cursor.execute("""
                SELECT COUNT(DISTINCT bs.pub_number)
                FROM bucket_scores bs
                JOIN patents p ON bs.pub_number = p.pub_number
                WHERE bs.bucket_name = ? AND bs.score >= ?
                  AND p.app_year >= ?
            """, (bucket, threshold, cutoff_year))
            recent = cursor.fetchone()[0]

            # Earlier patents (for trend comparison)
            cursor.execute("""
                SELECT COUNT(DISTINCT bs.pub_number)
                FROM bucket_scores bs
                JOIN patents p ON bs.pub_number = p.pub_number
                WHERE bs.bucket_name = ? AND bs.score >= ?
                  AND p.app_year < ? AND p.app_year >= ?
            """, (bucket, threshold, cutoff_year, cutoff_year - recent_years))
            earlier = cursor.fetchone()[0]

            # Calculate growth
            if earlier > 0:
                growth_pct = ((recent - earlier) / earlier) * 100
                growth = "growing" if growth_pct > 10 else "declining" if growth_pct < -10 else "stable"
            else:
                growth = "new/emerging" if recent > 0 else "inactive"

            # Top 3 assignees for this bucket
            cursor.execute("""
                SELECT assignee, COUNT(DISTINCT pub_number) as count
                FROM bucket_scores
                WHERE bucket_name = ? AND score >= ?
                  AND assignee IS NOT NULL AND assignee != ''
                GROUP BY assignee
                ORDER BY count DESC
                LIMIT 3
            """, (bucket, threshold))
            top_assignees = [{'assignee': row[0], 'count': row[1]} for row in cursor.fetchall()]

            results.append({
                'bucket_name': bucket,
                'total_patents': total,
                'recent_patents': recent,
                'earlier_patents': earlier,
                'trend': growth,
                'top_assignees': top_assignees,
                'relevancy_threshold': threshold
            })

        # Sort by total patents descending
        results.sort(key=lambda x: x['total_patents'], reverse=True)
        return results

    def get_assignee_growth(self, top_n: int = 10, recent_years: int = 5) -> List[Dict]:
        """
        Identify assignees with growing or declining patent activity.

        Args:
            top_n: Number of assignees to return
            recent_years: Years to compare for trend analysis

        Returns:
            List of dicts with: assignee, recent_count, earlier_count, growth_pct, trend
        """
        cursor = self.conn.cursor()

        # Get current year from data
        cursor.execute("SELECT MAX(CAST(app_year AS INTEGER)) FROM patents WHERE app_year IS NOT NULL")
        max_year = cursor.fetchone()[0] or 2024
        cutoff_year = max_year - recent_years

        cursor.execute("""
            WITH recent AS (
                SELECT standardized_current_assignee as assignee, COUNT(*) as recent_count
                FROM patents
                WHERE app_year >= ? AND bucketing_error = 0
                  AND standardized_current_assignee IS NOT NULL
                  AND standardized_current_assignee != ''
                GROUP BY standardized_current_assignee
            ),
            earlier AS (
                SELECT standardized_current_assignee as assignee, COUNT(*) as earlier_count
                FROM patents
                WHERE app_year < ? AND app_year >= ? AND bucketing_error = 0
                  AND standardized_current_assignee IS NOT NULL
                  AND standardized_current_assignee != ''
                GROUP BY standardized_current_assignee
            )
            SELECT
                COALESCE(r.assignee, e.assignee) as assignee,
                COALESCE(r.recent_count, 0) as recent_count,
                COALESCE(e.earlier_count, 0) as earlier_count
            FROM recent r
            FULL OUTER JOIN earlier e ON r.assignee = e.assignee
            WHERE COALESCE(r.recent_count, 0) + COALESCE(e.earlier_count, 0) > 2
            ORDER BY recent_count DESC
            LIMIT ?
        """, (cutoff_year, cutoff_year, cutoff_year - recent_years, top_n * 2))

        results = []
        for row in cursor.fetchall():
            assignee, recent, earlier = row[0], row[1], row[2]
            if earlier > 0:
                growth_pct = ((recent - earlier) / earlier) * 100
                trend = "growing" if growth_pct > 20 else "declining" if growth_pct < -20 else "stable"
            else:
                trend = "new entrant" if recent > 0 else "exited"
                growth_pct = 100 if recent > 0 else -100

            results.append({
                'assignee': assignee,
                'recent_count': recent,
                'earlier_count': earlier,
                'growth_pct': round(growth_pct, 1),
                'trend': trend
            })

        # Sort by absolute growth to show biggest movers
        results.sort(key=lambda x: abs(x['growth_pct']), reverse=True)
        return results[:top_n]

    def get_relevancy_threshold(self) -> float:
        """
        Get the overall relevancy threshold from project settings.

        Returns:
            The relevancy threshold (0.0-1.0), defaults to 0.7 if not set
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM project_settings WHERE key = 'relevancy_threshold'")
        row = cursor.fetchone()
        if row:
            try:
                return float(row[0])
            except (ValueError, TypeError):
                return 0.7
        return 0.7

    def get_bucket_thresholds(self) -> Dict[str, float]:
        """
        Get per-bucket relevancy thresholds from project settings.

        Returns:
            Dict mapping bucket names to their thresholds.
            Empty dict if not set.
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT value FROM project_settings WHERE key = 'bucket_thresholds'")
        row = cursor.fetchone()
        if row:
            try:
                return json.loads(row[0])
            except (json.JSONDecodeError, TypeError):
                return {}
        return {}

    def get_threshold_for_bucket(self, bucket_name: str) -> float:
        """
        Get the relevancy threshold for a specific bucket.

        Uses bucket-specific threshold if available, otherwise falls back
        to the overall relevancy threshold.

        Args:
            bucket_name: Name of the bucket

        Returns:
            The threshold to use for this bucket (0.0-1.0)
        """
        bucket_thresholds = self.get_bucket_thresholds()
        if bucket_name in bucket_thresholds:
            return bucket_thresholds[bucket_name]
        return self.get_relevancy_threshold()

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
