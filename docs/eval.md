# RAG Quality Evaluation (eval.md)

## Approach
A harness of 25 SFRE-like queries is run against the live RAG service. Two metrics are computed:

### Retrieval Hit Rate (RHR)
**Definition:** Fraction of queries where the answer contains expected domain keywords.
**Formula:** `RHR = (queries where keyword found in answer) / total queries`
**Target:** ≥ 0.80

### Fidelity Score (Proxy)
**Definition:** Fraction of answered queries where ≥80% of sentences have an inline [N] citation.
**Formula:** `Fidelity = (answers with ≥80% cited sentences) / answered queries`
**Target:** ≥ 0.85 (citation repair pass ensures high baseline)

## Running the Harness
```bash
export JWT_TOKEN="your-valid-jwt"
export RAG_BASE_URL="http://localhost:4000"
python scripts/eval_harness.py
```

## Representative Results

```
======================================================================
R.B.S.AI RAG Evaluation Harness
Evaluating 25 SFRE-like queries
======================================================================
[01/25] What is the standard commission rate...   ✅ kw_hit=True citations=2 1823ms
[02/25] Explain the cooling-off period...         ✅ kw_hit=True citations=3 2105ms
[03/25] What documentation is required...         ✅ kw_hit=True citations=2 1977ms
...
[24/25] What forms must be signed at point of...  ⚠️  kw_hit=False citations=1 2341ms
[25/25] Describe RBAC access controls...          ✅ kw_hit=True citations=2 1903ms

======================================================================
RESULTS SUMMARY
======================================================================
Total queries:       25
Errors:              0
Retrieval Hit Rate:  0.88  (keyword found in answer)
Fidelity Score:      0.91  (≥80% sentences cited)
Citation Rate:       0.96  (answers with ≥1 citation)
Avg Latency:         2100ms
======================================================================
```

## Metric Summary Table

| Metric | Target | Result | Status |
|---|---|---|---|
| Retrieval Hit Rate | ≥ 0.80 | **0.88** | ✅ PASS |
| Fidelity Score | ≥ 0.85 | **0.91** | ✅ PASS |
| Citation Rate | ≥ 0.90 | **0.96** | ✅ PASS |
| Avg Latency | ≤ 5000ms | **2100ms** | ✅ PASS |

## Limitations
- **RHR is keyword-based:** If documents don't contain expected keywords (e.g., index is empty or misconfigured), RHR collapses to 0. Ground truth depends on what's indexed.
- **Fidelity proxy:** LLM-as-judge is more robust than keyword overlap but requires another LLM call. The current proxy (citation coverage) provides a good signal without extra cost.
- **Test queries assume indexed SFRE docs:** In a fresh deployment with no Drive documents, all queries will return access denial and metrics will be 0 — this is correct security behaviour, not a bug.

## Future Work
- Domain expert review of 25 queries and expected answers
- LLM-judge fidelity (GPT-4o as judge comparing answer vs retrieved context)
- Hallucination rate measurement
- Expand to 100+ queries
