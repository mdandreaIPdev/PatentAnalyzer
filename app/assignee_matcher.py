from __future__ import annotations

"""Fuzzy matching of company names to standardized assignee names in patents.

This module handles the mapping from informal company names (e.g., "Google", "Moen")
to the exact standardized assignee names as they appear in the patent dataset
(e.g., "Google LLC", "Moen Incorporated").

Strategies:
1. Exact substring matching (case-insensitive)
2. Embedding-based similarity for fuzzy matches
3. Handling common variations (LLC, Inc., Co., Ltd., etc.)
"""

from typing import List, Set, Optional
import pandas as pd
import numpy as np
from openai import OpenAI
from difflib import SequenceMatcher


# Lazily initialize OpenAI client
_client: OpenAI | None = None
_MODEL_EMBED = "text-embedding-3-large"


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _embed_text(text: str) -> List[float]:
    """Embed a single text string."""
    response = _get_client().embeddings.create(
        model=_MODEL_EMBED,
        input=[text]
    )
    return response.data[0].embedding


def _cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Compute cosine similarity between two vectors."""
    v1 = np.array(vec1)
    v2 = np.array(vec2)
    return float(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))


def _normalize_company_name(name: str) -> str:
    """Normalize company name for matching (lowercase, remove common suffixes)."""
    name_lower = name.lower().strip()

    # Remove common legal suffixes
    suffixes = [
        ' llc', ' inc', ' incorporated', ' corp', ' corporation',
        ' ltd', ' limited', ' co', ' company', ' gmbh', ' ag',
        ' sa', ' spa', ' plc', ' & co', ' kg'
    ]

    for suffix in suffixes:
        if name_lower.endswith(suffix):
            name_lower = name_lower[:-len(suffix)].strip()

    return name_lower


def find_matching_assignees(
    company_names: List[str],
    all_assignees: List[str],
    similarity_threshold: float = 0.85
) -> List[str]:
    """Find standardized assignee names matching the given company names.

    Args:
        company_names: Informal company names (e.g., ["Google", "Moen"])
        all_assignees: All unique assignee names from the patent dataset
        similarity_threshold: Minimum similarity score for fuzzy matches (0-1)

    Returns:
        List of standardized assignee names from all_assignees that match

    Examples:
        >>> find_matching_assignees(["Google"], all_assignees)
        ['Google LLC', 'X Development LLC']  # Alphabet/Google subsidiaries

        >>> find_matching_assignees(["Moen"], all_assignees)
        ['Moen Incorporated', 'Moen Inc.']
    """
    if not company_names:
        return []

    matched_assignees: Set[str] = set()

    for company_name in company_names:
        company_normalized = _normalize_company_name(company_name)

        # Strategy 1: Exact substring matching
        for assignee in all_assignees:
            assignee_normalized = _normalize_company_name(assignee)

            # Check if company name is a substring of assignee (or vice versa)
            if (company_normalized in assignee_normalized or
                assignee_normalized in company_normalized):
                matched_assignees.add(assignee)

        # Strategy 2: Fuzzy string matching for close matches
        for assignee in all_assignees:
            if assignee in matched_assignees:
                continue  # Already matched

            # Use SequenceMatcher for fast fuzzy matching
            similarity = SequenceMatcher(
                None,
                _normalize_company_name(company_name),
                _normalize_company_name(assignee)
            ).ratio()

            if similarity >= similarity_threshold:
                matched_assignees.add(assignee)

    return sorted(list(matched_assignees))


def find_matching_assignees_with_embeddings(
    company_names: List[str],
    all_assignees: List[str],
    similarity_threshold: float = 0.75
) -> List[str]:
    """Find matching assignees using embedding-based semantic similarity.

    This is more expensive (API calls) but handles cases where substring matching fails,
    such as abbreviations, misspellings, or alternative names.

    Args:
        company_names: Informal company names
        all_assignees: All unique assignee names from the dataset
        similarity_threshold: Minimum cosine similarity (0-1)

    Returns:
        List of matched standardized assignee names
    """
    if not company_names:
        return []

    matched_assignees: Set[str] = set()

    # First try fast substring matching
    fast_matches = find_matching_assignees(company_names, all_assignees)
    matched_assignees.update(fast_matches)

    # If we got matches via substring, don't bother with expensive embedding
    if matched_assignees:
        return sorted(list(matched_assignees))

    # Fallback: Embedding-based matching
    try:
        for company_name in company_names:
            company_vec = _embed_text(company_name)

            # Check similarity against all assignees
            for assignee in all_assignees:
                if assignee in matched_assignees:
                    continue

                assignee_vec = _embed_text(assignee)
                similarity = _cosine_similarity(company_vec, assignee_vec)

                if similarity >= similarity_threshold:
                    matched_assignees.add(assignee)

    except Exception:
        # If embedding fails, return whatever we got from substring matching
        pass

    return sorted(list(matched_assignees))


def get_all_assignees_from_df(df: pd.DataFrame) -> List[str]:
    """Extract all unique assignee names from a patent DataFrame.

    Args:
        df: Patent DataFrame (must have been loaded via loader.load_csv)

    Returns:
        Sorted list of unique assignee names (empty strings excluded)
    """
    from .loader import find_assignee_column

    assignee_col = find_assignee_column(df)
    if assignee_col is None:
        return []

    # Get unique non-empty assignees
    unique_assignees = df[assignee_col].dropna().unique()
    unique_assignees = [str(a).strip() for a in unique_assignees if str(a).strip()]

    return sorted(unique_assignees)


def filter_patents_by_assignees(
    df: pd.DataFrame,
    assignee_names: List[str]
) -> pd.DataFrame:
    """Filter patent DataFrame to only include patents from specified assignees.

    Args:
        df: Patent DataFrame
        assignee_names: List of standardized assignee names to keep

    Returns:
        Filtered DataFrame containing only patents from specified assignees
    """
    if not assignee_names:
        return df

    from .loader import find_assignee_column

    assignee_col = find_assignee_column(df)
    if assignee_col is None:
        # No assignee column found, return all patents
        return df

    # Filter to patents from any of the specified assignees
    mask = df[assignee_col].isin(assignee_names)
    return df[mask].copy()


def get_publication_numbers_by_assignees(
    df: pd.DataFrame,
    company_names: List[str],
    use_embeddings: bool = False
) -> Set[str]:
    """Get publication numbers for patents from specified companies.

    Args:
        df: Patent DataFrame
        company_names: Informal company names to search for
        use_embeddings: If True, use expensive embedding-based matching

    Returns:
        Set of publication numbers from matching assignees

    This is the main function to use when filtering patents by assignee
    before running similarity matching.
    """
    if not company_names:
        return set()

    # Get all unique assignees from dataset
    all_assignees = get_all_assignees_from_df(df)

    # Find matching standardized assignees
    if use_embeddings:
        matched_assignees = find_matching_assignees_with_embeddings(
            company_names, all_assignees
        )
    else:
        matched_assignees = find_matching_assignees(company_names, all_assignees)

    if not matched_assignees:
        # No matches found - return empty set
        return set()

    # Filter patents by matched assignees
    filtered_df = filter_patents_by_assignees(df, matched_assignees)

    # Return publication numbers as a set
    return set(filtered_df['Publication Number'].tolist())
