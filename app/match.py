from __future__ import annotations

"""Matching patent chunks to key items using cosine similarity.

This module embeds user-supplied key items (questions) and computes
similarity to embedded patent chunks. It no longer depends on a global
KEY_ITEMS - callers should pass questions explicitly.
"""

from typing import Any

import numpy as np
import pandas as pd
from openai import OpenAI

from . import config
from typing import Dict, List

# Lazily initialise OpenAI client
_client: OpenAI | None = None
# Use proper embedding model per user requirements [[memory:2323329]]
_MODEL_EMBED = "text-embedding-3-large"


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI()
    return _client


def _embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed a batch of *texts* using OpenAI embeddings API."""
    response = _get_client().embeddings.create(model=_MODEL_EMBED, input=texts)
    return [d.embedding for d in response.data]


def embed_key_items(key_items: Dict[str, List[str]]) -> list[dict[str, Any]]:
    """Embed every question paragraph and return list of dicts.

    Each item has keys: ``category``, ``text``, ``vector``.
    """
    key_texts = [para for paras in key_items.values() for para in paras]
    meta = [
        (category, para)
        for category, paras in key_items.items()
        for para in paras
    ]
    if not key_texts:
        return []
    vectors = _embed_batch(key_texts)
    return [
        {"category": cat, "text": para, "vector": vec}
        for (cat, para), vec in zip(meta, vectors)
    ]


def find_matches(
    chunk_df: pd.DataFrame,
    key_items: Dict[str, List[str]],
    enforce_unique: bool = True,
    top_k: int = 100,
    assignee_constraints: Dict[str, List[str]] | None = None
) -> pd.DataFrame:
    """For each question, find the top K most relevant patent chunks.

    When ``enforce_unique`` is True, each ``publication_number`` will be
    assigned to the single question with the highest similarity overall.

    Args:
        chunk_df: DataFrame with patent chunks and embeddings
        key_items: Dictionary of {category: [questions]}
        enforce_unique: If True, each patent appears at most once
        top_k: Number of top matches to find per question
        assignee_constraints: Optional dict mapping question text to list of
            publication numbers to filter by. If provided for a question, only
            chunks from those publication numbers will be considered.

    Returns:
        DataFrame with columns: key_name, publication_number, similarity,
        chunk_text, key_text, assignee_filter_applied
    """
    key_items_embedded = embed_key_items(key_items)
    if not key_items_embedded:
        return pd.DataFrame(columns=["key_name", "publication_number", "similarity", "chunk_text", "key_text", "assignee_filter_applied"])  # noqa: E501
    key_df = pd.DataFrame(key_items_embedded)

    chunk_vectors = np.array(chunk_df["vector"].tolist(), dtype="float32")
    key_vectors = np.array(key_df["vector"].tolist(), dtype="float32")

    # Normalize vectors
    chunk_vectors_norm = chunk_vectors / np.linalg.norm(
        chunk_vectors, axis=1, keepdims=True
    )
    key_vectors_norm = key_vectors / np.linalg.norm(key_vectors, axis=1, keepdims=True)

    # Cosine similarity matrix: [num_chunks, num_questions]
    similarity_matrix = np.dot(chunk_vectors_norm, key_vectors_norm.T)

    # NEW APPROACH: For each question (column), find top K chunks
    matches = []
    for key_idx in range(len(key_df)):
        question_text = key_df.loc[key_idx, "text"]

        # Check if this question has assignee constraints
        allowed_pub_nums = None
        assignee_filter_applied = False
        if assignee_constraints and question_text in assignee_constraints:
            allowed_pub_nums = set(assignee_constraints[question_text])
            assignee_filter_applied = len(allowed_pub_nums) > 0

        # Get similarity scores for this question across all chunks
        question_similarities = similarity_matrix[:, key_idx]

        # If assignee filter is active, mask out chunks from other assignees
        if assignee_filter_applied and allowed_pub_nums:
            # Create mask for allowed publication numbers
            chunk_pub_nums = chunk_df["publication_number"].values
            mask = np.array([pub in allowed_pub_nums for pub in chunk_pub_nums])

            # Set similarity to -1 for filtered-out chunks
            question_similarities = question_similarities.copy()
            question_similarities[~mask] = -1.0

        # Find top K chunks for this question
        top_k_indices = np.argsort(question_similarities)[-top_k:][::-1]

        for chunk_idx in top_k_indices:
            similarity = question_similarities[chunk_idx]

            # Only include if above threshold
            if similarity >= config.SIM_THRESHOLD:
                matches.append({
                    "key_name": key_df.loc[key_idx, "category"],
                    "publication_number": chunk_df.iloc[chunk_idx]["publication_number"],
                    "similarity": float(similarity),
                    "chunk_text": chunk_df.iloc[chunk_idx]["chunk_text"],
                    "key_text": key_df.loc[key_idx, "text"],
                    "assignee_filter_applied": assignee_filter_applied,
                })

    matches_df = pd.DataFrame(matches)

    if matches_df.empty or not enforce_unique:
        return matches_df

    # Uniqueness: keep only the highest-similarity match per publication_number
    # If a patent matches multiple questions, assign it to the question with highest similarity
    idx = matches_df.groupby("publication_number")["similarity"].idxmax()
    return matches_df.loc[idx].reset_index(drop=True)