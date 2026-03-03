"""Pydantic schemas for RAG service request/response."""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    model: Optional[str] = None


class CitationOut(BaseModel):
    n: int
    title: str
    url: str
    page: int
    snippet: str
    doc_id: str


class DebugTimingOut(BaseModel):
    embed_ms: int
    retrieval_ms: int
    generation_ms: int
    total_ms: int
    chunks_retrieved: int


class QueryResponse(BaseModel):
    answer: str
    citations: List[CitationOut]
    debug: Optional[DebugTimingOut] = None
