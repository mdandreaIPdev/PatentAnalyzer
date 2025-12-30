"""
Themis Database Importer

Handles importing and optimizing Themis landscape analysis databases.
"""

import sqlite3
import shutil
from pathlib import Path
from typing import Optional, Callable
import logging

logger = logging.getLogger(__name__)


class ThemisImporter:
    """
    Handles Themis database import and optimization.

    Creates optimized indexes, normalized tables, and aggregation views
    for fast querying.
    """

    def __init__(self, db_path: str):
        """
        Initialize importer for a Themis database.

        Args:
            db_path: Path to Themis .db file
        """
        self.db_path = Path(db_path)
        if not self.db_path.exists():
            raise FileNotFoundError(f"Themis database not found: {db_path}")

    def optimize(self, progress_callback: Optional[Callable[[str, float], None]] = None) -> None:
        """
        Optimize the Themis database for fast querying.

        Creates:
        - Indexes on frequently queried columns
        - Normalized bucket_scores table
        - Aggregation views (bucket_summary, assignee_bucket_matrix, etc.)

        Args:
            progress_callback: Optional callback(status_message, progress_0_to_1)

        Raises:
            RuntimeError: If optimization fails
        """
        conn = None
        try:
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()

            # Step 1: Run optimization SQL
            if progress_callback:
                progress_callback("Creating indexes and bucket_scores table...", 0.2)

            optimize_sql = self._load_sql_script('themis_optimize.sql')
            cursor.executescript(optimize_sql)
            conn.commit()

            if progress_callback:
                progress_callback("Bucket scores extracted and indexed", 0.5)

            # Step 2: Create aggregation views
            if progress_callback:
                progress_callback("Creating aggregation views...", 0.7)

            views_sql = self._load_sql_script('themis_views.sql')
            cursor.executescript(views_sql)
            conn.commit()

            if progress_callback:
                progress_callback("Optimization complete", 1.0)

            # Verify optimization
            cursor.execute("SELECT COUNT(*) FROM bucket_scores")
            score_count = cursor.fetchone()[0]
            logger.info(f"Optimization complete: {score_count} bucket scores indexed")

        except Exception as e:
            if conn:
                conn.rollback()
            raise RuntimeError(f"Failed to optimize database: {e}") from e

        finally:
            if conn:
                conn.close()

    def _load_sql_script(self, script_name: str) -> str:
        """
        Load SQL script from sql/ directory.

        Args:
            script_name: Name of SQL file (e.g., 'themis_optimize.sql')

        Returns:
            SQL script content

        Raises:
            FileNotFoundError: If script doesn't exist
        """
        import sys

        # Handle both development and PyInstaller frozen environments
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            # Running in PyInstaller bundle
            base_dir = Path(sys._MEIPASS)
        else:
            # Running in normal Python environment
            base_dir = Path(__file__).parent.parent

        sql_dir = base_dir / 'sql'
        script_path = sql_dir / script_name

        if not script_path.exists():
            raise FileNotFoundError(f"SQL script not found: {script_path}")

        return script_path.read_text(encoding='utf-8')

    def create_working_copy(self, dest_path: str) -> Path:
        """
        Create a working copy of the Themis database.

        Useful for preserving the original while optimizing a copy.

        Args:
            dest_path: Destination path for the copy

        Returns:
            Path to the copied database

        Raises:
            IOError: If copy fails
        """
        dest = Path(dest_path)

        try:
            shutil.copy2(self.db_path, dest)
            logger.info(f"Created working copy: {dest}")
            return dest

        except Exception as e:
            raise IOError(f"Failed to create working copy: {e}") from e

    @staticmethod
    def validate_themis_db(db_path: str) -> tuple[bool, Optional[str]]:
        """
        Validate that a database file is a valid Themis database.

        Args:
            db_path: Path to database file

        Returns:
            Tuple of (is_valid, error_message)
        """
        db_path = Path(db_path)

        if not db_path.exists():
            return False, "File does not exist"

        if not db_path.suffix == '.db':
            return False, "File must have .db extension"

        try:
            conn = sqlite3.connect(str(db_path))
            cursor = conn.cursor()

            # Check for required tables
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = {row[0] for row in cursor.fetchall()}

            required_tables = {'patents', 'buckets'}
            missing = required_tables - tables

            if missing:
                return False, f"Missing required tables: {', '.join(missing)}"

            # Check patents table has required columns
            cursor.execute("PRAGMA table_info(patents)")
            columns = {row[1] for row in cursor.fetchall()}

            required_columns = {
                'pub_number', 'title', 'abstract', 'body',
                'buckets_json', 'standardized_current_assignee',
                'bucketing_error'
            }
            missing_cols = required_columns - columns

            if missing_cols:
                return False, f"Missing required columns in patents table: {', '.join(missing_cols)}"

            # Check that there are analyzed patents
            cursor.execute("SELECT COUNT(*) FROM patents WHERE bucketing_error = 0")
            analyzed_count = cursor.fetchone()[0]

            if analyzed_count == 0:
                return False, "No successfully analyzed patents found (all have bucketing_error != 0)"

            conn.close()
            return True, None

        except sqlite3.Error as e:
            return False, f"Database error: {e}"

        except Exception as e:
            return False, f"Validation error: {e}"

    @staticmethod
    def get_db_info(db_path: str) -> dict:
        """
        Get basic information about a Themis database.

        Args:
            db_path: Path to database file

        Returns:
            Dict with keys: total_patents, analyzed_patents, bucket_count,
            file_size_mb, has_optimization

        Raises:
            ValueError: If database is invalid
        """
        is_valid, error = ThemisImporter.validate_themis_db(db_path)
        if not is_valid:
            raise ValueError(f"Invalid Themis database: {error}")

        db_path = Path(db_path)
        conn = sqlite3.connect(str(db_path))
        cursor = conn.cursor()

        try:
            # Get counts
            cursor.execute("SELECT COUNT(*) FROM patents")
            total_patents = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM patents WHERE bucketing_error = 0")
            analyzed_patents = cursor.fetchone()[0]

            cursor.execute("SELECT COUNT(*) FROM buckets")
            bucket_count = cursor.fetchone()[0]

            # Check if optimized
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='bucket_scores'")
            has_optimization = cursor.fetchone() is not None

            # Get file size
            file_size_mb = db_path.stat().st_size / (1024 * 1024)

            return {
                'total_patents': total_patents,
                'analyzed_patents': analyzed_patents,
                'bucket_count': bucket_count,
                'file_size_mb': round(file_size_mb, 2),
                'has_optimization': has_optimization
            }

        finally:
            conn.close()
