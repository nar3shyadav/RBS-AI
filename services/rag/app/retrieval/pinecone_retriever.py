"""
Pinecone retriever with mandatory RBAC metadata filter.

SECURITY CRITICAL: The access_roles filter is ALWAYS injected into every
Pinecone query. There is no code path that allows retrieval without RBAC
enforcement — this is the vector-level security boundary (FR3.1, NFR2.0).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from pinecone import Pinecone

from ..config import settings
from ..utils.logger import get_logger

logger = get_logger(__name__)

_pc: Pinecone | None = None
_index = None


def _get_index():
    global _pc, _index
    if _index is None:
        _pc = Pinecone(api_key=settings.pinecone_api_key)
        _index = _pc.Index(settings.pinecone_index_name)
    return _index


def retrieve(
    query_vector: List[float],
    user_roles: List[str],
    top_k: Optional[int] = None,
    score_threshold: Optional[float] = None,
) -> List[Dict[str, Any]]:
    """
    Query Pinecone with MANDATORY RBAC filter.

    The filter {"access_roles": {"$in": user_roles}} ensures that only
    chunks tagged with at least one of the user's roles are returned.
    This happens INSIDE Pinecone — restricted chunks are never transmitted.

    Args:
        query_vector: Embedded query vector.
        user_roles: Roles from verified JWT (never from client input).
        top_k: Number of results to return.
        score_threshold: Minimum similarity score to include.

    Returns:
        List of match dicts with metadata and score.
    """
    if not user_roles:
        logger.warning("Empty user_roles passed to retriever — returning empty (security default)")
        return []

    effective_top_k = top_k or settings.rag_top_k
    effective_threshold = score_threshold or settings.rag_score_threshold

    # ── SECURITY: RBAC filter is always injected here ────────────────────────
    rbac_filter = {"access_roles": {"$in": user_roles}}
    # ─────────────────────────────────────────────────────────────────────────

    index = _get_index()
    response = index.query(
        vector=query_vector,
        top_k=effective_top_k,
        filter=rbac_filter,
        include_metadata=True,
    )

    matches = []
    for match in response.get("matches", []):
        score = match.get("score", 0)
        if score >= effective_threshold:
            matches.append({
                "id": match["id"],
                "score": score,
                "metadata": match.get("metadata", {}),
            })

    logger.info(
        "Retrieved %d chunks for roles=%s (threshold=%.2f)",
        len(matches),
        user_roles,
        effective_threshold,
    )
    return matches
