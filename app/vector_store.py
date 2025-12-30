from __future__ import annotations

"""Vector store utilities built on FAISS."""

from typing import Any, List

import numpy as np
import faiss
import pandas as pd


def _extract_chunks(df: pd.DataFrame) -> tuple[np.ndarray, list[dict[str, Any]]]:  # noqa: D401
    """Flatten ``df['chunks']`` into numpy array + metadata list."""
    vectors: list[list[float]] = []
    metadata: list[dict[str, Any]] = []

    for _, row in df.iterrows():
        pub_no = row.get("Publication Number")
        for chunk in row.get("chunks", []) or []:
            vectors.append(chunk["vector"])
            metadata.append(
                {
                    "publication_number": pub_no,
                    "chunk_id": chunk["chunk_id"],
                    "text": chunk["text"],
                }
            )

    if not vectors:
        raise ValueError("No chunks found – ensure embed_chunks() has been run.")

    # Convert to numpy float32 for FAISS
    return np.array(vectors, dtype="float32"), metadata


def build_index(df: pd.DataFrame):  # noqa: D401
    """Build a FAISS index over all embedded chunks.

    Returns the index together with a list of metadata dicts in the same order
    as the indexed vectors.
    """
    vectors, metadata = _extract_chunks(df)
    dimension = vectors.shape[1]

    index = faiss.IndexFlatIP(dimension)
    # FAISS works best with normalized vectors for cosine similarity
    faiss.normalize_L2(vectors)
    index.add(vectors)  # type: ignore
    return index, metadata 