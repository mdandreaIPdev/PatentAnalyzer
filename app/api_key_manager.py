"""API Key Management for Portable Distribution

This module handles secure API key storage and loading for the portable app.
The API key can be embedded in the distribution or loaded from environment.
"""

import os
from pathlib import Path
from typing import Optional
import base64


# This will be replaced during build with the actual encoded key
EMBEDDED_API_KEY = "c2stcHJvai1MekZsc1MtVjdOQ2U1NEVCMDRpS3RoeVd6alhWVDhKbG5heldyU0ZMNF9yQkFCUzF6cTg2dzIyTHRIRlkyanBHc2pEYnF3WDZmZlQzQmxia0ZKYzUzS1BQS2txamNYcmNtbENfVFZ0WkVEV0JMOVk3aWlhOFZfSjFwRldYVnUtSTdLZVhsRVdiM2tlR3NWX1RnNXdBbnpCSURHb0E="


def get_api_key() -> Optional[str]:
    """Get OpenAI API key from embedded config or environment.

    Priority:
    1. Environment variable OPENAI_API_KEY
    2. Embedded key in this file (for portable distribution)
    3. .env file in app directory

    Returns:
        API key string or None if not found
    """
    # Try environment variable first (allows override)
    env_key = os.getenv("OPENAI_API_KEY")
    if env_key and env_key != "":
        return env_key

    # Try embedded key (for portable distribution)
    if EMBEDDED_API_KEY != "PLACEHOLDER_API_KEY":
        try:
            # Decode the base64 encoded key
            decoded = base64.b64decode(EMBEDDED_API_KEY).decode('utf-8')
            return decoded
        except Exception:
            pass

    # Try .env file as fallback
    try:
        from dotenv import load_dotenv
        env_path = Path(__file__).parent.parent / ".env"
        if env_path.exists():
            load_dotenv(env_path)
            return os.getenv("OPENAI_API_KEY")
    except ImportError:
        pass

    return None


def set_embedded_key(api_key: str) -> str:
    """Encode an API key for embedding.

    This is used during the build process to encode the key.

    Args:
        api_key: The OpenAI API key to embed

    Returns:
        Base64 encoded key string
    """
    return base64.b64encode(api_key.encode('utf-8')).decode('utf-8')


def initialize_api_key():
    """Initialize the OpenAI API key in the environment.

    Call this at app startup to ensure the key is available.
    """
    api_key = get_api_key()

    if api_key:
        os.environ["OPENAI_API_KEY"] = api_key
        return True

    return False


def check_api_key() -> tuple[bool, str]:
    """Check if API key is configured and valid.

    Returns:
        Tuple of (is_configured, message)
    """
    api_key = get_api_key()

    if not api_key:
        return False, "No API key found. Please contact your administrator."

    if len(api_key) < 20:
        return False, "API key appears invalid. Please contact your administrator."

    # Check if it starts with expected prefix
    if not api_key.startswith("sk-"):
        return False, "API key format is invalid. Please contact your administrator."

    return True, "API key configured successfully"
