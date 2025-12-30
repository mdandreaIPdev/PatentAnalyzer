from __future__ import annotations

"""Minimal tests for `hvac_patents` package.

These tests rely on monkeypatching to avoid external API calls.
Run with:  pytest -q
"""

import types
from pathlib import Path

import numpy as np
import pytest

import app.embed as embed_mod
import app.match as match_mod
import app.explain as explain_mod


@pytest.fixture(scope="session", autouse=True)
def _patch_openai(monkeypatch):
    """Stub OpenAI client to avoid network calls."""

    class _DummyEmbeddingData:  # noqa: D401
        def __init__(self, embedding):
            self.embedding = embedding

    class _DummyEmbeddingResp:  # noqa: D401
        def __init__(self, n):
            self.data = [_DummyEmbeddingData(np.zeros(10).tolist()) for _ in range(n)]

    class _DummyChoicesMsg:  # noqa: D401
        def __init__(self):
            self.content = "Sentence 1. Sentence 2."

    class _DummyChoices:  # noqa: D401
        def __init__(self):
            self.message = _DummyChoicesMsg()

    class _DummyChatResp:  # noqa: D401
        def __init__(self):
            self.choices = [_DummyChoices()]

    class _DummyClient:  # noqa: D401
        def embeddings(self):  # type: ignore # noqa: D401
            pass

        class embeddings:  # noqa: D401, ANN001
            @staticmethod
            def create(model, input):  # noqa: D401, ANN001
                return _DummyEmbeddingResp(len(input))

        class chat:  # noqa: D401, ANN001
            class completions:  # noqa: D401, ANN001
                @staticmethod
                def create(model, messages, max_tokens, temperature):  # noqa: D401, ANN001
                    return _DummyChatResp()

    monkeypatch.setattr(embed_mod, "_get_client", lambda: _DummyClient())
    monkeypatch.setattr(match_mod, "_embed_batch", lambda texts: [np.zeros(10).tolist() for _ in texts])
    monkeypatch.setattr(explain_mod, "_get_client", lambda: _DummyClient())


def test_chunking_not_empty():
    text = "This is a short sentence." * 100
    chunks = embed_mod.chunk_text(text, max_tokens=50, overlap=10)
    assert chunks, "chunk_text should return non-empty chunks"
    reconstructed = "".join(chunks)
    assert text[:50] in reconstructed  # crude check


def test_find_matches_returns_df():
    # Create a minimal fake DataFrame with chunk vectors stubbed by patch above
    import pandas as pd

    df = pd.DataFrame(
        {
            "Publication Number": ["US1234567A"],
            "Patent Type": ["Utility"],
            "Application Year": ["2024"],
            "Title": ["Sample"],
            "Abstract": ["abstract"],
            "Claims": ["claims"],
            "Description": ["description"],
            "Standardized Current Assignee": ["Carrier"],
            "Reviewed?": ["No"],
            "chunks": [[{"chunk_id": 0, "text": "dummy", "vector": np.zeros(10).tolist()}]],
        }
    )
    matches = match_mod.find_matches(df)
    assert matches.empty or set(matches.columns) >= {
        "key_name",
        "publication_number",
        "similarity",
        "chunk_text",
    }, "Matches DataFrame has unexpected columns"


def test_explanation_two_sentences():
    explanation = explain_mod.generate_explanation("Why?", "Because…")
    assert explanation.count(".") >= 2, "Explanation should contain at least two sentences" 