"""
RAG Evaluation Harness
Computes Retrieval Hit Rate (RHR) and Fidelity Score for 25 SFRE-like queries.

Usage:
  python scripts/eval_harness.py

ENV:
  JWT_TOKEN — valid JWT for querying
  RAG_BASE_URL — e.g. http://localhost:4000
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import List, Optional

import httpx

JWT_TOKEN = os.environ.get("JWT_TOKEN", "")
RAG_BASE_URL = os.environ.get("RAG_BASE_URL", "http://localhost:4000")

# 25 SFRE-like test queries with expected source keywords
TEST_CASES = [
    {"query": "What is the standard commission rate for residential property sales?", "expected_keywords": ["commission", "rate", "residential"]},
    {"query": "Explain the cooling-off period for property purchases in Australia.", "expected_keywords": ["cooling-off", "period"]},
    {"query": "What documentation is required for a rental appraisal?", "expected_keywords": ["rental", "appraisal", "documentation"]},
    {"query": "How do I handle a contract of sale for off-plan properties?", "expected_keywords": ["contract", "sale", "off-plan"]},
    {"query": "What are the compliance requirements for property management?", "expected_keywords": ["compliance", "property management"]},
    {"query": "Describe the process for lodging a rental bond.", "expected_keywords": ["bond", "rental", "lodging"]},
    {"query": "What is the process for a vendor's disclosure statement?", "expected_keywords": ["vendor", "disclosure"]},
    {"query": "How are property valuations conducted for commercial properties?", "expected_keywords": ["valuation", "commercial"]},
    {"query": "What are the anti-money laundering requirements for real estate agents?", "expected_keywords": ["anti-money laundering", "AML", "real estate"]},
    {"query": "What is the process for handling a rental dispute?", "expected_keywords": ["dispute", "rental", "tribunal"]},
    {"query": "How should an agent handle a conflict of interest?", "expected_keywords": ["conflict of interest", "agent"]},
    {"query": "What are the requirements for a property management authority?", "expected_keywords": ["property management authority", "authority"]},
    {"query": "Explain the difference between exclusive and open listings.", "expected_keywords": ["exclusive", "open listing"]},
    {"query": "What is required in a residential tenancy agreement?", "expected_keywords": ["tenancy agreement", "residential"]},
    {"query": "How do I calculate land tax liability?", "expected_keywords": ["land tax"]},
    {"query": "What is the agent's duty of care to vendors?", "expected_keywords": ["duty of care", "vendor"]},
    {"query": "Describe the settlement process for a property purchase.", "expected_keywords": ["settlement"]},
    {"query": "What are the rules around advertising property prices?", "expected_keywords": ["advertising", "price"]},
    {"query": "How is a building and pest inspection conducted?", "expected_keywords": ["building", "pest inspection"]},
    {"query": "What is the process for a strata title transfer?", "expected_keywords": ["strata", "title"]},
    {"query": "Explain the buyer's rights during due diligence.", "expected_keywords": ["due diligence", "buyer"]},
    {"query": "What are the obligations of a licenced real estate agent?", "expected_keywords": ["licenced", "obligations"]},
    {"query": "How is GST applied to property transactions?", "expected_keywords": ["GST", "property"]},
    {"query": "What forms must be signed at point of sale?", "expected_keywords": ["forms", "point of sale"]},
    {"query": "Describe RBAC access controls for document management.", "expected_keywords": ["access", "role", "permission"]},
]


@dataclass
class EvalResult:
    query: str
    has_answer: bool
    has_citations: bool
    keyword_hit: bool
    fidelity_hit: bool
    latency_ms: int
    citations_count: int
    error: Optional[str] = None


def query_rag(query: str) -> tuple[dict, int]:
    t0 = time.perf_counter()
    response = httpx.post(
        f"{RAG_BASE_URL}/rag/query",
        json={"query": query},
        headers={"Authorization": f"Bearer {JWT_TOKEN}"},
        timeout=30.0,
    )
    ms = int((time.perf_counter() - t0) * 1000)
    return response.json(), ms


def evaluate_case(case: dict) -> EvalResult:
    query = case["query"]
    expected_kws = [kw.lower() for kw in case["expected_keywords"]]

    try:
        result, ms = query_rag(query)
    except Exception as e:
        return EvalResult(query=query, has_answer=False, has_citations=False,
                         keyword_hit=False, fidelity_hit=False, latency_ms=0,
                         citations_count=0, error=str(e))

    answer = result.get("answer", "").lower()
    citations = result.get("citations", [])

    has_answer = len(answer) > 20
    has_citations = len(citations) > 0

    # Retrieval Hit Rate: did the response contain expected keywords?
    keyword_hit = any(kw in answer for kw in expected_kws)

    # Fidelity proxy: every sentence in answer has [N] citation
    import re
    sentences = [s.strip() for s in re.split(r"[.!?]", answer) if len(s.strip()) > 20]
    cited_sentences = [s for s in sentences if re.search(r"\[\d+\]", s)]
    fidelity_hit = len(cited_sentences) >= len(sentences) * 0.8 if sentences else False

    return EvalResult(
        query=query,
        has_answer=has_answer,
        has_citations=has_citations,
        keyword_hit=keyword_hit,
        fidelity_hit=fidelity_hit,
        latency_ms=ms,
        citations_count=len(citations),
    )


def main():
    if not JWT_TOKEN:
        print("ERROR: Set JWT_TOKEN environment variable")
        raise SystemExit(1)

    print("=" * 70)
    print("R.B.S.AI RAG Evaluation Harness")
    print(f"Evaluating {len(TEST_CASES)} SFRE-like queries")
    print("=" * 70)

    results: List[EvalResult] = []
    for i, case in enumerate(TEST_CASES, 1):
        print(f"[{i:02d}/{len(TEST_CASES)}] {case['query'][:60]}...")
        r = evaluate_case(case)
        results.append(r)
        status = "✅" if r.keyword_hit else ("⚠️ " if r.has_answer else "❌")
        print(f"      {status} kw_hit={r.keyword_hit} citations={r.citations_count} {r.latency_ms}ms")

    # Compute metrics
    total = len(results)
    errors = [r for r in results if r.error]
    answered = [r for r in results if r.has_answer and not r.error]
    rhr = sum(1 for r in results if r.keyword_hit) / total
    fidelity = sum(1 for r in results if r.fidelity_hit) / max(len(answered), 1)
    avg_latency = sum(r.latency_ms for r in results if not r.error) / max(len(answered), 1)
    citation_rate = sum(1 for r in results if r.has_citations) / total

    print("\n" + "=" * 70)
    print("RESULTS SUMMARY")
    print("=" * 70)
    print(f"Total queries:       {total}")
    print(f"Errors:              {len(errors)}")
    print(f"Retrieval Hit Rate:  {rhr:.1%}  (keyword found in answer)")
    print(f"Fidelity Score:      {fidelity:.1%}  (≥80% sentences cited)")
    print(f"Citation Rate:       {citation_rate:.1%}  (answers with ≥1 citation)")
    print(f"Avg Latency:         {avg_latency:.0f}ms")
    print("=" * 70)

    # Save results
    out = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "metrics": {
            "retrieval_hit_rate": round(rhr, 4),
            "fidelity_score": round(fidelity, 4),
            "citation_rate": round(citation_rate, 4),
            "avg_latency_ms": round(avg_latency, 1),
            "error_rate": round(len(errors) / total, 4),
        },
        "cases": [
            {"query": r.query, "keyword_hit": r.keyword_hit, "fidelity_hit": r.fidelity_hit,
             "citations": r.citations_count, "latency_ms": r.latency_ms, "error": r.error}
            for r in results
        ],
    }
    out_path = "docs/eval_results.json"
    with open(out_path, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nFull results saved to: {out_path}")


if __name__ == "__main__":
    main()
