from __future__ import annotations

"""Utilities for loading patent data from CSV files.

This loader enforces a minimal schema suitable for generic patent Q&A:
- Required columns: ``Publication Number``, ``Title``, ``Abstract``, ``Claims``, ``Description``.
- Assignee column: any column whose name contains ``assignee`` (case-insensitive).

Extra columns are allowed and ignored by core processing.
"""

from pathlib import Path
from typing import Final, Optional

import pandas as pd

REQUIRED_COLUMNS: Final[list[str]] = [
    "Publication Number",
    "Title (Translated)(English)",
    "Abstract",
    "Claims",
    "Description",
]


def load_csv(csv_path: str | Path | list[str | Path]) -> pd.DataFrame:  # noqa: D401
    """Load one or more patent CSV files with the minimal required schema.

    Parameters
    ----------
    csv_path
        Path to a single CSV file, or a list of paths to multiple CSV files.
        When multiple files are provided, they will be concatenated.

    Returns
    -------
    pandas.DataFrame
        DataFrame containing all required columns. Raises *ValueError* if any
        required column is missing from any file.
    """
    # Handle both single path and list of paths
    if isinstance(csv_path, (str, Path)):
        paths = [Path(csv_path)]
    else:
        paths = [Path(p) for p in csv_path]

    # Load and validate each CSV
    dfs = []
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(f"CSV file not found: {path}")

        df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8")

        missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
        if missing:
            raise ValueError(
                f"Missing required column(s) in {path.name}: {', '.join(missing)}"
            )

        dfs.append(df)

    # Concatenate all dataframes
    if len(dfs) == 1:
        return dfs[0]
    else:
        combined = pd.concat(dfs, ignore_index=True)
        # Remove any duplicate patents based on Publication Number
        combined = combined.drop_duplicates(subset=['Publication Number'], keep='first')
        return combined


def load_full_text(
    publication_number: str, csv_path: str | Path
) -> str:
    """Load full patent text for a given publication number."""
    df = load_csv(csv_path)
    record = df[df["Publication Number"] == publication_number].iloc[0]
    return "\n\n".join(
        [
            f"**Title:** {record['Title (Translated)(English)']}",
            f"**Abstract:** {record['Abstract']}",
            f"**Claims:**\n{record['Claims']}",
            f"**Description:**\n{record['Description']}",
        ]
    ) 


def find_assignee_column(df: pd.DataFrame) -> Optional[str]:
    """Return the first column name containing 'assignee' (case-insensitive), if any."""
    for col in df.columns:
        if "assignee" in str(col).lower():
            return col
    return None