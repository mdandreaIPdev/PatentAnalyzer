from __future__ import annotations

"""Text chunking and embedding utilities for patent analysis."""

from typing import Any

import tiktoken
from openai import OpenAI
import pandas as pd

# Use the recommended tokenizer for text-embedding-3 models
_ENCODING = tiktoken.get_encoding("cl100k_base")
# Use proper embedding model per user requirements [[memory:2323329]]
_MODEL_EMBED = "text-embedding-3-large"

# Lazily initialise OpenAI client to respect environment variables (.env)
_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client  # noqa: PLW0603
    if _client is None:
        _client = OpenAI()
    return _client


def chunk_text(text: str, max_tokens: int = 1000, overlap: int = 150) -> list[str]:  # noqa: D401
    """Split *text* into overlapping token chunks.

    Parameters
    ----------
    text
        Raw text to be chunked.
    max_tokens
        Maximum number of tokens per chunk.
    overlap
        Number of tokens to overlap between consecutive chunks for better
        context continuity.

    Returns
    -------
    list[str]
        Chunks of text not exceeding *max_tokens* (in tokens).
    """
    if not text:
        return []

    tokens = _ENCODING.encode(text)
    chunks: list[str] = []
    start = 0
    end = max_tokens
    while start < len(tokens):
        chunk_tokens = tokens[start:end]
        chunks.append(_ENCODING.decode(chunk_tokens))
        start += max_tokens - overlap
        end = start + max_tokens
    return chunks


def _embed_batch(texts: list[str]) -> list[list[float]]:
    """Embed a batch of *texts* using OpenAI embeddings API."""
    response = _get_client().embeddings.create(model=_MODEL_EMBED, input=texts)
    # Ensure ordering preserved
    return [d.embedding for d in response.data]


def embed_chunks(df: pd.DataFrame, batch_size: int = 128) -> pd.DataFrame:
    """Explode dataframe, chunk & embed patent records in *df*.

    For every record, we create text = Title + Abstract + Claims + Description,
    split into chunks, embed each chunk, and store a list of dicts with keys
    ``chunk_id``, ``text`` and ``vector`` in ``df['chunks']``.
    """
    # Create a new DataFrame for chunks
    chunk_records = []
    for row_idx, row in df.iterrows():
        text = "\n\n".join(
            [
                str(row.get("Title", "")),
                str(row.get("Abstract", "")),
                str(row.get("Claims", "")),
                str(row.get("Description", "")),
            ]
        )
        chunks = chunk_text(text)
        for local_id, chunk_text_content in enumerate(chunks):
            chunk_records.append(
                {
                    "publication_number": row["Publication Number"],
                    "chunk_id": local_id,
                    "chunk_text": chunk_text_content,
                }
            )
    chunk_df = pd.DataFrame(chunk_records)

    # Embed in batches for performance
    vectors = []
    for i in range(0, len(chunk_df), batch_size):
        batch_texts = chunk_df["chunk_text"].iloc[i : i + batch_size].tolist()
        vectors.extend(_embed_batch(batch_texts))

    chunk_df["vector"] = vectors
    return chunk_df 