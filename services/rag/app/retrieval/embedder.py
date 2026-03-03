"""Query embedder using OpenAI embeddings."""
from __future__ import annotations

from typing import List
from openai import OpenAI
from ..config import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)
_client: OpenAI | None = None


def _get_openai() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=settings.openai_api_key)
    return _client


def embed_query(text: str) -> List[float]:
    """Embed a single query string. Returns embedding vector."""
    client = _get_openai()
    response = client.embeddings.create(
        input=[text],
        model=settings.openai_embedding_model,
    )
    return response.data[0].embedding
