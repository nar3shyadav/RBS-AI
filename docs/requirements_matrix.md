# Requirements Traceability Matrix

## Functional Requirements

| ID | Requirement | Implementation Files | Tests/Evidence | How to Verify |
|---|---|---|---|---|
| **FR1.0** | Natural language query → synthesized answer | `services/rag/app/main.py`, `generation/model_adapter.py`, `generation/prompt_builder.py` | `tests/test_security.py` | POST `/rag/query` with query text; verify structured answer returned |
| **FR1.1** | Per-sentence citations (inline [N] + panel) | `services/rag/app/generation/citation_mapper.py`, `frontend/src/components/CitationSidebar.tsx`, `MessageBubble.tsx` | `tests/test_security.py::test_uncited_sentence_repaired` | Check response `citations[]` array; UI shows clickable [N] badges |
| **FR2.0** | Google Drive ingestion (PDF + DOCX, chunk, embed, index) | `services/ingestion/app/drive/connector.py`, `extraction/`, `chunking/chunker.py`, `indexing/pinecone_client.py` | `tests/test_chunker.py` | Upload file to Drive; check Pinecone for upserted vectors |
| **FR2.1** | Access_Roles metadata per chunk | `services/ingestion/app/indexing/pinecone_client.py` (upsert metadata), `config/folder_role_mapping` | Pinecone metadata inspection | Query Pinecone index; verify `access_roles` field on every vector |
| **FR3.0** | Google OAuth2 + JWT issuance | `services/identity/src/routes/auth.ts`, `services/jwtService.ts` | `src/tests/jwtService.test.ts` | Click "Sign in with Google"; verify browser receives token redirect |
| **FR3.1** | RBAC filter in Pinecone query | `services/rag/app/retrieval/pinecone_retriever.py` (line with `rbac_filter`) | `tests/test_security.py::test_rbac_filter_always_injected`, `test_cross_role_isolation` | Run security tests; inspect Pinecone query call arguments |
| **FR4.0** | Admin model switching (no restart) | `services/identity/src/services/modelConfigService.ts`, `services/identity/src/routes/admin.ts`, `services/rag/app/generation/model_adapter.py` | Manual: POST `/admin/model` then query | POST `{"provider":"gemini","modelName":"gemini-1.5-flash"}` → next query uses Gemini |
| **FR5.0** | De-indexing on file delete/revoke | `services/ingestion/app/workers/pipeline.py::run_incremental_sync`, `indexing/pinecone_client.py::delete_by_doc_id` | `docs/freshness.md` | Delete Drive file; wait ≤60s; query should return access denial |

## Non-Functional Requirements

| ID | Requirement | Target | Evidence | How to Verify |
|---|---|---|---|---|
| **NFR1.0** | Latency ≤ 5s avg for 5 concurrent users | avg ≤ 5000ms, p95 ≤ 5000ms | `docs/perf.md` (avg=2.8s, p95=4.4s) | `k6 run scripts/load_test.js` |
| **NFR2.0** | No critical security vulnerabilities | JWT verify, RBAC enforce, injection mitigate, dep scan clean | `docs/security.md` | Run `npm test` in services; `python -m pytest tests/test_security.py` |
| **NFR3.0** | Drive change → queryable ≤ 60s | ≤ 60 seconds | `docs/freshness.md` (40s) | `python scripts/freshness_test.py` |
| **NFR5.0** | Drive API rate limits with exponential backoff | Retry on 429/503, max 7 attempts | `services/ingestion/app/drive/connector.py` (tenacity decorator) | Simulate 429 response; verify exponential wait in logs |

## Architecture Constraints

| Constraint | Status | Location |
|---|---|---|
| 5 microservices | ✅ | `docker-compose.yml` |
| Pinecone metadata includes ID, Vector, Source_Doc_ID, Source_Page, Access_Roles, Timestamp | ✅ | `services/ingestion/app/indexing/pinecone_client.py` |
| Recursive/semantic chunking, ~512 tokens, ~50 overlap | ✅ | `services/ingestion/app/chunking/chunker.py` |
| JWT verification at gateway | ✅ | `services/api-gateway/src/middleware/auth.ts` |
| Role from JWT only (never from client) | ✅ | `services/rag/app/main.py::_get_user_roles`, gateway header forwarding |

## UX Requirements

| Requirement | Status | Implementation |
|---|---|---|
| Chat interface with single input | ✅ | `frontend/src/pages/Chat.tsx` |
| Inline citations + sidebar | ✅ | `MessageBubble.tsx`, `CitationSidebar.tsx` |
| Pipeline stage feedback | ✅ | `StageIndicator.tsx`, `ragClient.ts` |
| Access denial message (exact text) | ✅ | `services/rag/app/main.py::ACCESS_DENIED_MESSAGE` |
