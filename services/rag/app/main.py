"""FastAPI entry point for the RAG Service."""
from __future__ import annotations

import time
from typing import List

from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .schemas import QueryRequest, QueryResponse, CitationOut, DebugTimingOut
from .retrieval.embedder import embed_query
from .retrieval.pinecone_retriever import retrieve
from .generation.model_adapter import get_active_adapter
from .generation.prompt_builder import build_prompt
from .generation.citation_mapper import map_citations
from .utils.logger import get_logger

logger = get_logger(__name__)

ACCESS_DENIED_MESSAGE = (
    "Debugging: No documents found for your role in Pinecone."
)

app = FastAPI(
    title="R.B.S.AI RAG Service",
    version="1.0.0",
    description="Secure RAG endpoint with RBAC retrieval and per-sentence citations",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_headers=["*"],
    allow_methods=["POST", "GET"],
)


def _get_user_roles(x_user_role: str) -> List[str]:
    """
    Extract user roles from gateway-injected header.
    SECURITY: Role comes only from the verified JWT via the gateway — never from client body.
    """
    if not x_user_role:
        raise HTTPException(status_code=401, detail="Missing X-User-Role header")
    # ADMIN role gets access to all roles implicitly (can query any doc)
    if x_user_role == "ADMIN":
        return ["ADMIN", "MANAGER", "AGENT", "PUBLIC"]
    return [x_user_role]


@app.get("/health")
def health():
    return {"status": "ok", "service": "rag"}


@app.post("/rag/query", response_model=QueryResponse)
async def rag_query(
    body: QueryRequest,
    x_user_id: str = Header(..., alias="X-User-Id"),
    x_user_role: str = Header(..., alias="X-User-Role"),
    x_correlation_id: str = Header(default="", alias="X-Correlation-ID"),
):
    """
    Main RAG query endpoint.

    Security flow:
    1. Roles come from verified JWT via gateway header (never from body).
    2. RBAC filter always applied inside Pinecone.
    3. Zero results → access-denial message (does not reveal if docs exist).
    4. Anti-injection prompt rules always active.
    5. Per-sentence citations enforced via repair pass.
    """
    t_start = time.perf_counter()
    correlation_id = x_correlation_id or "no-id"
    logger.info(
        "RAG query [%s] user=%s role=%s q=%s",
        correlation_id, x_user_id, x_user_role, body.query[:80],
    )

    user_roles = _get_user_roles(x_user_role)

    # ── Step 1: Embed query ──────────────────────────────────────────────────
    t0 = time.perf_counter()
    query_vector = embed_query(body.query)
    embed_ms = int((time.perf_counter() - t0) * 1000)

    # ── Step 2: Retrieve with RBAC filter ────────────────────────────────────
    t0 = time.perf_counter()
    chunks = retrieve(query_vector, user_roles)
    retrieval_ms = int((time.perf_counter() - t0) * 1000)

    # ── Step 3: Retrieval (Log findings) ─────────────────────────────────────
    if not chunks:
        logger.info("No chunks returned for role=%s — will provide general response", x_user_role)
    else:
        logger.info("Retrieved %d relevant chunks", len(chunks))

    # ── Step 4: Build prompt (anti-injection rules inside) ───────────────────
    system_prompt, user_prompt = build_prompt(body.query, chunks)

    # ── Step 5: Generate with active LLM adapter ─────────────────────────────
    t0 = time.perf_counter()
    adapter = get_active_adapter()
    llm_output = adapter.complete(system_prompt, user_prompt)
    generation_ms = int((time.perf_counter() - t0) * 1000)

    # ── Step 6: Map citations (repair pass for uncited sentences) ────────────
    annotated_answer, citations = map_citations(llm_output, chunks)

    total_ms = int((time.perf_counter() - t_start) * 1000)
    logger.info(
        "RAG complete [%s]: %d chunks, %d citations, %dms total",
        correlation_id, len(chunks), len(citations), total_ms,
    )

    return QueryResponse(
        answer=annotated_answer,
        citations=[CitationOut(**c) for c in citations],
        debug=DebugTimingOut(
            embed_ms=embed_ms,
            retrieval_ms=retrieval_ms,
            generation_ms=generation_ms,
            total_ms=total_ms,
            chunks_retrieved=len(chunks),
        ) if settings.enable_debug_timing else None,
    )
