"""Project file management for .patentproj files.

.patentproj files are ZIP archives containing:

CSV Mode:
- manifest.json (project metadata)
- settings.json (analysis settings)
- inputs/questions.csv
- inputs/patents/*.csv
- outputs/matches.parquet

Themis Mode:
- manifest.json (project metadata with mode='themis')
- settings.json (analysis settings + chatbot config)
- themis/database.db (complete Themis database copy)
- embeddings/faiss.index (FAISS index for semantic search)
- embeddings/metadata.json (vector metadata)
- chat/history.json (all chat sessions)
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Dict, List, Any, Optional
from datetime import datetime
import pandas as pd
import tempfile
import shutil
import os


class ProjectManager:
    """Manages saving and loading .patentproj files."""

    VERSION = "2.0"  # Updated for Themis support

    @staticmethod
    def save_project(
        project_path: Path | str,
        questions_df: pd.DataFrame,
        patents_df: pd.DataFrame,
        matches_df: pd.DataFrame,
        settings: Dict[str, Any],
        project_name: str = "Untitled Project",
        chunk_df: Optional[pd.DataFrame] = None,
        assignee_metadata: Optional[Dict] = None,
        key_items: Optional[Dict] = None
    ) -> None:
        """Save a complete project to a .patentproj file.

        Args:
            project_path: Path to save the .patentproj file
            questions_df: DataFrame with questions
            patents_df: DataFrame with patents
            matches_df: DataFrame with analysis results
            settings: Dict with analysis settings
            project_name: Human-readable project name
            chunk_df: Optional DataFrame with embedded chunks
            assignee_metadata: Optional assignee parsing metadata
            key_items: Optional dict of {category: [questions]}
        """
        project_path = Path(project_path)

        # Ensure .patentproj extension
        if project_path.suffix != '.patentproj':
            project_path = project_path.with_suffix('.patentproj')

        # Create temporary directory for building the project
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            # Create directory structure
            (tmp_path / 'inputs' / 'patents').mkdir(parents=True, exist_ok=True)
            (tmp_path / 'outputs').mkdir(parents=True, exist_ok=True)

            # Save manifest
            manifest = {
                'version': ProjectManager.VERSION,
                'created_at': datetime.now().isoformat(),
                'created_by': 'PatentAnalysisApp v1.0',
                'project_name': project_name,
                'description': f'Patent analysis project: {project_name}',
                'stats': {
                    'num_questions': len(questions_df),
                    'num_categories': questions_df['Category'].nunique() if 'Category' in questions_df.columns else 1,
                    'num_patents': len(patents_df),
                    'num_matches': len(matches_df) if matches_df is not None else 0,
                }
            }
            with open(tmp_path / 'manifest.json', 'w') as f:
                json.dump(manifest, f, indent=2)

            # Save settings
            with open(tmp_path / 'settings.json', 'w') as f:
                json.dump(settings, f, indent=2)

            # Save questions
            questions_df.to_csv(tmp_path / 'inputs' / 'questions.csv', index=False)

            # Save patents (single file for simplicity when reloading)
            patents_df.to_csv(tmp_path / 'inputs' / 'patents' / 'patents.csv', index=False)

            # Save matches with high compression
            if matches_df is not None and not matches_df.empty:
                matches_df.to_parquet(
                    tmp_path / 'outputs' / 'matches.parquet',
                    index=False,
                    compression='gzip',  # Use gzip for better compression
                    compression_level=9   # Maximum compression
                )

            # Save optional data
            if chunk_df is not None and not chunk_df.empty:
                chunk_df.to_parquet(tmp_path / 'outputs' / 'chunks.parquet', index=False)

            if assignee_metadata is not None:
                with open(tmp_path / 'outputs' / 'assignee_metadata.json', 'w') as f:
                    json.dump(assignee_metadata, f, indent=2)

            if key_items is not None:
                with open(tmp_path / 'outputs' / 'key_items.json', 'w') as f:
                    json.dump(key_items, f, indent=2)

            # Create ZIP archive with maximum compression
            with zipfile.ZipFile(project_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
                for file in tmp_path.rglob('*'):
                    if file.is_file():
                        arcname = file.relative_to(tmp_path)
                        zipf.write(file, arcname)

    @staticmethod
    def save_themis_project(
        project_path: Path | str,
        themis_db_path: str,
        faiss_index: Any,
        faiss_metadata: List[Dict[str, Any]],
        chat_sessions: List[Dict],
        current_session: Dict,
        settings: Dict[str, Any],
        project_name: str = "Untitled Themis Project",
        themis_metadata: Optional[Dict] = None
    ) -> None:
        """Save a Themis project to a .patentproj file.

        Args:
            project_path: Path to save the .patentproj file
            themis_db_path: Path to the Themis database file
            faiss_index: FAISS index object
            faiss_metadata: List of metadata dicts for each vector
            chat_sessions: List of saved chat sessions
            current_session: Current active chat session
            settings: Dict with analysis and chatbot settings
            project_name: Human-readable project name
            themis_metadata: Optional DB metadata (patent counts, etc.)
        """
        import faiss

        project_path = Path(project_path)

        # Ensure .patentproj extension
        if project_path.suffix != '.patentproj':
            project_path = project_path.with_suffix('.patentproj')

        # Create temporary directory for building the project
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            # Create directory structure
            (tmp_path / 'themis').mkdir(parents=True, exist_ok=True)
            (tmp_path / 'embeddings').mkdir(parents=True, exist_ok=True)
            (tmp_path / 'chat').mkdir(parents=True, exist_ok=True)

            # Copy Themis database
            themis_db_src = Path(themis_db_path)
            themis_db_dest = tmp_path / 'themis' / 'database.db'
            shutil.copy2(themis_db_src, themis_db_dest)

            # Save FAISS index
            faiss.write_index(faiss_index, str(tmp_path / 'embeddings' / 'faiss.index'))

            # Save FAISS metadata
            with open(tmp_path / 'embeddings' / 'metadata.json', 'w') as f:
                json.dump(faiss_metadata, f, indent=2)

            # Save chat history
            chat_data = {
                'sessions': chat_sessions,
                'current_session': current_session
            }
            with open(tmp_path / 'chat' / 'history.json', 'w') as f:
                # Convert datetime objects to ISO format
                def datetime_converter(obj):
                    if isinstance(obj, datetime):
                        return obj.isoformat()
                    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")

                json.dump(chat_data, f, indent=2, default=datetime_converter)

            # Save manifest
            manifest = {
                'version': ProjectManager.VERSION,
                'mode': 'themis',
                'created_at': datetime.now().isoformat(),
                'created_by': 'PatentAnalysisApp v2.0',
                'project_name': project_name,
                'description': f'Themis patent landscape analysis: {project_name}',
                'stats': {
                    'total_patents': themis_metadata.get('total_patents', 0) if themis_metadata else 0,
                    'analyzed_patents': themis_metadata.get('analyzed_patents', 0) if themis_metadata else 0,
                    'bucket_count': themis_metadata.get('bucket_count', 0) if themis_metadata else 0,
                    'chat_sessions': len(chat_sessions) if chat_sessions else 0,
                    'total_messages': (sum(len(s.get('messages', [])) for s in chat_sessions if s) if chat_sessions else 0) + (len(current_session.get('messages', [])) if current_session else 0),
                }
            }
            with open(tmp_path / 'manifest.json', 'w') as f:
                json.dump(manifest, f, indent=2)

            # Save settings
            with open(tmp_path / 'settings.json', 'w') as f:
                json.dump(settings, f, indent=2)

            # Create ZIP archive with maximum compression
            with zipfile.ZipFile(project_path, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as zipf:
                for file in tmp_path.rglob('*'):
                    if file.is_file():
                        arcname = file.relative_to(tmp_path)
                        zipf.write(file, arcname)

    @staticmethod
    def load_project(project_path: Path | str) -> Dict[str, Any]:
        """Load a .patentproj file and return all components.

        Args:
            project_path: Path to the .patentproj file

        Returns:
            Dictionary with keys:
            - manifest: Project metadata
            - settings: Analysis settings
            - questions_df: Questions DataFrame
            - patents_df: Patents DataFrame
            - matches_df: Matches DataFrame
            - chunk_df: Optional chunks DataFrame
            - assignee_metadata: Optional assignee metadata
            - key_items: Optional key items dict

        Raises:
            FileNotFoundError: If project file doesn't exist
            ValueError: If project file is invalid/corrupted
        """
        project_path = Path(project_path)

        if not project_path.exists():
            raise FileNotFoundError(f"Project file not found: {project_path}")

        if not zipfile.is_zipfile(project_path):
            raise ValueError(f"Invalid project file (not a ZIP): {project_path}")

        # Extract to temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            try:
                with zipfile.ZipFile(project_path, 'r') as zipf:
                    zipf.extractall(tmp_path)
            except zipfile.BadZipFile:
                raise ValueError(f"Corrupted project file: {project_path}")

            # Load manifest
            manifest_path = tmp_path / 'manifest.json'
            if not manifest_path.exists():
                raise ValueError("Project file is missing manifest.json")

            with open(manifest_path, 'r') as f:
                manifest = json.load(f)

            # Validate version compatibility
            if manifest.get('version') != ProjectManager.VERSION:
                # For now, just warn - could add version migration logic later
                pass

            # Load settings
            settings_path = tmp_path / 'settings.json'
            if not settings_path.exists():
                raise ValueError("Project file is missing settings.json")

            with open(settings_path, 'r') as f:
                settings = json.load(f)

            # Load questions
            questions_path = tmp_path / 'inputs' / 'questions.csv'
            if not questions_path.exists():
                raise ValueError("Project file is missing questions.csv")

            questions_df = pd.read_csv(questions_path, dtype=str, keep_default_na=False)

            # Load patents
            patents_path = tmp_path / 'inputs' / 'patents' / 'patents.csv'
            if not patents_path.exists():
                raise ValueError("Project file is missing patents.csv")

            patents_df = pd.read_csv(patents_path, dtype=str, keep_default_na=False)

            # Load matches (optional - might not exist if project not yet analyzed)
            matches_path = tmp_path / 'outputs' / 'matches.parquet'
            matches_df = None
            if matches_path.exists():
                matches_df = pd.read_parquet(matches_path)

            # Load optional data
            chunk_df = None
            chunks_path = tmp_path / 'outputs' / 'chunks.parquet'
            if chunks_path.exists():
                chunk_df = pd.read_parquet(chunks_path)

            assignee_metadata = None
            assignee_path = tmp_path / 'outputs' / 'assignee_metadata.json'
            if assignee_path.exists():
                with open(assignee_path, 'r') as f:
                    assignee_metadata = json.load(f)

            key_items = None
            key_items_path = tmp_path / 'outputs' / 'key_items.json'
            if key_items_path.exists():
                with open(key_items_path, 'r') as f:
                    key_items = json.load(f)

            return {
                'manifest': manifest,
                'settings': settings,
                'questions_df': questions_df,
                'patents_df': patents_df,
                'matches_df': matches_df,
                'chunk_df': chunk_df,
                'assignee_metadata': assignee_metadata,
                'key_items': key_items,
            }

    @staticmethod
    def load_themis_project(project_path: Path | str) -> Dict[str, Any]:
        """Load a Themis .patentproj file and return all components.

        Args:
            project_path: Path to the .patentproj file

        Returns:
            Dictionary with keys:
            - manifest: Project metadata
            - settings: Analysis and chatbot settings
            - themis_db_path: Path to extracted Themis database
            - faiss_index: FAISS index object
            - faiss_metadata: List of metadata dicts for each vector
            - chat_sessions: List of saved chat sessions
            - current_session: Current active chat session

        Raises:
            FileNotFoundError: If project file doesn't exist
            ValueError: If project file is invalid/corrupted or not a Themis project
        """
        import faiss

        project_path = Path(project_path)

        if not project_path.exists():
            raise FileNotFoundError(f"Project file not found: {project_path}")

        if not zipfile.is_zipfile(project_path):
            raise ValueError(f"Invalid project file (not a ZIP): {project_path}")

        # Extract to temporary directory
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)

            try:
                with zipfile.ZipFile(project_path, 'r') as zipf:
                    zipf.extractall(tmp_path)
            except zipfile.BadZipFile:
                raise ValueError(f"Corrupted project file: {project_path}")

            # Load manifest
            manifest_path = tmp_path / 'manifest.json'
            if not manifest_path.exists():
                raise ValueError("Project file is missing manifest.json")

            with open(manifest_path, 'r') as f:
                manifest = json.load(f)

            # Validate this is a Themis project
            if manifest.get('mode') != 'themis':
                raise ValueError("Not a Themis project file. Use load_project() for CSV mode projects.")

            # Load settings
            settings_path = tmp_path / 'settings.json'
            if not settings_path.exists():
                raise ValueError("Project file is missing settings.json")

            with open(settings_path, 'r') as f:
                settings = json.load(f)

            # Copy Themis database to a permanent location
            themis_db_src = tmp_path / 'themis' / 'database.db'
            if not themis_db_src.exists():
                raise ValueError("Project file is missing Themis database")

            # Create a persistent temp file for the database
            db_fd, themis_db_path = tempfile.mkstemp(suffix='.db', prefix='themis_loaded_')
            os.close(db_fd)  # Close the file descriptor, we just need the path
            shutil.copy2(themis_db_src, themis_db_path)

            # Load FAISS index
            faiss_index_path = tmp_path / 'embeddings' / 'faiss.index'
            if not faiss_index_path.exists():
                raise ValueError("Project file is missing FAISS index")

            faiss_index = faiss.read_index(str(faiss_index_path))

            # Load FAISS metadata
            faiss_metadata_path = tmp_path / 'embeddings' / 'metadata.json'
            if not faiss_metadata_path.exists():
                raise ValueError("Project file is missing FAISS metadata")

            with open(faiss_metadata_path, 'r') as f:
                faiss_metadata = json.load(f)

            # Load chat history
            chat_history_path = tmp_path / 'chat' / 'history.json'
            if not chat_history_path.exists():
                raise ValueError("Project file is missing chat history")

            with open(chat_history_path, 'r') as f:
                chat_data = json.load(f)

            # Parse datetime strings back to datetime objects
            def parse_datetime(obj):
                if isinstance(obj, dict):
                    result = {}
                    for key, value in obj.items():
                        if key == 'created_at' and isinstance(value, str):
                            try:
                                result[key] = datetime.fromisoformat(value)
                            except (ValueError, AttributeError):
                                result[key] = value
                        elif isinstance(value, dict):
                            result[key] = parse_datetime(value)
                        elif isinstance(value, list):
                            result[key] = [parse_datetime(item) if isinstance(item, dict) else item for item in value]
                        else:
                            result[key] = value
                    return result
                return obj

            chat_sessions = [parse_datetime(session) for session in chat_data.get('sessions', [])]
            current_session = parse_datetime(chat_data.get('current_session', {
                'messages': [],
                'response_ids': [],
                'tool_calls': [],
                'created_at': datetime.now(),
                'title': 'New Conversation'
            }))

            return {
                'manifest': manifest,
                'settings': settings,
                'themis_db_path': themis_db_path,
                'faiss_index': faiss_index,
                'faiss_metadata': faiss_metadata,
                'chat_sessions': chat_sessions,
                'current_session': current_session,
            }

    @staticmethod
    def validate_project(project_path: Path | str) -> tuple[bool, str]:
        """Validate a .patentproj file.

        Args:
            project_path: Path to the .patentproj file

        Returns:
            Tuple of (is_valid, error_message)
            If valid: (True, "")
            If invalid: (False, "Error description")
        """
        project_path = Path(project_path)

        if not project_path.exists():
            return False, "File does not exist"

        if not zipfile.is_zipfile(project_path):
            return False, "Not a valid ZIP file"

        try:
            with zipfile.ZipFile(project_path, 'r') as zipf:
                # Check for required files
                required_files = [
                    'manifest.json',
                    'settings.json',
                    'inputs/questions.csv',
                    'inputs/patents/patents.csv',
                ]

                file_list = zipf.namelist()

                for required in required_files:
                    if required not in file_list:
                        return False, f"Missing required file: {required}"

            return True, ""

        except zipfile.BadZipFile:
            return False, "Corrupted ZIP file"
        except Exception as e:
            return False, f"Validation error: {str(e)}"
