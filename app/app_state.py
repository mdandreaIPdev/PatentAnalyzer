"""Session state management for the Patent Analysis application.

This module handles all Streamlit session state initialization and management.
"""

import streamlit as st
from typing import Any, Dict


def initialize_session_state():
    """Initialize all session state variables with default values."""

    # PERFORMANCE: Only initialize once per session
    if st.session_state.get('_initialized', False):
        return

    st.session_state._initialized = True

    defaults: Dict[str, Any] = {
        # File uploads
        'questions_file': None,
        'patent_files': [],
        'questions_df': None,
        'patents_df': None,
        'num_questions': 0,
        'num_categories': 0,
        'num_patents': 0,
        'num_patent_files': 0,

        # Themis integration
        'use_themis': True,  # True if using Themis DB mode (DEFAULT)
        'themis_db_path': None,  # Path to Themis .db file
        # NOTE: themis_db is NOT stored in session state - use get_current_themis_db() instead
        'themis_metadata': None,  # DB metadata (patent counts, etc.)
        'themis_optimized': False,  # Whether DB has been optimized
        'faiss_index': None,  # FAISS index for semantic search
        'faiss_metadata': None,  # Metadata for FAISS vectors

        # Settings
        'similarity_threshold': 0.40,
        'top_k': 100,
        'enforce_unique': True,
        'enable_assignee_filtering': True,
        'batch_size': 128,
        'max_workers': 10,

        # Chatbot settings (for Themis mode)
        'chatbot_model': 'gpt-5.2',
        'chatbot_temperature': 0.7,
        'chatbot_reasoning': 'medium',
        'chatbot_verbosity': 'medium',

        # Analysis state
        'analysis_running': False,
        'analysis_complete': False,
        'analysis_error': None,
        'current_step': '',
        'progress': 0.0,
        'step_details': '',

        # Results
        'matches_df': None,
        'chunk_df': None,
        'assignee_metadata': None,
        'key_items': None,  # Dict[category, List[questions]]

        # Chatbot state (for Themis mode)
        'chat_sessions': [],  # List of past conversations
        'current_session': None,  # Active chat session
        'chatbot': None,  # ThemisChatbot instance

        # Project
        'project_name': 'Untitled Project',
        'project_path': None,
        'project_modified': False,
        'project_metadata': None,

        # UI state
        'files_validated': False,
        'ready_to_run': False,
    }

    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def reset_session_state():
    """Reset session state to initial values (for new project)."""

    keys_to_reset = [
        'questions_file', 'patent_files', 'questions_df', 'patents_df',
        'num_questions', 'num_categories', 'num_patents', 'num_patent_files',
        'analysis_running', 'analysis_complete', 'analysis_error',
        'current_step', 'progress', 'step_details',
        'matches_df', 'chunk_df', 'assignee_metadata', 'key_items',
        'project_name', 'project_path', 'project_modified', 'project_metadata',
        'files_validated', 'ready_to_run'
    ]

    for key in keys_to_reset:
        if key in st.session_state:
            # Reset to default value
            if key == 'project_name':
                st.session_state[key] = 'Untitled Project'
            elif key in ['patent_files']:
                st.session_state[key] = []
            elif key in ['similarity_threshold']:
                st.session_state[key] = 0.40
            elif key in ['top_k']:
                st.session_state[key] = 100
            elif key in ['enforce_unique', 'enable_assignee_filtering']:
                st.session_state[key] = True
            elif key in ['batch_size']:
                st.session_state[key] = 128
            elif key in ['max_workers']:
                st.session_state[key] = 10
            elif key in ['num_questions', 'num_categories', 'num_patents', 'num_patent_files']:
                st.session_state[key] = 0
            elif key in ['progress']:
                st.session_state[key] = 0.0
            elif key in ['current_step', 'step_details']:
                st.session_state[key] = ''
            elif key in ['analysis_running', 'analysis_complete', 'project_modified', 'files_validated', 'ready_to_run']:
                st.session_state[key] = False
            else:
                st.session_state[key] = None


def update_project_stats():
    """Update project statistics in session state based on loaded data."""

    # Update question count
    if st.session_state.questions_df is not None:
        st.session_state.num_questions = len(st.session_state.questions_df)
        if 'Category' in st.session_state.questions_df.columns:
            st.session_state.num_categories = st.session_state.questions_df['Category'].nunique()
        else:
            st.session_state.num_categories = 1
    else:
        st.session_state.num_questions = 0
        st.session_state.num_categories = 0

    # Update patent count
    if st.session_state.patents_df is not None:
        st.session_state.num_patents = len(st.session_state.patents_df)
    else:
        st.session_state.num_patents = 0

    # Update patent file count
    st.session_state.num_patent_files = len(st.session_state.patent_files) if st.session_state.patent_files else 0


def mark_project_modified():
    """Mark the current project as modified (unsaved changes)."""
    st.session_state.project_modified = True


def is_ready_for_analysis() -> bool:
    """Check if all prerequisites for analysis are met.

    Returns:
        True if ready to run analysis, False otherwise
    """
    return (
        st.session_state.questions_df is not None and
        st.session_state.patents_df is not None and
        st.session_state.num_questions > 0 and
        st.session_state.num_patents > 0 and
        not st.session_state.analysis_running
    )


def get_analysis_summary() -> Dict[str, Any]:
    """Get a summary of the current analysis configuration.

    Returns:
        Dictionary with analysis summary information
    """
    return {
        'num_questions': st.session_state.num_questions,
        'num_categories': st.session_state.num_categories,
        'num_patents': st.session_state.num_patents,
        'num_patent_files': st.session_state.num_patent_files,
        'similarity_threshold': st.session_state.similarity_threshold,
        'top_k': st.session_state.top_k,
        'enforce_unique': st.session_state.enforce_unique,
        'enable_assignee_filtering': st.session_state.enable_assignee_filtering,
    }
