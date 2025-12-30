from __future__ import annotations

"""Utilities for loading user questions from CSV or CLI input.

Accepted formats:
- CSV with two columns: ``category,question``
- CSV with one column: ``question`` (category defaults to ``General``)
- CLI string with questions separated by ``;`` or newlines (category ``General``)
"""

from pathlib import Path
from typing import Dict, List

import pandas as pd


def load_questions_csv(path: str | Path) -> dict[str, list[str]]:
    """Load questions from a CSV file into a dict[category, list[str]]."""
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Questions CSV not found: {p}")

    df = pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8")
    columns_lower = [c.lower() for c in df.columns]

    if "question" in columns_lower and "category" in columns_lower:
        q_col = df.columns[columns_lower.index("question")]
        c_col = df.columns[columns_lower.index("category")]
        grouped: dict[str, list[str]] = {}
        for _, row in df.iterrows():
            cat = str(row.get(c_col, "General")).strip() or "General"
            q = str(row.get(q_col, "")).strip()
            if not q:
                continue
            grouped.setdefault(cat, []).append(q)
        return grouped

    if "question" in columns_lower and "category" not in columns_lower:
        q_col = df.columns[columns_lower.index("question")]
        questions = [str(x).strip() for x in df[q_col].tolist() if str(x).strip()]
        return {"General": questions}

    # Fallback: treat the first column as questions
    if df.columns.any():
        questions = [str(x).strip() for x in df.iloc[:, 0].tolist() if str(x).strip()]
        return {"General": questions}

    return {"General": []}


def parse_questions_arg(text: str) -> dict[str, list[str]]:
    """Parse a semicolon or newline separated string into a questions dict."""
    if not text:
        return {"General": []}
    # Split on semicolons or newlines
    raw = [part for chunk in text.split("\n") for part in chunk.split(";")]
    questions = [q.strip() for q in raw if q.strip()]
    return {"General": questions}


DEFAULT_KEY_ITEMS: dict[str, list[str]] = {
    "General": [
        "What problem does this patent aim to solve?",
        "What is the core method or system described?",
    ]
}


def load_questions_with_assignee_parsing(
    path: str | Path
) -> tuple[dict[str, list[str]], dict[str, dict]]:
    """Load questions from CSV and parse for assignee constraints.

    This is the main function to use when you want assignee-aware question parsing.

    Args:
        path: Path to questions CSV file

    Returns:
        Tuple of:
        - technical_queries: Dict[category, List[technical_query_strings]]
          (these are the questions with company names removed, for embedding)
        - assignee_metadata: Dict[original_question, parsed_info]
          (tracks which assignees to filter by for each original question)

    Example:
        >>> tech_queries, metadata = load_questions_with_assignee_parsing("questions.csv")
        >>> # tech_queries can be passed to match.find_matches for embedding
        >>> # metadata tracks assignee filters per question
    """
    from .query_parser import parse_questions_with_assignees

    # Load original questions
    original_questions = load_questions_csv(path)

    # Parse for assignee constraints
    technical_queries, assignee_metadata = parse_questions_with_assignees(original_questions)

    return technical_queries, assignee_metadata


