"""Unit tests for the chunker."""
from __future__ import annotations
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import pytest
from app.chunking.chunker import chunk_pages, TARGET_TOKENS, OVERLAP_TOKENS


def test_chunk_under_target_is_single():
    """A short page should produce a single chunk."""
    pages = [(1, "Short text about real estate properties.")]
    chunks = chunk_pages(pages)
    assert len(chunks) == 1
    assert chunks[0]["page"] == 1
    assert chunks[0]["chunk_index"] == 0


def test_chunk_preserves_page_number():
    """Chunks from page N must have page=N."""
    pages = [
        (1, "Page one content. " * 50),
        (2, "Page two content. " * 50),
    ]
    chunks = chunk_pages(pages)
    p1 = [c for c in chunks if c["page"] == 1]
    p2 = [c for c in chunks if c["page"] == 2]
    assert len(p1) >= 1
    assert len(p2) >= 1


def test_chunk_indices_sequential():
    """Chunk indices must be globally sequential."""
    pages = [(1, "First page. " * 100), (2, "Second page. " * 100)]
    chunks = chunk_pages(pages)
    indices = [c["chunk_index"] for c in chunks]
    assert indices == list(range(len(chunks)))


def test_chunk_token_count_within_target():
    """All chunks should stay within token target + overlap budget."""
    pages = [(1, "The quick brown fox jumps. " * 200)]
    chunks = chunk_pages(pages)
    for c in chunks:
        assert c["token_count"] <= TARGET_TOKENS + OVERLAP_TOKENS + 10  # +10 tolerance


def test_empty_page_skipped():
    """Empty pages should produce no chunks."""
    pages = [(1, ""), (2, "   "), (3, "Real content here.")]
    chunks = chunk_pages(pages)
    assert all(c["page"] == 3 for c in chunks)
