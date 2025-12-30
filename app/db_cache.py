"""
Database Connection Cache

Provides cached database connections to avoid recreation on every page load.
"""

try:
    import streamlit as st
    USE_STREAMLIT = True
except ImportError:
    USE_STREAMLIT = False

from app.themis_db import ThemisDB

# Simple cache for non-Streamlit apps
_db_cache = {}


if USE_STREAMLIT:
    @st.cache_resource
    def get_themis_db(db_path: str) -> ThemisDB:
        """
        Get a cached Themis database connection.

        This function uses Streamlit's @st.cache_resource to maintain
        a single database connection across page navigations, avoiding
        the performance overhead of recreating connections.

        Args:
            db_path: Path to Themis database file

        Returns:
            ThemisDB instance (cached)
        """
        return ThemisDB(db_path)
else:
    def get_themis_db(db_path: str) -> ThemisDB:
        """
        Get a cached Themis database connection.

        Args:
            db_path: Path to Themis database file

        Returns:
            ThemisDB instance (cached)
        """
        if db_path not in _db_cache:
            _db_cache[db_path] = ThemisDB(db_path)
        return _db_cache[db_path]


def clear_db_cache():
    """Clear the database connection cache."""
    if USE_STREAMLIT:
        get_themis_db.clear()
    else:
        _db_cache.clear()


def get_current_themis_db() -> ThemisDB:
    """
    Get the current Themis database connection from session state path.

    Returns:
        Cached ThemisDB instance

    Raises:
        ValueError: If no database path is set in session state
    """
    if USE_STREAMLIT:
        db_path = st.session_state.get('themis_db_path')
        if not db_path:
            raise ValueError("No Themis database loaded")
        return get_themis_db(db_path)
    else:
        raise NotImplementedError("get_current_themis_db() only works with Streamlit")
