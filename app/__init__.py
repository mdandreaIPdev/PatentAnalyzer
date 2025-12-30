# Initialize generic Patent Q&A package

from importlib import metadata

# Only expose lightweight modules by default to avoid pulling heavy dependencies
from . import config  # noqa: F401  # expose config at package level

__all__ = [
    "config",
]

try:
    __version__ = metadata.version(__name__)
except metadata.PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0" 