"""
Themis Embedding Integration

Bridges ThemisDB patent extraction with the existing embedding pipeline.
"""

import pandas as pd
import numpy as np
from typing import Tuple, Optional, Callable, Any
import faiss

from app.themis_db import ThemisDB
from app.embed import chunk_text, _embed_batch
from app.vector_store import build_index


class ThemisEmbedder:
    """
    Handles embedding of patents from Themis database.

    Integrates with existing embed.py and vector_store.py modules.
    """

    def __init__(self, themis_db: ThemisDB):
        """
        Initialize embedder for a Themis database.

        Args:
            themis_db: ThemisDB instance (must be connected)
        """
        self.themis_db = themis_db

    def embed_patents(
        self,
        batch_size: int = 128,
        max_tokens: int = 1000,
        overlap: int = 150,
        progress_callback: Optional[Callable[[str, float], None]] = None
    ) -> Tuple[pd.DataFrame, faiss.Index, list[dict]]:
        """
        Extract patents from Themis DB, chunk, and embed them.

        Args:
            batch_size: Number of chunks to embed per API batch
            max_tokens: Maximum tokens per chunk
            overlap: Token overlap between chunks
            progress_callback: Optional callback(status_message, progress_0_to_1)

        Returns:
            Tuple of:
            - chunk_df: DataFrame with chunks and embeddings
            - faiss_index: FAISS index for similarity search
            - metadata: List of metadata dicts for each vector

        Raises:
            RuntimeError: If embedding fails
        """
        try:
            # Step 1: Extract patents from Themis DB
            if progress_callback:
                progress_callback("Extracting patents from database...", 0.05)

            patents_df = self.themis_db.extract_patents()

            if progress_callback:
                progress_callback(f"Extracted {len(patents_df)} patents", 0.1)

            # Step 2: Chunk patent text
            if progress_callback:
                progress_callback("Chunking patent text...", 0.15)

            chunk_records = []
            for idx, row in patents_df.iterrows():
                # Combine all text fields
                text = "\n\n".join([
                    str(row.get("Title", "")),
                    str(row.get("Abstract", "")),
                    str(row.get("Description", "")),
                ])

                chunks = chunk_text(text, max_tokens=max_tokens, overlap=overlap)

                for chunk_id, chunk_text_content in enumerate(chunks):
                    chunk_records.append({
                        "publication_number": row["Publication Number"],
                        "assignee": row.get("Assignee", ""),
                        "chunk_id": chunk_id,
                        "chunk_text": chunk_text_content,
                    })

            chunk_df = pd.DataFrame(chunk_records)
            total_chunks = len(chunk_df)

            if progress_callback:
                progress_callback(f"Created {total_chunks:,} chunks", 0.2)

            # Step 3: Embed chunks in batches
            if progress_callback:
                progress_callback("Embedding chunks (this may take several minutes)...", 0.25)

            vectors = []
            for i in range(0, len(chunk_df), batch_size):
                batch_texts = chunk_df["chunk_text"].iloc[i : i + batch_size].tolist()
                batch_vectors = _embed_batch(batch_texts)
                vectors.extend(batch_vectors)

                # Update progress
                progress_pct = 0.25 + (0.60 * (i + batch_size) / total_chunks)
                if progress_callback:
                    progress_callback(
                        f"Embedded {min(i + batch_size, total_chunks):,}/{total_chunks:,} chunks",
                        min(progress_pct, 0.85)
                    )

            chunk_df["vector"] = vectors

            if progress_callback:
                progress_callback("Building FAISS index...", 0.90)

            # Step 4: Build FAISS index
            faiss_index, metadata = self._build_faiss_index(chunk_df)

            if progress_callback:
                progress_callback("Embedding complete", 1.0)

            return chunk_df, faiss_index, metadata

        except Exception as e:
            raise RuntimeError(f"Failed to embed patents: {e}") from e

    def _build_faiss_index(
        self,
        chunk_df: pd.DataFrame
    ) -> Tuple[faiss.Index, list[dict]]:
        """
        Build FAISS index from chunk DataFrame.

        Args:
            chunk_df: DataFrame with columns: publication_number, assignee,
                     chunk_id, chunk_text, vector

        Returns:
            Tuple of (faiss_index, metadata_list)
        """
        # Extract vectors and metadata
        vectors = []
        metadata = []

        for _, row in chunk_df.iterrows():
            vectors.append(row["vector"])
            metadata.append({
                "publication_number": row["publication_number"],
                "assignee": row.get("assignee", ""),
                "chunk_id": row["chunk_id"],
                "text": row["chunk_text"][:500],  # First 500 chars for display
            })

        # Convert to numpy array
        vectors_np = np.array(vectors, dtype='float32')
        dimension = vectors_np.shape[1]

        # Create FAISS index (using inner product after normalization = cosine similarity)
        index = faiss.IndexFlatIP(dimension)

        # Normalize vectors for cosine similarity
        faiss.normalize_L2(vectors_np)

        # Add to index
        index.add(vectors_np)

        return index, metadata

    def search_similar(
        self,
        query: str,
        faiss_index: faiss.Index,
        metadata: list[dict],
        top_k: int = 20
    ) -> list[dict]:
        """
        Search for patents similar to a query.

        Args:
            query: Natural language search query
            faiss_index: FAISS index to search
            metadata: Metadata list corresponding to index
            top_k: Number of results to return

        Returns:
            List of dicts with keys: publication_number, score, text, chunk_id
        """
        from app.embed import _embed_batch

        # Embed query
        query_vector = _embed_batch([query])[0]
        query_vector_np = np.array([query_vector], dtype='float32')

        # Normalize for cosine similarity
        faiss.normalize_L2(query_vector_np)

        # Search
        distances, indices = faiss_index.search(query_vector_np, top_k)

        # Format results
        results = []
        for dist, idx in zip(distances[0], indices[0]):
            if idx < len(metadata):  # Ensure valid index
                result = metadata[idx].copy()
                result['score'] = float(dist)
                results.append(result)

        return results

    def hybrid_search(
        self,
        query: str,
        bucket_name: str,
        faiss_index: faiss.Index,
        metadata: list[dict],
        min_bucket_score: float = 0.7,
        top_k: int = 20
    ) -> list[dict]:
        """
        Combine semantic search with bucket filtering.

        Args:
            query: Natural language search query
            bucket_name: Bucket to filter by
            faiss_index: FAISS index to search
            metadata: Metadata list corresponding to index
            min_bucket_score: Minimum bucket score threshold
            top_k: Number of results to return

        Returns:
            List of dicts combining semantic similarity and bucket scores
        """
        # Get semantic search results (cast wider net)
        semantic_results = self.search_similar(
            query, faiss_index, metadata, top_k=top_k * 3
        )

        # Get unique publication numbers
        pub_numbers = list(set([r['publication_number'] for r in semantic_results]))

        # Get bucket scores for these patents
        bucket_scores = {}
        for pub_number in pub_numbers:
            scores = self.themis_db.get_bucket_scores(pub_number)
            bucket_score = next(
                (s['score'] for s in scores if s['bucket_name'] == bucket_name),
                0.0
            )
            bucket_scores[pub_number] = bucket_score

        # Filter and augment results
        filtered_results = []
        for result in semantic_results:
            pub_number = result['publication_number']
            bucket_score = bucket_scores.get(pub_number, 0.0)

            if bucket_score >= min_bucket_score:
                result['bucket_score'] = bucket_score
                result['bucket_name'] = bucket_name
                filtered_results.append(result)

        # Sort by semantic similarity (already sorted) and limit
        return filtered_results[:top_k]
