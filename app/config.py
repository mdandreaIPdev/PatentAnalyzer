from __future__ import annotations

"""Configuration constants for the generic Patent Q&A package."""

import os
from pathlib import Path
from textwrap import dedent

# Load environment variables from .env file if it exists
def load_env():
    """Load environment variables from .env file if it exists."""
    env_file = Path(".env")
    if env_file.exists():
        try:
            from dotenv import load_dotenv
            load_dotenv(env_file)
        except ImportError:
            pass  # dotenv not available, skip

load_env()

# Initialize API key from embedded config or environment
try:
    from .api_key_manager import initialize_api_key
    initialize_api_key()
except ImportError:
    pass  # api_key_manager not available in development mode

# Cosine-similarity threshold for matches.
# Configurable via environment variable SIM_THRESHOLD
# Default increased from 0.23 to 0.40 to reduce false positives
SIM_THRESHOLD: float = float(os.getenv("SIM_THRESHOLD", "0.40"))

# Validate OpenAI API key
def check_openai_key() -> bool:
    """Check if OpenAI API key is configured."""
    return bool(os.getenv("OPENAI_API_KEY"))

__all__ = [
    "SIM_THRESHOLD",
    "check_openai_key",
    "load_env",
] 