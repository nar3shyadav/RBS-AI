"""Pinecone client for indexing and de-indexing document chunks."""
from __future__ import annotations

import time
import uuid
from typing import Any, Dict, List

from pinecone import Pinecone
from openai import OpenAI

from ..config import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)

_pc: Pinecone | None = None
_index = None
_openai: OpenAI | None = None


def _get_pinecone_index():
    global _pc, _index
    if _index is None:
        _pc = Pinecone(api_key=settings.pinecone_api_key)
        _index = _pc.Index(settings.pinecone_index_name)
    return _index


def _get_openai() -> OpenAI:
    global _openai
    if _openai is None:
        _openai = OpenAI(api_key=settings.openai_api_key)
    return _openai


def _embed_texts(texts: List[str]) -> List[List[float]]:
    """Embed a batch of texts. Returns list of embedding vectors."""
    client = _get_openai()
    response = client.embeddings.create(
        input=texts,
        model=settings.openai_embedding_model,
    )
    return [item.embedding for item in response.data]


def upsert_chunks(
    chunks: List[dict],
    file_id: str,
    title: str,
    url: str,
    access_roles: List[str],
    timestamp: str,
    batch_size: int = 100,
) -> int:
    """
    Embed and upsert chunks into Pinecone with mandatory metadata schema.
    Returns total number of upserted vectors.
    """
    index = _get_pinecone_index()
    total = 0

    # Process in batches to respect Pinecone limits
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i : i + batch_size]
        texts = [c["text"] for c in batch]

        try:
            embeddings = _embed_texts(texts)
        except Exception as exc:
            logger.error("Embedding failed for batch %d: %s", i, exc)
            raise

        vectors = []
        for chunk, embedding in zip(batch, embeddings):
            vector_id = str(uuid.uuid4())
            vectors.append({
                "id": vector_id,
                "values": embedding,
                "metadata": {
                    # Mandatory metadata schema
                    "source_doc_id": file_id,
                    "source_page": chunk["page"],
                    "access_roles": access_roles,
                    "timestamp": timestamp,
                    # Optional but implemented
                    "source_url": url,
                    "source_title": title,
                    "chunk_index": chunk["chunk_index"],
                    # Text stored for citation snippets
                    "text": chunk["text"][:500],  # Pinecone metadata limit
                },
            })

        index.upsert(vectors=vectors)
        total += len(vectors)
        logger.info("Upserted %d vectors for doc %s (batch %d)", len(vectors), file_id, i)

    return total


def delete_by_doc_id(file_id: str) -> None:
    """Delete all vectors for a given document (de-indexing for FR5.0)."""
    index = _get_pinecone_index()
    index.delete(filter={"source_doc_id": {"$eq": file_id}})
    logger.info("De-indexed all vectors for doc %s", file_id)
