"""Shared Python types for R.B.S.AI platform using Pydantic."""

from __future__ import annotations

from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, Field


class RBACRole(str, Enum):
    ADMIN = "ADMIN"
    MANAGER = "MANAGER"
    AGENT = "AGENT"
    PUBLIC = "PUBLIC"


class JWTPayload(BaseModel):
    userId: str
    email: str
    role: RBACRole
    iat: Optional[int] = None
    exp: Optional[int] = None


class Citation(BaseModel):
    n: int
    title: str
    url: str
    page: int
    snippet: str
    doc_id: str


class RagQuery(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    conversation_id: Optional[str] = None
    model: Optional[str] = None


class DebugTiming(BaseModel):
    embed_ms: int
    retrieval_ms: int
    generation_ms: int
    total_ms: int
    chunks_retrieved: int


class RagResponse(BaseModel):
    answer: str
    citations: List[Citation]
    debug: Optional[DebugTiming] = None


class ApiError(BaseModel):
    error: str
    code: str
    correlation_id: Optional[str] = None


class ModelConfig(BaseModel):
    provider: str  # "openai" | "gemini"
    model_name: str
    updated_at: str
    updated_by: str


class Chunk(BaseModel):
    text: str
    page: int
    chunk_index: int
    offset_start: int
    offset_end: int
    token_count: int


class DriveFileMetadata(BaseModel):
    file_id: str
    title: str
    url: str
    mime_type: str
    modified_time: str
    parent_folder_ids: List[str]
    access_roles: List[str]
